"""Sync Radar backend — AI-powered sync licensing marketplace for Sony catalog."""
from fastapi import FastAPI, APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, Response
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import json
import logging
import re
import uuid
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Literal, Dict, Any
from datetime import datetime, timezone

from catalog import (
    CATALOG as _BASE_CATALOG,
    BRIEFINGS,
    TERRITORY_MULT,
    MEDIA_MULT,
    DURATION_MULT,
    EXCLUSIVITY_MULT,
)
from catalog_extra import BRAND_CATEGORIES
from clearance import (
    CLEARANCE_CONFLICTS,
    SEVERITY_ORDER,
    all_flagged_tracks,
    enriched_status,
    get_conflicts,
)
from docs import (
    DOC_SLUGS,
    BRANDS,
    list_docs,
    list_brands as _list_builtin_brands,
    get_brand as _get_builtin_brand,
    build_live_ctx,
    render_doc_html,
    render_doc_pdf,
    render_doc_pptx,
)

# Use the new BR catalog directly. Brand_categories kept as an optional
# metadata tag for the brand filter screen; empty for tracks that don't have
# specific tagging.
#
# IMPORTANT: artwork_url e preview_url são salvos como caminhos relativos
# (ex. "/api/covers/cover_xxx.jpg"). Resolvemos para URL absoluta aqui, usando
# PUBLIC_BACKEND_URL, para que o Expo Go conseguir carregar as imagens direto
# do celular sem depender de helper no cliente.
PUBLIC_BACKEND_URL = (
    os.environ.get("PUBLIC_BACKEND_URL")
    or os.environ.get("EXPO_PUBLIC_BACKEND_URL")
    or "https://sony-mobile-app.preview.emergentagent.com"
).rstrip("/")


def _abs(url: Optional[str]) -> Optional[str]:
    if not url:
        return url
    if url.startswith("http://") or url.startswith("https://"):
        return url
    if url.startswith("/"):
        return f"{PUBLIC_BACKEND_URL}{url}"
    return url


CATALOG = []
for t in _BASE_CATALOG:
    t2 = dict(t)
    t2.setdefault("brand_categories", [])
    t2["artwork_url"] = _abs(t2.get("artwork_url"))
    t2["preview_url"] = _abs(t2.get("preview_url"))
    CATALOG.append(t2)


def get_track(track_id: str):
    for t in CATALOG:
        if t["id"] == track_id:
            return t
    return None

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

mongo_url = os.environ["MONGO_URL"]
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ["DB_NAME"]]

EMERGENT_LLM_KEY = os.environ.get("EMERGENT_LLM_KEY", "")

app = FastAPI(title="Sync Radar API")
api_router = APIRouter(prefix="/api")


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
class VibeSearchRequest(BaseModel):
    brief: str
    max_results: int = 6


class VibeMatch(BaseModel):
    track_id: str
    confidence: int  # 0-100
    reasons: List[str]
    hook_moment_sec: int


class VibeSearchResponse(BaseModel):
    brief: str
    summary: str
    matches: List[VibeMatch]


class LicenseQuoteRequest(BaseModel):
    """Aceita tanto chaves PT-BR (brasil, mundial, não-exclusivo) quanto
    legacy em inglês (worldwide, non-exclusive). O dicionário de multipliers
    tem aliases para ambos."""
    track_id: str
    territory: str  # ex: brasil, brasil-lusofonia, latam, mundial, worldwide, ...
    media: str     # ex: tv-aberta, digital, cinema, tv, social, ...
    duration_months: int  # 3, 6, 12, 24, 60
    exclusivity: str  # ex: não-exclusivo, exclusivo-categoria, totalmente-exclusivo, non-exclusive


class LicenseQuoteResponse(BaseModel):
    track_id: str
    base_price_brl: int
    low_brl: int
    mid_brl: int
    high_brl: int
    multiplier: float
    breakdown: dict


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@api_router.get("/")
async def root():
    return {"app": "Sync Radar", "status": "online", "catalog_size": len(CATALOG)}


@api_router.get("/tracks")
async def list_tracks(
    genre: Optional[str] = None,
    mood: Optional[str] = None,
    brand: Optional[str] = None,
    brands: Optional[str] = None,
    mode: str = "all",
):
    """List all tracks in the Sony catalog, optionally filtered.
    - `brand` (single) or `brands` (comma-separated) → filter by brand_categories.
    - `mode=all` (default) requires every brand to match; `mode=any` matches if any brand matches.
    """
    tracks = CATALOG
    if genre:
        tracks = [t for t in tracks if genre.lower() in t["genre"].lower()]
    if mood:
        tracks = [t for t in tracks if mood.lower() in [m.lower() for m in t["mood"]]]

    brand_set = []
    if brands:
        brand_set = [b.strip().lower() for b in brands.split(",") if b.strip()]
    elif brand:
        brand_set = [brand.strip().lower()]
    if brand_set:
        def match(t):
            cats = [c.lower() for c in t.get("brand_categories", [])]
            if mode == "any":
                return any(b in cats for b in brand_set)
            return all(b in cats for b in brand_set)
        tracks = [t for t in tracks if match(t)]
    return tracks


@api_router.get("/brands")
async def list_brands():
    """List all brand categories with track counts."""
    out = []
    for cat in BRAND_CATEGORIES:
        count = sum(1 for t in CATALOG if cat["id"] in t.get("brand_categories", []))
        out.append({**cat, "track_count": count})
    return out


@api_router.get("/brands/{brand_id}")
async def brand_detail(brand_id: str):
    cat = next((c for c in BRAND_CATEGORIES if c["id"] == brand_id), None)
    if not cat:
        raise HTTPException(status_code=404, detail="Brand category not found")
    tracks = [t for t in CATALOG if brand_id in t.get("brand_categories", [])]
    return {**cat, "tracks": tracks, "track_count": len(tracks)}


@api_router.get("/tracks/{track_id}")
async def get_track_detail(track_id: str):
    t = get_track(track_id)
    if not t:
        raise HTTPException(status_code=404, detail="Track not found")
    return t


@api_router.get("/trends")
async def get_trends():
    """Trending tracks sorted by TikTok score."""
    sorted_tracks = sorted(CATALOG, key=lambda t: t["tiktok_score"], reverse=True)
    return sorted_tracks[:12]


@api_router.get("/briefings")
async def get_briefings():
    """Active client briefings pipeline."""
    return sorted(BRIEFINGS, key=lambda b: b["created_at"], reverse=True)


@api_router.get("/briefings/{brief_id}")
async def get_briefing(brief_id: str):
    for b in BRIEFINGS:
        if b["id"] == brief_id:
            # enrich with track details
            tracks = [get_track(tid) for tid in b["matched_tracks"] if get_track(tid)]
            return {**b, "tracks": tracks}
    raise HTTPException(status_code=404, detail="Briefing not found")


def _dashboard_data() -> dict:
    total_briefings = len(BRIEFINGS)
    urgent = sum(1 for b in BRIEFINGS if b["status"] == "urgente")
    in_neg = sum(1 for b in BRIEFINGS if b["status"] == "em-negociação")
    won = sum(1 for b in BRIEFINGS if b["status"] == "fechado")
    pipeline_value = sum(b["budget_brl"] for b in BRIEFINGS if b["status"] != "fechado")
    return {
        "total_briefings": total_briefings,
        "urgent": urgent,
        "in_negotiation": in_neg,
        "won_this_week": won,
        "pipeline_value_brl": pipeline_value,
        "catalog_size": len(CATALOG),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@api_router.get("/dashboard")
async def dashboard():
    """KPIs for the home / radar screen."""
    return _dashboard_data()


# ---------------------------------------------------------------------------
# License Calculator
# ---------------------------------------------------------------------------
@api_router.post("/license/quote", response_model=LicenseQuoteResponse)
async def calculate_license(req: LicenseQuoteRequest):
    track = get_track(req.track_id)
    if not track:
        raise HTTPException(status_code=404, detail="Track not found")

    base = track["base_price_brl"]
    territory_m = TERRITORY_MULT.get(req.territory, 1.0)
    media_m = MEDIA_MULT.get(req.media, 1.0)
    duration_m = DURATION_MULT.get(req.duration_months, 1.0)
    exclusivity_m = EXCLUSIVITY_MULT.get(req.exclusivity, 1.0)

    total_mult = territory_m * media_m * duration_m * exclusivity_m
    mid = int(base * total_mult)
    low = int(mid * 0.85)
    high = int(mid * 1.20)

    return LicenseQuoteResponse(
        track_id=req.track_id,
        base_price_brl=base,
        low_brl=low,
        mid_brl=mid,
        high_brl=high,
        multiplier=round(total_mult, 3),
        breakdown={
            "territory": territory_m,
            "media": media_m,
            "duration": duration_m,
            "exclusivity": exclusivity_m,
        },
    )


# ---------------------------------------------------------------------------
# Vibe Search — the AI heart of the app
# ---------------------------------------------------------------------------
def _catalog_snapshot() -> str:
    """Compact catalog summary the LLM can reason over."""
    lines = []
    for t in CATALOG:
        brands = ",".join(t.get("brand_categories", []))
        lines.append(
            f"{t['id']} | {t['title']} — {t['artist']} ({t['year']}) | {t['genre']} | "
            f"mood: {', '.join(t['mood'])} | bpm {t['bpm']} energy {t['energy']} | "
            f"brands: {brands} | {t['description']}"
        )
    return "\n".join(lines)


def _fallback_match(brief: str, max_results: int = 6) -> VibeSearchResponse:
    """Scoring determinístico por palavra-chave quando o LLM está indisponível."""
    brief_lower = brief.lower()
    scored = []
    for t in CATALOG:
        score = 0
        for m in t["mood"]:
            if m.lower() in brief_lower:
                score += 3
        if t["genre"].lower() in brief_lower:
            score += 2
        # Preferência brasileira: tracks com publisher brasileiro sobem no ranking
        if "brasil" in (t.get("publisher", "") or "").lower() or "brasil" in (t.get("label", "") or "").lower():
            score += 2
        for b in t.get("brand_categories", []):
            if b.replace("-", " ") in brief_lower or b in brief_lower:
                score += 4
        for token in re.findall(r"\w+", brief_lower):
            if len(token) > 3 and token in t["description"].lower():
                score += 1
        if score > 0:
            scored.append((score, t))
    scored.sort(key=lambda x: x[0], reverse=True)
    top = scored[:max_results] if scored else [(1, t) for t in CATALOG[:max_results]]
    matches = []
    for rank, (s, t) in enumerate(top):
        # Score varies with raw keyword score AND rank, so results never tie.
        confidence = min(96, max(81, 82 + s * 3 - rank * 2))
        matches.append(
            VibeMatch(
                track_id=t["id"],
                confidence=confidence,
                reasons=[
                    f"Combina com o mood: {', '.join(t['mood'][:2])}",
                    f"Gênero {t['genre']} alinhado ao briefing",
                ],
                hook_moment_sec=t["peak_moment_sec"],
            )
        )
    return VibeSearchResponse(
        brief=brief,
        summary="Curadoria do catálogo Sony Music por afinidade de mood e marca.",
        matches=matches,
    )


@api_router.post("/vibe-search", response_model=VibeSearchResponse)
async def vibe_search(req: VibeSearchRequest):
    """Usa Claude Sonnet para interpretar o briefing criativo e ranquear faixas."""
    if not EMERGENT_LLM_KEY:
        return _fallback_match(req.brief, req.max_results)

    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage

        system_msg = (
            "Você é o curador de IA do Sync Radar, atendendo o time de sync licensing da Sony Music "
            "A partir de um briefing criativo de agência / filme / marca, "
            "você ranqueia faixas do catálogo Sony Music Brasil (com apoio pontual de "
            "repertório internacional da Sony) por afinidade e explica POR QUÊ em 2-3 motivos "
            "curtos em formato de chip.\n\n"
            "REGRAS DE RANQUEAMENTO (em ordem de prioridade):\n"
            "1. Prefira SEMPRE faixas brasileiras (publisher contém 'Brasil').\n"
            "2. Faixas internacionais entram apenas como alternativa quando o briefing pedir "
            "explicitamente referência estrangeira ou quando não houver match bom em BR.\n"
            "3. Atente ao MOOD e GÊNERO descritos no briefing.\n"
            "4. Se o briefing menciona uma categoria (automotive, tech, luxury, fashion, beauty, "
            "sports, food-beverage, travel, banking, telecom-streaming, gaming, film-trailer, "
            "family-kids, sustainability, retail, pharma-health), pondere o campo brands.\n\n"
            "IMPORTANTE SOBRE CONFIDENCE:\n"
            "- A confidence DEVE ser acima de 80 e no máximo 98 (faixa aceita: 81-98).\n"
            "- Não retorne nada abaixo de 81. Faixas que não atinjam 81 não entram na lista.\n"
            "- Seja realista: só atribua >95 quando o fit é quase perfeito (mood + gênero + brand).\n\n"
            "FORMATO DE RESPOSTA — APENAS JSON válido com este schema:\n"
            "{\n"
            '  "summary": "<linha única resumindo a curadoria>",\n'
            '  "matches": [\n'
            '    {\n'
            '      "track_id": "trk_xxx",\n'
            '      "confidence": 81-98,\n'
            '      "reasons": ["motivo curto 1", "motivo curto 2", "motivo curto 3"],\n'
            '      "hook_moment_sec": <int>\n'
            "    }\n"
            "  ]\n"
            "}\n\n"
            "Textos (summary e reasons) OBRIGATORIAMENTE em português brasileiro. "
            f"Retorne exatamente {req.max_results} matches, ordenados por confidence decrescente. "
            "Só use track_ids que existem no catálogo abaixo.\n\n"
            f"CATÁLOGO:\n{_catalog_snapshot()}"
        )

        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=str(uuid.uuid4()),
            system_message=system_msg,
        ).with_model("anthropic", "claude-sonnet-4-6")

        user_msg = UserMessage(text=f"BRIEFING:\n{req.brief}")
        response_text = await chat.send_message(user_msg)

        cleaned = response_text.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?", "", cleaned).strip()
            cleaned = re.sub(r"```$", "", cleaned).strip()

        # Robust JSON extraction: find the first balanced {...} block in case
        # the model added commentary before/after.
        def _extract_first_json(s: str) -> str:
            start = s.find("{")
            if start < 0:
                return s
            depth = 0
            in_str = False
            esc = False
            for i in range(start, len(s)):
                ch = s[i]
                if in_str:
                    if esc:
                        esc = False
                    elif ch == "\\":
                        esc = True
                    elif ch == '"':
                        in_str = False
                else:
                    if ch == '"':
                        in_str = True
                    elif ch == "{":
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                        if depth == 0:
                            return s[start : i + 1]
            return s[start:]

        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            data = json.loads(_extract_first_json(cleaned))
        matches = []
        for m in data.get("matches", [])[: req.max_results]:
            tid = m.get("track_id")
            if not get_track(tid):
                continue
            # Clamp to the "acima de 80" range (floor 81, ceiling 98).
            conf = int(m.get("confidence", 85))
            conf = min(98, max(81, conf))
            matches.append(
                VibeMatch(
                    track_id=tid,
                    confidence=conf,
                    reasons=list(m.get("reasons", []))[:3],
                    hook_moment_sec=int(
                        m.get("hook_moment_sec", get_track(tid)["peak_moment_sec"])
                    ),
                )
            )
        # Sort descending by confidence
        matches.sort(key=lambda x: x.confidence, reverse=True)
        if not matches:
            return _fallback_match(req.brief, req.max_results)

        return VibeSearchResponse(
            brief=req.brief,
            summary=data.get(
                "summary",
                "Curadoria do catálogo Sony Music por afinidade de briefing.",
            ),
            matches=matches,
        )
    except Exception as e:
        logging.exception("Vibe search LLM failed, falling back: %s", e)
        return _fallback_match(req.brief, req.max_results)


# ---------------------------------------------------------------------------
# Auto Pitch Email — turn a track into a ready-to-send agency pitch
# ---------------------------------------------------------------------------
class PitchEmailRequest(BaseModel):
    track_id: str
    agency: str
    campaign: str
    contact_first_name: Optional[str] = None


class PitchEmailResponse(BaseModel):
    subject: str
    body: str
    source: str  # "llm" | "fallback"


def _fallback_pitch(track: dict, agency: str, campaign: str, first_name: Optional[str]) -> PitchEmailResponse:
    hello = f"Olá {first_name}," if first_name else f"Olá, time {agency},"
    subject = f"{track['title']} · {track['artist']} — sugestão do catálogo {track.get('label','Sony Music')} para {campaign}"
    body = (
        f"{hello}\n\n"
        f"Dando sequência ao briefing de {campaign}, selecionei uma faixa do catálogo "
        f"{track.get('label','Sony Music')} que combina com o tom pedido: "
        f"'{track['title']}', de {track['artist']} ({track['year']}). "
        f"É {track['genre'].lower()} com um clima que descreveria como "
        f"{', '.join(track['mood'][:3])} — o pico expressivo acontece aos {track['peak_moment_sec']}s "
        f"e corta limpo em 15/30/60s.\n\n"
        f"Direitos pré-verificados: composição assinada por {', '.join(track['composers'])}, "
        f"{'sem samples' if not track['has_samples'] else 'samples liberados'}, "
        f"disponível para {', '.join(track['territories_available'])}. "
        f"Fee base a partir de {_brl_ptbr(track['base_price_brl'])}"
        " — o valor final se ajusta ao território, mídia e janela.\n\n"
        f"Posso enviar o auto-cut e uma cotação ao vivo pelo app. Me avise se quiser fazer um hold.\n\n"
        f"— Time de Sync, {track.get('label','Sony Music')}"
    )
    return PitchEmailResponse(subject=subject, body=body, source="fallback")


@api_router.post("/pitch-email", response_model=PitchEmailResponse)
async def pitch_email(req: PitchEmailRequest):
    track = get_track(req.track_id)
    if not track:
        raise HTTPException(status_code=404, detail="Track not found")

    if not EMERGENT_LLM_KEY:
        return _fallback_pitch(track, req.agency, req.campaign, req.contact_first_name)

    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage

        sys_msg = (
            "Você é um representante de sync licensing da Sony Music escrevendo "
            "um email curto e elegante em português brasileiro para uma agência. "
            "Tom: caloroso, conciso, especialista. Referencie o mood, a época e o fit com a marca da faixa — "
            "nunca invente fatos. Retorne APENAS JSON válido: "
            '{"subject": "...", "body": "..."}. '
            "O corpo deve ter 90-140 palavras, uma linha de saudação, 2 parágrafos enxutos e uma "
            "assinatura amigável do Time de Sync. Sem markdown, sem bullets, sem emojis."
        )
        track_ctx = (
            f"Faixa: {track['title']} — {track['artist']} ({track['year']}), {track['genre']}. "
            f"Mood: {', '.join(track['mood'])}. Energia {track['energy']}, BPM {track['bpm']}. "
            f"Pico aos {track['peak_moment_sec']}s. Compositores: {', '.join(track['composers'])}. "
            f"Samples: {'sim — ' + (track.get('sample_info') or '') if track.get('has_samples') else 'sem samples'}. "
            f"Territórios: {', '.join(track['territories_available'])}. "
            f"Fee base: {_brl_ptbr(track['base_price_brl'])}. Descrição: {track['description']} "
            f"Gravadora: {track.get('label','Sony Music')}. "
            f"Fit com marca: {', '.join(track.get('brand_categories', []))}."
        )
        user_txt = (
            f"Agência: {req.agency}. Campanha: {req.campaign}. "
            f"Primeiro nome do contato: {req.contact_first_name or 'não informado'}.\n\n"
            f"Contexto da faixa:\n{track_ctx}"
        )

        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=str(uuid.uuid4()),
            system_message=sys_msg,
        ).with_model("anthropic", "claude-sonnet-4-6")
        raw = await chat.send_message(UserMessage(text=user_txt))
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?", "", cleaned).strip()
            cleaned = re.sub(r"```$", "", cleaned).strip()
        data = json.loads(cleaned)
        return PitchEmailResponse(
            subject=str(data.get("subject", "")).strip(),
            body=str(data.get("body", "")).strip(),
            source="llm",
        )
    except Exception as e:
        logging.exception("Pitch email LLM failed, falling back: %s", e)
        return _fallback_pitch(track, req.agency, req.campaign, req.contact_first_name)


# ---------------------------------------------------------------------------
# Deal Rooms — shareable link for a briefing, agency can vote on tracks
# ---------------------------------------------------------------------------
def _new_code(n: int = 6) -> str:
    import secrets
    alphabet = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
    return "".join(secrets.choice(alphabet) for _ in range(n))


class CreateDealRoomRequest(BaseModel):
    briefing_id: str
    track_ids: List[str]
    quotes: List[LicenseQuoteRequest] = Field(default_factory=list)  # optional per-track params


class DealRoomTrack(BaseModel):
    track_id: str
    quote_low: int
    quote_mid: int
    quote_high: int
    votes_up: int = 0
    votes_down: int = 0
    plays: int = 0
    comments: List[Dict] = Field(default_factory=list)


class DealRoomResponse(BaseModel):
    code: str
    briefing_id: str
    briefing: dict
    tracks: List[dict]  # enriched tracks
    quotes: List[DealRoomTrack]
    created_at: str


def _compute_quote(track: dict, req: Optional[LicenseQuoteRequest]) -> DealRoomTrack:
    """Compute low/mid/high (BRL) for a deal-room track. If no params, use base fee."""
    if req is None:
        base = track["base_price_brl"]
        return DealRoomTrack(
            track_id=track["id"],
            quote_low=int(base * 0.85),
            quote_mid=base,
            quote_high=int(base * 1.2),
        )
    t_m = TERRITORY_MULT.get(req.territory, 1.0)
    m_m = MEDIA_MULT.get(req.media, 1.0)
    d_m = DURATION_MULT.get(req.duration_months, 1.0)
    e_m = EXCLUSIVITY_MULT.get(req.exclusivity, 1.0)
    total = t_m * m_m * d_m * e_m
    mid = int(track["base_price_brl"] * total)
    return DealRoomTrack(
        track_id=track["id"],
        quote_low=int(mid * 0.85),
        quote_mid=mid,
        quote_high=int(mid * 1.2),
    )


def _briefing_by_id(bid: str) -> Optional[dict]:
    for b in BRIEFINGS:
        if b["id"] == bid:
            return b
    return None


@api_router.post("/deal-rooms", response_model=DealRoomResponse)
async def create_deal_room(req: CreateDealRoomRequest):
    brief = _briefing_by_id(req.briefing_id)
    if not brief:
        raise HTTPException(status_code=404, detail="Briefing not found")
    tracks = []
    quote_reqs = req.quotes if req.quotes else [None] * len(req.track_ids)
    dr_tracks: List[DealRoomTrack] = []
    for i, tid in enumerate(req.track_ids):
        t = get_track(tid)
        if not t:
            continue
        tracks.append(t)
        qreq = quote_reqs[i] if i < len(quote_reqs) else None
        dr_tracks.append(_compute_quote(t, qreq))

    if not tracks:
        raise HTTPException(status_code=400, detail="No valid tracks to shortlist")

    # Try up to 5 times to get a unique code
    for _ in range(5):
        code = _new_code()
        existing = await db.deal_rooms.find_one({"code": code})
        if not existing:
            break
    else:
        code = _new_code(8)

    doc = {
        "code": code,
        "briefing_id": brief["id"],
        "track_ids": [t["id"] for t in tracks],
        "quotes": [q.model_dump() for q in dr_tracks],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.deal_rooms.insert_one(doc)

    return DealRoomResponse(
        code=code,
        briefing_id=brief["id"],
        briefing=brief,
        tracks=tracks,
        quotes=dr_tracks,
        created_at=doc["created_at"],
    )


@api_router.get("/deal-rooms/{code}", response_model=DealRoomResponse)
async def get_deal_room(code: str):
    doc = await db.deal_rooms.find_one({"code": code.upper()}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Deal room not found")
    brief = _briefing_by_id(doc["briefing_id"])
    if not brief:
        raise HTTPException(status_code=404, detail="Briefing no longer available")
    tracks = [get_track(tid) for tid in doc["track_ids"] if get_track(tid)]
    quotes = [DealRoomTrack(**q) for q in doc["quotes"]]
    return DealRoomResponse(
        code=doc["code"],
        briefing_id=doc["briefing_id"],
        briefing=brief,
        tracks=tracks,
        quotes=quotes,
        created_at=doc["created_at"],
    )


class VoteRequest(BaseModel):
    track_id: str
    vote: Literal["up", "down"]


@api_router.post("/deal-rooms/{code}/vote", response_model=DealRoomResponse)
async def vote_deal_room(code: str, req: VoteRequest):
    field = "votes_up" if req.vote == "up" else "votes_down"
    result = await db.deal_rooms.update_one(
        {"code": code.upper(), "quotes.track_id": req.track_id},
        {"$inc": {f"quotes.$.{field}": 1}},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Deal room or track not found")
    return await get_deal_room(code)


class PlayRequest(BaseModel):
    track_id: str


@api_router.post("/deal-rooms/{code}/play", response_model=DealRoomResponse)
async def play_deal_room(code: str, req: PlayRequest):
    result = await db.deal_rooms.update_one(
        {"code": code.upper(), "quotes.track_id": req.track_id},
        {"$inc": {"quotes.$.plays": 1}},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Deal room or track not found")
    return await get_deal_room(code)


class CommentRequest(BaseModel):
    track_id: str
    text: str
    author: str = "Guest"


@api_router.post("/deal-rooms/{code}/comment", response_model=DealRoomResponse)
async def comment_deal_room(code: str, req: CommentRequest):
    text = req.text.strip()[:400]
    if not text:
        raise HTTPException(status_code=400, detail="Empty comment")
    comment = {
        "author": req.author.strip()[:60] or "Guest",
        "text": text,
        "at": datetime.now(timezone.utc).isoformat(),
    }
    result = await db.deal_rooms.update_one(
        {"code": code.upper(), "quotes.track_id": req.track_id},
        {"$push": {"quotes.$.comments": comment}},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Deal room or track not found")
    return await get_deal_room(code)


@api_router.get("/deal-rooms/{code}/analytics")
async def deal_room_analytics(code: str):
    room = await get_deal_room(code)
    quotes = room.quotes
    if not quotes:
        return {"code": room.code, "total_plays": 0, "total_votes": 0,
                "winner": None, "leaderboard": [], "activity": []}

    def score(q):
        return q.votes_up * 3 + q.plays - q.votes_down * 2

    leaderboard = []
    for q in quotes:
        t = next((x for x in room.tracks if x["id"] == q.track_id), None)
        if not t:
            continue
        leaderboard.append({
            "track_id": q.track_id,
            "title": t["title"],
            "artist": t["artist"],
            "artwork_url": t["artwork_url"],
            "plays": q.plays,
            "votes_up": q.votes_up,
            "votes_down": q.votes_down,
            "comments_count": len(q.comments),
            "quote_mid": q.quote_mid,
            "score": score(q),
        })
    leaderboard.sort(key=lambda r: r["score"], reverse=True)
    winner = leaderboard[0] if leaderboard else None

    total_plays = sum(q.plays for q in quotes)
    total_votes = sum(q.votes_up + q.votes_down for q in quotes)
    total_comments = sum(len(q.comments) for q in quotes)

    # activity feed (last 8 comments across tracks)
    activity: List[Dict] = []
    for q in quotes:
        t = next((x for x in room.tracks if x["id"] == q.track_id), None)
        for c in q.comments:
            activity.append({
                "track_id": q.track_id,
                "track_title": t["title"] if t else q.track_id,
                "author": c["author"],
                "text": c["text"],
                "at": c["at"],
            })
    activity.sort(key=lambda a: a["at"], reverse=True)
    activity = activity[:8]

    return {
        "code": room.code,
        "briefing_project": room.briefing.get("project"),
        "briefing_client": room.briefing.get("client"),
        "total_plays": total_plays,
        "total_votes": total_votes,
        "total_comments": total_comments,
        "winner": winner,
        "leaderboard": leaderboard,
        "activity": activity,
    }


# ---------------------------------------------------------------------------
# Deals — pipeline persistente (briefings internos + criação direta no app)
# ---------------------------------------------------------------------------
_ALLOWED_STATUS = {"urgente", "em-negociação", "shortlist", "fechado"}
_ALLOWED_DURATIONS = {3, 6, 12, 24, 60}


def _validate_deadline(value: Optional[str]) -> Optional[str]:
    """Aceita YYYY-MM-DD ou None/''. Rejeita outros formatos. Normaliza zero-padding."""
    if value is None:
        return None
    s = value.strip()
    if not s:
        return None
    try:
        parsed = datetime.strptime(s, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"deadline inválida (use AAAA-MM-DD): {value!r}",
        )
    # Sempre retorna com zero-padding (2027-3-15 -> 2027-03-15)
    return parsed.strftime("%Y-%m-%d")


def _validate_status(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    if value not in _ALLOWED_STATUS:
        raise HTTPException(
            status_code=400,
            detail=f"status inválido: {value!r}. Use um de {sorted(_ALLOWED_STATUS)}",
        )
    return value


def _validate_duration(value: Optional[int]) -> Optional[int]:
    if value is None:
        return None
    if value not in _ALLOWED_DURATIONS:
        raise HTTPException(
            status_code=400,
            detail=f"duration_months inválido: {value}. Use um de {sorted(_ALLOWED_DURATIONS)}",
        )
    return int(value)


class DealCreateRequest(BaseModel):
    client: str = Field(..., min_length=1, max_length=120)
    project: str = Field(..., min_length=1, max_length=120)
    brief: str = Field("", max_length=1200)
    budget_brl: int = Field(0, ge=0)
    media: str = "TV + Digital"
    territory: str = "Brasil"
    duration_months: int = 6
    exclusivity: str = "não-exclusivo"
    status: str = "em-negociação"
    deadline: Optional[str] = None  # ISO date (yyyy-mm-dd)


class DealUpdateRequest(BaseModel):
    client: Optional[str] = Field(None, min_length=1, max_length=120)
    project: Optional[str] = Field(None, min_length=1, max_length=120)
    brief: Optional[str] = Field(None, max_length=1200)
    budget_brl: Optional[int] = Field(None, ge=0)
    media: Optional[str] = None
    territory: Optional[str] = None
    duration_months: Optional[int] = None
    exclusivity: Optional[str] = None
    status: Optional[str] = None  # urgente, em-negociação, shortlist, fechado
    deadline: Optional[str] = None


def _deal_doc_to_dict(doc: dict) -> dict:
    """Transforma o doc Mongo para o formato Briefing compatível com a API."""
    return {
        "id": doc["id"],
        "client": doc["client"],
        "project": doc["project"],
        "brief": doc.get("brief", ""),
        "budget_brl": int(doc.get("budget_brl", 0)),
        "media": doc.get("media", "TV + Digital"),
        "territory": doc.get("territory", "Brasil"),
        "duration_months": int(doc.get("duration_months", 6)),
        "exclusivity": doc.get("exclusivity", "não-exclusivo"),
        "status": doc.get("status", "em-negociação"),
        "deadline": doc.get("deadline"),
        "matched_tracks": doc.get("matched_tracks", []),
        "saved_quotes": doc.get("saved_quotes", []),
        "generated_docs": doc.get("generated_docs", []),
        "created_at": doc.get("created_at", ""),
        "updated_at": doc.get("updated_at", doc.get("created_at", "")),
        "sort_index": int(doc.get("sort_index", 0)),
        "custom": True,
    }


async def _all_deals() -> List[dict]:
    """Deals = briefings estáticos + custom criados pelo usuário (Mongo).
    Custom deals vêm primeiro, ordenados por `sort_index` (ascendente) dentro
    de cada status — mantém a ordem definida pelo usuário no Kanban."""
    custom_docs = await db.deals.find({}, {"_id": 0}).sort("sort_index", 1).to_list(500)
    customs = [_deal_doc_to_dict(d) for d in custom_docs]
    out = []
    for b in BRIEFINGS:
        out.append({
            **b,
            "deadline": b.get("deadline"),
            "saved_quotes": [],
            "generated_docs": [],
            "updated_at": b.get("created_at", ""),
            "sort_index": 999_999,  # built-in fica sempre no final
            "custom": False,
        })
    return customs + out


async def _find_deal(deal_id: str) -> Optional[dict]:
    doc = await db.deals.find_one({"id": deal_id}, {"_id": 0})
    if doc:
        return _deal_doc_to_dict(doc)
    for b in BRIEFINGS:
        if b["id"] == deal_id:
            return {
                **b,
                "deadline": b.get("deadline"),
                "saved_quotes": [],
                "generated_docs": [],
                "updated_at": b.get("created_at", ""),
                "custom": False,
            }
    return None


@api_router.get("/deals")
async def list_deals():
    """Pipeline unificado de deals (built-in + criados no app).
    Mantém a ordem definida pelo usuário no Kanban (custom: sort_index asc;
    built-in: no final)."""
    deals = await _all_deals()
    # Enriquecer com tracks
    enriched = []
    for d in deals:
        tracks = [get_track(tid) for tid in d.get("matched_tracks", []) if get_track(tid)]
        enriched.append({**d, "tracks": tracks})
    return enriched


@api_router.get("/deals/{deal_id}")
async def get_deal(deal_id: str):
    d = await _find_deal(deal_id)
    if not d:
        raise HTTPException(status_code=404, detail="Deal não encontrado")
    tracks = [get_track(tid) for tid in d.get("matched_tracks", []) if get_track(tid)]
    return {**d, "tracks": tracks}


@api_router.post("/deals")
async def create_deal(req: DealCreateRequest):
    """Cria um novo deal custom no pipeline."""
    _validate_status(req.status)
    _validate_duration(req.duration_months)
    deadline_clean = _validate_deadline(req.deadline)
    deal_id = f"deal_{uuid.uuid4().hex[:10]}"
    now = datetime.now(timezone.utc).isoformat()
    # Pega o maior sort_index da coluna de destino + 1 (deal entra no final)
    last = await db.deals.find({"status": req.status}).sort("sort_index", -1).limit(1).to_list(1)
    next_idx = (last[0].get("sort_index", 0) + 1) if last else 0
    doc = {
        "id": deal_id,
        "client": req.client.strip(),
        "project": req.project.strip(),
        "brief": req.brief.strip(),
        "budget_brl": int(req.budget_brl),
        "media": req.media,
        "territory": req.territory,
        "duration_months": int(req.duration_months),
        "exclusivity": req.exclusivity,
        "status": req.status,
        "deadline": deadline_clean,
        "matched_tracks": [],
        "saved_quotes": [],
        "generated_docs": [],
        "sort_index": next_idx,
        "created_at": now,
        "updated_at": now,
    }
    await db.deals.insert_one(doc)
    return _deal_doc_to_dict(doc)


@api_router.patch("/deals/{deal_id}")
async def update_deal(deal_id: str, req: DealUpdateRequest):
    """Atualiza qualquer campo do deal (status, deadline, briefing, etc).
    Só funciona em deals custom (não altera briefings estáticos).

    Para LIMPAR deadline mande `{"deadline": ""}` ou `null` via JSON (chave presente)."""
    doc = await db.deals.find_one({"id": deal_id})
    if not doc:
        raise HTTPException(
            status_code=400,
            detail="Só é possível editar deals criados no app",
        )
    _validate_status(req.status)
    _validate_duration(req.duration_months)

    update: Dict[str, Any] = {"updated_at": datetime.now(timezone.utc).isoformat()}
    # Usa model_fields_set para saber quais chaves vieram no JSON (permite null)
    body_keys = req.model_fields_set

    for field in (
        "client", "project", "brief", "budget_brl", "media",
        "territory", "duration_months", "exclusivity", "status",
    ):
        if field in body_keys:
            val = getattr(req, field)
            if val is None:
                continue
            if field in ("client", "project", "brief") and isinstance(val, str):
                val = val.strip()
            update[field] = val

    # Se mudou de coluna, zera para o fim da nova coluna
    if "status" in update and update["status"] != doc.get("status"):
        last = await db.deals.find({"status": update["status"]}).sort("sort_index", -1).limit(1).to_list(1)
        update["sort_index"] = (last[0].get("sort_index", 0) + 1) if last else 0

    if "deadline" in body_keys:
        update["deadline"] = _validate_deadline(req.deadline)

    if len(update) > 1:
        await db.deals.update_one({"id": deal_id}, {"$set": update})
    updated = await db.deals.find_one({"id": deal_id}, {"_id": 0})
    return _deal_doc_to_dict(updated)


class ReorderRequest(BaseModel):
    direction: Literal["up", "down"]


class BulkReorderRequest(BaseModel):
    status: str
    ordered_ids: List[str]


@api_router.post("/deals/reorder-column")
async def reorder_column(req: BulkReorderRequest):
    """Aplica a ordem completa de uma coluna (ordered_ids na sequência
    desejada). Usado pelo drag-and-drop no Kanban: o cliente envia a lista
    reordenada e o backend grava sort_index incremental em todos os deals."""
    _validate_status(req.status)
    # Atualiza em batch: sort_index = posição na lista
    for idx, deal_id in enumerate(req.ordered_ids):
        await db.deals.update_one(
            {"id": deal_id, "status": req.status},
            {"$set": {"sort_index": idx}},
        )
    # Devolve coluna atualizada
    updated = await db.deals.find(
        {"status": req.status, "id": {"$in": req.ordered_ids}}, {"_id": 0}
    ).sort("sort_index", 1).to_list(500)
    return [_deal_doc_to_dict(d) for d in updated]


@api_router.post("/deals/{deal_id}/reorder")
async def reorder_deal(deal_id: str, req: ReorderRequest):
    """Move o deal uma posição para cima ou para baixo dentro da coluna.
    Persiste a ordem no `sort_index` do Mongo para sobreviver a refreshes."""
    doc = await db.deals.find_one({"id": deal_id})
    if not doc:
        raise HTTPException(status_code=400, detail="Só é possível reordenar deals criados no app")

    # Pega todos os deals da mesma coluna, ordenados
    column = await db.deals.find({"status": doc["status"]}).sort("sort_index", 1).to_list(500)
    ids = [d["id"] for d in column]
    if deal_id not in ids:
        raise HTTPException(status_code=404, detail="Deal não está na coluna atual")
    idx = ids.index(deal_id)
    target = idx - 1 if req.direction == "up" else idx + 1
    if target < 0 or target >= len(ids):
        # Já está no topo/fim, no-op
        return _deal_doc_to_dict(doc)

    # Swap sort_index entre o deal e o vizinho
    neighbor = column[target]
    my_idx = doc.get("sort_index", idx)
    neighbor_idx = neighbor.get("sort_index", target)
    await db.deals.update_one({"id": deal_id}, {"$set": {"sort_index": neighbor_idx}})
    await db.deals.update_one({"id": neighbor["id"]}, {"$set": {"sort_index": my_idx}})

    updated = await db.deals.find_one({"id": deal_id}, {"_id": 0})
    return _deal_doc_to_dict(updated)


class AddTrackRequest(BaseModel):
    track_id: str


@api_router.post("/deals/{deal_id}/tracks")
async def add_track_to_deal(deal_id: str, req: AddTrackRequest):
    """Adiciona uma faixa ao deal (sem cotação ainda)."""
    track = get_track(req.track_id)
    if not track:
        raise HTTPException(status_code=404, detail="Faixa não encontrada")
    # Só permite em deals custom (Mongo)
    doc = await db.deals.find_one({"id": deal_id})
    if not doc:
        raise HTTPException(status_code=400, detail="Só é possível adicionar faixas em deals criados no app")
    if req.track_id in doc.get("matched_tracks", []):
        return _deal_doc_to_dict(doc)
    await db.deals.update_one(
        {"id": deal_id},
        {"$addToSet": {"matched_tracks": req.track_id}},
    )
    updated = await db.deals.find_one({"id": deal_id}, {"_id": 0})
    return _deal_doc_to_dict(updated)


class SavedQuote(BaseModel):
    track_id: str
    option_label: str = Field("Opção 1", max_length=40)
    territory: str
    media: str
    duration_months: int
    exclusivity: str
    low_brl: int
    mid_brl: int
    high_brl: int
    note: Optional[str] = Field(None, max_length=400)


@api_router.post("/deals/{deal_id}/quotes")
async def save_quote_to_deal(deal_id: str, req: SavedQuote):
    """Salva uma proposta/opção para o cliente dentro do deal."""
    if not get_track(req.track_id):
        raise HTTPException(status_code=404, detail="Faixa não encontrada")
    doc = await db.deals.find_one({"id": deal_id})
    if not doc:
        raise HTTPException(status_code=400, detail="Só é possível salvar cotações em deals criados no app")
    saved = {
        **req.model_dump(),
        "id": f"quote_{uuid.uuid4().hex[:8]}",
        "saved_at": datetime.now(timezone.utc).isoformat(),
    }
    update = {"$push": {"saved_quotes": saved}}
    # Garante a faixa também no deal
    if req.track_id not in doc.get("matched_tracks", []):
        update["$addToSet"] = {"matched_tracks": req.track_id}
    await db.deals.update_one({"id": deal_id}, update)
    updated = await db.deals.find_one({"id": deal_id}, {"_id": 0})
    return _deal_doc_to_dict(updated)


@api_router.delete("/deals/{deal_id}/quotes/{quote_id}")
async def delete_saved_quote(deal_id: str, quote_id: str):
    result = await db.deals.update_one(
        {"id": deal_id},
        {"$pull": {"saved_quotes": {"id": quote_id}}},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Deal não encontrado")
    doc = await db.deals.find_one({"id": deal_id}, {"_id": 0})
    return _deal_doc_to_dict(doc)


@api_router.get("/deals/{deal_id}/docs")
async def list_deal_docs(deal_id: str):
    """Lista pacotes de documentos previamente gerados para o deal.
    O frontend usa isso pra mostrar botões 'baixar' sem precisar re-gerar."""
    deal = await _find_deal(deal_id)
    if not deal:
        raise HTTPException(status_code=404, detail="Deal não encontrado")
    return {
        "deal_id": deal_id,
        "packages": deal.get("generated_docs", []),
    }


@api_router.delete("/deals/{deal_id}/tracks/{track_id}")
async def remove_track_from_deal(deal_id: str, track_id: str):
    result = await db.deals.update_one(
        {"id": deal_id},
        {"$pull": {"matched_tracks": track_id, "saved_quotes": {"track_id": track_id}}},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Deal não encontrado")
    doc = await db.deals.find_one({"id": deal_id}, {"_id": 0})
    return _deal_doc_to_dict(doc)


# ---------------------------------------------------------------------------
# Pitch Package — documentos executivos que vão junto do e-mail
# ---------------------------------------------------------------------------
class PitchPackageRequest(BaseModel):
    track_id: str
    deal_id: Optional[str] = None


def _derive_multipliers(deal: Optional[dict]) -> Dict[str, Any]:
    """Converte labels PT-BR do deal em chaves de multiplicador + retorna rótulos para exibir."""
    from catalog import TERRITORY_MULT, MEDIA_MULT, DURATION_MULT, EXCLUSIVITY_MULT

    territory_key = "brasil"
    media_key = "digital"
    duration_m = 6
    exclusivity_key = "não-exclusivo"
    territory_label = "Brasil"
    media_label = "Digital"
    exclusivity_label = "Não-exclusivo"

    if deal:
        territory_label = deal.get("territory", territory_label)
        media_label = deal.get("media", media_label)
        duration_m = int(deal.get("duration_months", duration_m))
        exclusivity_label = deal.get("exclusivity", exclusivity_label)
        lt = territory_label.lower().strip()
        if "mundial" in lt or "worldwide" in lt:
            territory_key = "mundial"
        elif "latam" in lt:
            territory_key = "latam"
        elif "lusofon" in lt:
            territory_key = "brasil-lusofonia"
        else:
            territory_key = "brasil"
        lm = media_label.lower().strip()
        if "cinema" in lm: media_key = "cinema"
        elif "stream" in lm: media_key = "streaming"
        elif "aberta" in lm: media_key = "tv-aberta"
        elif "fechada" in lm: media_key = "tv-fechada"
        elif "ooh" in lm: media_key = "ooh"
        elif "social" in lm or "redes" in lm: media_key = "redes-sociais"
        elif "game" in lm: media_key = "game"
        elif "rádio" in lm or "radio" in lm: media_key = "radio"
        else: media_key = "digital"
        lx = exclusivity_label.lower().strip()
        if "totalmente" in lx: exclusivity_key = "totalmente-exclusivo"
        elif "categoria" in lx: exclusivity_key = "exclusivo-categoria"
        else: exclusivity_key = "não-exclusivo"

    return {
        "territory_label": territory_label,
        "media_label": media_label,
        "exclusivity_label": exclusivity_label,
        "duration_m": duration_m,
        "terr_mult": TERRITORY_MULT.get(territory_key, 1.0),
        "med_mult": MEDIA_MULT.get(media_key, 0.55),
        "dur_mult": DURATION_MULT.get(duration_m, 1.0),
        "excl_mult": EXCLUSIVITY_MULT.get(exclusivity_key, 1.0),
    }


def _brl_ptbr(n: int) -> str:
    """Formata inteiro em BRL no formato pt-BR: 1.234.567."""
    return f"R$ {n:,.0f}".replace(",", "X").replace(".", ",").replace("X", ".")


@api_router.post("/pitch-package")
async def pitch_package(req: PitchPackageRequest):
    """Gera dois documentos executivos para um pitch:
    1) One-pager da faixa (track_onepager)
    2) Resumo do deal (deal_brief) — se um deal foi anexado
    Retorna URLs internas para download/preview.
    """
    track = get_track(req.track_id)
    if not track:
        raise HTTPException(status_code=404, detail="Faixa não encontrada")

    deal = None
    if req.deal_id:
        deal = await _find_deal(req.deal_id)

    # Pré-calcula o fee para exibir no card
    base = int(track["base_price_brl"])
    mults = _derive_multipliers(deal)
    multiplier = mults["terr_mult"] * mults["med_mult"] * mults["dur_mult"] * mults["excl_mult"]
    mid = int(base * multiplier)
    low = int(mid * 0.85)
    high = int(mid * 1.20)

    # Preparar snapshot resumido (o frontend exibe esses blocos antes do e-mail)
    onepager_url = f"/api/pitch-package/{req.track_id}/onepager.pdf"
    if req.deal_id:
        onepager_url += f"?deal_id={req.deal_id}"

    onepager = {
        "kind": "onepager",
        "title": f"One-pager: {track['title']} — {track['artist']}",
        "sections": [
            {
                "label": "Ficha técnica",
                "value": f"{track['genre']} · {track['year']} · {track['bpm']} BPM · {track['key']} · duração {track['duration_sec']}s · pico @ {track['peak_moment_sec']}s",
            },
            {
                "label": "Mood",
                "value": ", ".join(track["mood"]),
            },
            {
                "label": "Direitos",
                "value": (
                    f"Gravação & publicação sob {track.get('label','Sony Music')}. "
                    f"Compositores: {', '.join(track['composers'])}. "
                    f"{'Sem samples — 100% original.' if not track['has_samples'] else 'Contém samples pré-liberados.'} "
                    f"Territórios disponíveis: {', '.join(track['territories_available'])}."
                ),
            },
            {
                "label": "Sinal cultural",
                "value": f"TikTok {track['tiktok_score']} · Reels {track['reels_score']} · Shorts {track['youtube_score']} · tendência {track['trending_delta']}",
            },
            {
                "label": "Cálculo do fee",
                "value": (
                    f"Base {_brl_ptbr(base)} × território {mults['terr_mult']:.2f} × mídia {mults['med_mult']:.2f} × "
                    f"prazo {mults['dur_mult']:.2f} × exclusividade {mults['excl_mult']:.2f} "
                    f"= {_brl_ptbr(mid)} (faixa {_brl_ptbr(low)}–{_brl_ptbr(high)})"
                ),
            },
        ],
        "download_url": onepager_url,
    }

    deal_doc = None
    pitch_deck = None
    if deal:
        deal_doc = {
            "kind": "deal_brief",
            "title": f"Resumo do Deal: {deal['project']}",
            "sections": [
                {"label": "Cliente", "value": deal["client"]},
                {"label": "Projeto", "value": deal["project"]},
                {"label": "Briefing", "value": deal.get("brief", "") or "—"},
                {
                    "label": "Mídia / Território / Prazo",
                    "value": f"{deal['media']} · {deal['territory']} · {deal['duration_months']} meses · {deal['exclusivity']}",
                },
                {
                    "label": "Budget indicado",
                    "value": _brl_ptbr(int(deal.get("budget_brl", 0))),
                },
                {
                    "label": "Faixas na shortlist",
                    "value": f"{len(deal.get('matched_tracks',[]))} faixa(s)",
                },
            ],
            "download_url": f"/api/pitch-package/deal/{deal['id']}.pdf",
        }
        pitch_deck = {
            "kind": "pitch_deck",
            "title": f"Deck de apresentação: {deal['project']}",
            "sections": [
                {
                    "label": "Formato",
                    "value": "PPTX 16:9 · marca Sony Music · pronto para enviar ao cliente",
                },
                {
                    "label": "Slides",
                    "value": "Capa · Briefing · 1 slide por faixa com ficha + fee · Próximos passos",
                },
            ],
            "download_url": f"/api/pitch-package/deal/{deal['id']}.pptx",
        }

    documents = [d for d in (onepager, deal_doc, pitch_deck) if d]

    # Persistir o pacote no deal — assim o usuário pode baixar mais tarde
    # sem re-gerar, mas pode re-gerar (sobrescreve) sempre que quiser.
    if deal and deal.get("custom"):
        now = datetime.now(timezone.utc).isoformat()
        package = {
            "id": f"pkg_{uuid.uuid4().hex[:8]}",
            "track_id": req.track_id,
            "track_title": track["title"],
            "track_artist": track["artist"],
            "documents": documents,
            "generated_at": now,
        }
        # Sobrescreve qualquer pacote anterior para esta faixa
        await db.deals.update_one(
            {"id": deal["id"]},
            {
                "$pull": {"generated_docs": {"track_id": req.track_id}},
            },
        )
        await db.deals.update_one(
            {"id": deal["id"]},
            {
                "$push": {"generated_docs": package},
                "$set": {"updated_at": now},
            },
        )

    return {
        "track_id": track["id"],
        "deal_id": req.deal_id,
        "fee_mid_brl": mid,
        "fee_low_brl": low,
        "fee_high_brl": high,
        "documents": documents,
    }


@api_router.get("/pitch-package/{track_id}/onepager.pdf")
async def pitch_onepager_pdf(track_id: str, deal_id: Optional[str] = None):
    """Renderiza o one-pager detalhado como PDF via WeasyPrint.

    Se `deal_id` for passado, o PDF inclui o cálculo real da cotação (base × mults).
    Caso contrário, mostra o fee base com explicação dos multiplicadores.
    """
    from weasyprint import HTML
    import html as html_mod
    track = get_track(track_id)
    if not track:
        raise HTTPException(status_code=404, detail="Faixa não encontrada")

    def e(v) -> str:
        return html_mod.escape(str(v))

    def brl(n: int) -> str:
        return f"R$ {n:,.0f}".replace(",", "X").replace(".", ",").replace("X", ".")

    # Fee breakdown: usa os multiplicadores do deal se existir, senão mostra padrão
    base = int(track["base_price_brl"])
    deal_info = None
    territory_key = "brasil"
    media_key = "digital"
    duration_m = 6
    exclusivity_key = "não-exclusivo"
    territory_label = "Brasil"
    media_label = "Digital"
    exclusivity_label = "Não-exclusivo"

    if deal_id:
        deal_info = await _find_deal(deal_id)
        if deal_info:
            # Map readable values to known multiplier keys (best-effort)
            territory_label = deal_info.get("territory", territory_label)
            media_label = deal_info.get("media", media_label)
            duration_m = int(deal_info.get("duration_months", duration_m))
            exclusivity_label = deal_info.get("exclusivity", exclusivity_label)
            lt = territory_label.lower().strip()
            if "mundial" in lt or "worldwide" in lt:
                territory_key = "mundial"
            elif "latam" in lt:
                territory_key = "latam"
            elif "lusofon" in lt:
                territory_key = "brasil-lusofonia"
            else:
                territory_key = "brasil"
            lm = media_label.lower().strip()
            if "cinema" in lm: media_key = "cinema"
            elif "stream" in lm: media_key = "streaming"
            elif "aberta" in lm: media_key = "tv-aberta"
            elif "fechada" in lm: media_key = "tv-fechada"
            elif "oooh" in lm or "ooh" in lm: media_key = "ooh"
            elif "social" in lm or "redes" in lm: media_key = "redes-sociais"
            elif "game" in lm: media_key = "game"
            elif "rádio" in lm or "radio" in lm: media_key = "radio"
            else: media_key = "digital"
            lx = exclusivity_label.lower().strip()
            if "totalmente" in lx: exclusivity_key = "totalmente-exclusivo"
            elif "categoria" in lx: exclusivity_key = "exclusivo-categoria"
            else: exclusivity_key = "não-exclusivo"

    from catalog import TERRITORY_MULT, MEDIA_MULT, DURATION_MULT, EXCLUSIVITY_MULT
    terr_mult = TERRITORY_MULT.get(territory_key, 1.0)
    med_mult = MEDIA_MULT.get(media_key, 0.55)
    dur_mult = DURATION_MULT.get(duration_m, 1.0)
    excl_mult = EXCLUSIVITY_MULT.get(exclusivity_key, 1.0)
    multiplier = terr_mult * med_mult * dur_mult * excl_mult
    mid = int(base * multiplier)
    low = int(mid * 0.85)
    high = int(mid * 1.20)

    samples_line = (
        "contém pré-liberados" if track["has_samples"]
        else "sem samples — 100% original"
    )

    deal_context_html = ""
    if deal_info:
        deal_context_html = (
            "<h2>Contexto do deal</h2>"
            f"<div class=\"row\"><b>{e(deal_info['client'])}</b> — {e(deal_info['project'])}</div>"
            f"<div class=\"row\">{e(deal_info.get('brief','') or '—')}</div>"
        )

    # Carrega o wordmark Sony Music em base64 para embutir no HTML (PDF)
    import base64
    wordmark_path = Path(__file__).parent / "static" / "sony_music_wordmark.png"
    wordmark_b64 = base64.b64encode(wordmark_path.read_bytes()).decode() if wordmark_path.exists() else ""
    wordmark_img = (
        f"<img src='data:image/png;base64,{wordmark_b64}' alt='Sony Music' style='height:40px;'/>"
        if wordmark_b64 else "<div style='font:800 20px Georgia,serif;color:#fff;letter-spacing:4px;'>SONY MUSIC</div>"
    )

    # Carrega a capa oficial do álbum em base64 para o header hero
    cover_img_html = ""
    artwork_url = track.get("artwork_url", "") or ""
    cover_name = artwork_url.rstrip("/").split("/")[-1].split("?")[0]
    if re.fullmatch(r"(cover_[a-f0-9]+|official_trk_[0-9]+)\.(jpg|jpeg|png|webp)", cover_name):
        cover_path = Path(__file__).parent / "static" / "covers" / cover_name
        if cover_path.exists():
            cover_b64 = base64.b64encode(cover_path.read_bytes()).decode()
            ext = cover_name.rsplit(".", 1)[-1].lower()
            mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
            cover_img_html = (
                f"<img src='data:{mime};base64,{cover_b64}' alt='capa' "
                "class='cover-art' />"
            )

    mood_pills = "".join(f"<span class=\"pill\">{e(m)}</span>" for m in track["mood"])
    composers_str = ", ".join(track['composers'])

    html = f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>One-pager · {e(track['title'])}</title>
<style>
  @page {{ size: A4; margin: 0; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; color: #111; background: #fff; font-size: 11.5pt; line-height: 1.5; }}

  /* Header full-bleed */
  .hdr {{ background: #0A0A0A; color: #fff; padding: 28px 40px 20px; display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 4px solid #D91627; }}
  .hdr .doc-kind {{ font-size: 10pt; letter-spacing: 3px; color: #D91627; font-weight: 800; }}

  /* Hero band */
  .hero {{ padding: 40px 40px 28px; border-bottom: 1px solid #ececec; display: table; width: 100%; }}
  .hero-cell {{ display: table-cell; vertical-align: middle; }}
  .hero-text {{ width: 68%; padding-right: 20px; }}
  .hero-cover {{ width: 32%; text-align: right; }}
  .hero .eyebrow {{ font-size: 9pt; letter-spacing: 3px; color: #D91627; font-weight: 800; }}
  .hero h1 {{ font-family: Georgia, 'Times New Roman', serif; font-size: 34pt; letter-spacing: -1.5px; line-height: 1.02; margin-top: 8px; color: #111; }}
  .hero .artist {{ font-size: 13pt; color: #555; margin-top: 10px; }}
  .cover-art {{ width: 160px; height: 160px; object-fit: cover; border-radius: 6px; box-shadow: 0 4px 16px rgba(0,0,0,0.12); border: 3px solid #D91627; }}

  /* Content */
  .content {{ padding: 24px 40px 0; }}
  .cols {{ display: table; width: 100%; border-spacing: 16px 0; margin-top: 8px; }}
  .col {{ display: table-cell; width: 50%; vertical-align: top; }}
  .section-label {{ font-size: 8.5pt; letter-spacing: 2.5px; color: #D91627; font-weight: 800; margin: 20px 0 8px; }}
  .kv {{ display: flex; justify-content: space-between; padding: 7px 0; border-bottom: 1px solid #eee; font-size: 10.5pt; }}
  .kv:last-child {{ border-bottom: none; }}
  .k {{ color: #777; }}
  .v {{ color: #111; font-weight: 600; text-align: right; max-width: 65%; }}
  .pills {{ margin-top: 6px; }}
  .pill {{ display: inline-block; font-size: 8.5pt; padding: 3px 10px; border-radius: 10px; background: #f3f3f3; color: #333; margin: 0 4px 4px 0; font-weight: 500; }}

  /* Fee card */
  .fee {{ margin: 28px 40px 0; background: linear-gradient(180deg, #0a0a0a 0%, #141414 100%); color: #fff; border-radius: 10px; padding: 22px 26px; position: relative; overflow: hidden; }}
  .fee::before {{ content: ''; position: absolute; top: 0; left: 0; width: 6px; height: 100%; background: #D91627; }}
  .fee-label {{ font-size: 9pt; letter-spacing: 2.5px; color: #D91627; font-weight: 800; }}
  .fee-big {{ font-family: Georgia, serif; font-size: 34pt; font-weight: 700; letter-spacing: -1.5px; margin-top: 4px; }}
  .fee-range {{ font-size: 10pt; color: #a8a8a8; margin-top: 2px; }}
  .calc {{ width: 100%; border-collapse: collapse; margin-top: 14px; font-size: 9.5pt; }}
  .calc th {{ color: #777; letter-spacing: 1.5px; font-size: 8pt; text-transform: uppercase; font-weight: 700; padding: 6px 0; text-align: left; border-bottom: 1px solid #2c2c2c; }}
  .calc td {{ padding: 7px 0; border-bottom: 1px solid #1c1c1c; color: #ddd; font-size: 10pt; }}
  .calc td:last-child {{ text-align: right; color: #fff; font-weight: 600; }}
  .calc tr.total td {{ color: #fff; font-weight: 800; border-bottom: none; padding-top: 10px; }}
  .calc tr.total td:last-child {{ color: #D91627; font-size: 12pt; }}

  .how {{ margin: 18px 40px 0; font-size: 10pt; color: #555; line-height: 1.6; padding: 14px 18px; background: #fafafa; border-left: 3px solid #D91627; }}

  .ftr {{ margin-top: 28px; padding: 16px 40px; border-top: 1px solid #ececec; display: flex; justify-content: space-between; font-size: 8.5pt; color: #888; }}
  .ftr b {{ color: #D91627; letter-spacing: 1.5px; }}
</style></head><body>

  <div class="hdr">
    {wordmark_img}
    <div style="text-align: right;">
      <div class="doc-kind">SYNC ONE-PAGER</div>
      <div style="font-size:9pt;color:#aaa;margin-top:2px;">Confidencial · {datetime.now().strftime('%d/%m/%Y')}</div>
    </div>
  </div>

  <div class="hero">
    <div class="hero-cell hero-text">
      <div class="eyebrow">FAIXA · TIER {e(track.get('tier','mid').upper())}</div>
      <h1>{e(track['title'])}</h1>
      <div class="artist">{e(track['artist'])} · {e(track['year'])} · {e(track.get('label','Sony Music'))}</div>
    </div>
    <div class="hero-cell hero-cover">
      {cover_img_html}
    </div>
  </div>

  <div class="content">
    <div class="cols">
      <div class="col">
        <div class="section-label">FICHA TÉCNICA</div>
        <div class="kv"><span class="k">Gênero</span><span class="v">{e(track['genre'])}</span></div>
        <div class="kv"><span class="k">BPM · Tom</span><span class="v">{e(track['bpm'])} · {e(track['key'])}</span></div>
        <div class="kv"><span class="k">Duração</span><span class="v">{e(track['duration_sec'])}s</span></div>
        <div class="kv"><span class="k">Pico (hook)</span><span class="v">@ {e(track['peak_moment_sec'])}s</span></div>
        <div class="kv"><span class="k">Energia</span><span class="v">{e(track['energy'])}</span></div>

        <div class="section-label">SINAL CULTURAL</div>
        <div class="kv"><span class="k">TikTok</span><span class="v">{e(track['tiktok_score'])}%</span></div>
        <div class="kv"><span class="k">Reels</span><span class="v">{e(track['reels_score'])}%</span></div>
        <div class="kv"><span class="k">Shorts</span><span class="v">{e(track['youtube_score'])}%</span></div>
        <div class="kv"><span class="k">Tendência (7d)</span><span class="v">{e(track['trending_delta'])}</span></div>
      </div>

      <div class="col">
        <div class="section-label">DIREITOS & CLEARANCE</div>
        <div class="kv"><span class="k">Compositores</span><span class="v">{e(composers_str)}</span></div>
        <div class="kv"><span class="k">Editora</span><span class="v">{e(track.get('publisher','—'))}</span></div>
        <div class="kv"><span class="k">Samples</span><span class="v">{e(samples_line)}</span></div>
        <div class="kv"><span class="k">Territórios</span><span class="v">{e(', '.join(track['territories_available']))}</span></div>

        <div class="section-label">MOOD</div>
        <div class="pills">{mood_pills}</div>
      </div>
    </div>

    {deal_context_html}
  </div>

  <div class="fee">
    <div class="fee-label">FEE ESTIMADO · {e(territory_label)} · {e(media_label)}</div>
    <div class="fee-big">{brl(mid)}</div>
    <div class="fee-range">Faixa de negociação: {brl(low)} — {brl(high)}</div>
    <table class="calc">
      <thead><tr><th>COMPONENTE</th><th style="text-align:right;">FATOR / VALOR</th></tr></thead>
      <tbody>
        <tr><td>Fee base · tier {e(track.get('tier','mid'))}</td><td>{brl(base)}</td></tr>
        <tr><td>Território: {e(territory_label)}</td><td>× {terr_mult:.2f}</td></tr>
        <tr><td>Mídia: {e(media_label)}</td><td>× {med_mult:.2f}</td></tr>
        <tr><td>Prazo: {e(duration_m)} meses</td><td>× {dur_mult:.2f}</td></tr>
        <tr><td>Exclusividade: {e(exclusivity_label)}</td><td>× {excl_mult:.2f}</td></tr>
        <tr class="total"><td>Fee central (×{multiplier:.2f})</td><td>{brl(mid)}</td></tr>
      </tbody>
    </table>
  </div>

  <div class="how">
    <b>Como lemos este fee:</b> o fee base é definido pelo tier catalográfico da faixa. Ele é multiplicado pelos 4 fatores do deal — território, mídia, prazo e exclusividade. O resultado é o valor central da cotação; a faixa de negociação aplica −15% / +20% para margem.
  </div>

  <div class="ftr">
    <span><b>SONY MUSIC BRASIL</b> · Sync Licensing</span>
    <span>Gerado em {datetime.now().strftime('%d/%m/%Y %H:%M')}</span>
  </div>

</body></html>"""
    pdf_bytes = HTML(string=html).write_pdf()
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="onepager-{track_id}.pdf"'},
    )


@api_router.get("/pitch-package/deal/{deal_id}.pdf")
async def pitch_deal_pdf(deal_id: str):
    from weasyprint import HTML
    import html as html_mod
    deal = await _find_deal(deal_id)
    if not deal:
        raise HTTPException(status_code=404, detail="Deal não encontrado")

    def e(v) -> str:
        return html_mod.escape(str(v))

    def brl(n: int) -> str:
        return f"R$ {n:,.0f}".replace(",", "X").replace(".", ",").replace("X", ".")

    # Faixas + cotações salvas enriquecidas + agregados por opção
    def brl_i(n) -> str:
        try:
            return brl(int(n))
        except Exception:
            return "—"

    import base64
    saved_quotes = deal.get("saved_quotes", []) or []
    saved_quotes = sorted(
        saved_quotes,
        key=lambda q: (q.get("option_label", ""), q.get("track_id", "")),
    )

    # Opções não somam — são propostas alternativas para o cliente escolher.
    # Monta uma grade comparativa listando cada cotação salva individualmente.
    def _thumb_inline(track_id: str) -> str:
        t = get_track(track_id) or {}
        aurl = t.get("artwork_url", "") or ""
        name = aurl.rstrip("/").split("/")[-1].split("?")[0]
        if not re.fullmatch(r"(cover_[a-f0-9]+|official_trk_[0-9]+)\.(jpg|jpeg|png|webp)", name):
            return "<div class='opt-thumb-fb'></div>"
        p = Path(__file__).parent / "static" / "covers" / name
        if not p.exists():
            return "<div class='opt-thumb-fb'></div>"
        ext = name.rsplit(".", 1)[-1].lower()
        mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
        b64 = base64.b64encode(p.read_bytes()).decode()
        return f"<img src='data:{mime};base64,{b64}' class='opt-thumb'/>"

    if saved_quotes:
        option_cards = "".join(
            f"""<div class="opt-card">
              <div class="opt-head">
                <div class="opt-label">{e(q.get('option_label','Opção'))}</div>
                <div class="opt-meta">{e(q.get('territory','—'))} · {e(q.get('media','—'))} · {e(q.get('duration_months','—'))}m · {e(q.get('exclusivity','—'))}</div>
              </div>
              <div class="opt-track">
                {_thumb_inline(q.get('track_id',''))}
                <div class="opt-track-meta">
                  <div class="opt-track-title">{e((get_track(q.get('track_id','')) or {}).get('title','—'))}</div>
                  <div class="opt-track-artist">{e((get_track(q.get('track_id','')) or {}).get('artist','—'))}</div>
                </div>
              </div>
              <div class="opt-total">{brl_i(q.get('mid_brl'))}</div>
              <div class="opt-range">Faixa: {brl_i(q.get('low_brl'))} — {brl_i(q.get('high_brl'))}</div>
            </div>"""
            for q in saved_quotes
        )
        options_block = f"""<div class="section-label">OPÇÕES COTADAS · {len(saved_quotes)} PROPOSTA(S)</div>
<div class="opt-sub">Cada card é uma proposta independente. O cliente escolhe uma — não somam.</div>
<div class="opts">{option_cards}</div>"""
    else:
        options_block = f"""<div class="section-label">OPÇÕES COTADAS</div>
<div class="empty">Ainda não há cotações salvas para este deal. Gere cotações no License Quote e salve como opções.</div>"""

    wordmark_path = Path(__file__).parent / "static" / "sony_music_wordmark.png"
    wordmark_b64 = base64.b64encode(wordmark_path.read_bytes()).decode() if wordmark_path.exists() else ""
    wordmark_img = (
        f"<img src='data:image/png;base64,{wordmark_b64}' alt='Sony Music' style='height:40px;'/>"
        if wordmark_b64 else "<div style='font:800 20px Georgia,serif;color:#fff;letter-spacing:4px;'>SONY MUSIC</div>"
    )

    def _track_thumb_html(track: dict) -> str:
        """Retorna <img> base64 da capa 40×40 da faixa, ou um placeholder."""
        aurl = track.get("artwork_url", "") or ""
        name = aurl.rstrip("/").split("/")[-1].split("?")[0]
        if not re.fullmatch(r"(cover_[a-f0-9]+|official_trk_[0-9]+)\.(jpg|jpeg|png|webp)", name):
            return "<div class='thumb thumb-fallback'></div>"
        p = Path(__file__).parent / "static" / "covers" / name
        if not p.exists():
            return "<div class='thumb thumb-fallback'></div>"
        ext = name.rsplit(".", 1)[-1].lower()
        mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
        b64 = base64.b64encode(p.read_bytes()).decode()
        return f"<img src='data:{mime};base64,{b64}' class='thumb' alt='capa'/>"

    # Linhas detalhadas por faixa (reconstrói depois do helper)
    track_rows = []
    for tid in deal.get("matched_tracks", []):
        t = get_track(tid)
        if not t:
            continue
        quotes = [q for q in saved_quotes if q.get("track_id") == tid]
        if quotes:
            quote_rows = "".join(
                f"""<tr>
                <td class="qlbl">{e(q.get('option_label','Opção'))}</td>
                <td>{e(q.get('territory','—'))}</td>
                <td>{e(q.get('media','—'))}</td>
                <td>{e(q.get('duration_months','—'))}m</td>
                <td>{e(q.get('exclusivity','—'))}</td>
                <td class="val">{brl_i(q.get('mid_brl'))}</td>
                <td class="range">{brl_i(q.get('low_brl'))} — {brl_i(q.get('high_brl'))}</td>
              </tr>"""
                for q in quotes
            )
            quotes_tbl = f"""<table class="qtbl">
              <thead><tr><th>OPÇÃO</th><th>TERRIT.</th><th>MÍDIA</th><th>PRAZO</th><th>EXCL.</th><th>FEE</th><th>FAIXA</th></tr></thead>
              <tbody>{quote_rows}</tbody>
            </table>"""
        else:
            quotes_tbl = "<div class='no-quotes'>Sem cotações salvas ainda para esta faixa.</div>"

        track_rows.append(f"""<div class="trk">
          <div class="trk-head">
            {_track_thumb_html(t)}
            <div class="trk-meta">
              <div class="trk-title">{e(t['title'])}</div>
              <div class="trk-artist">{e(t['artist'])} · {e(t.get('label','Sony Music'))} · {e(t['year'])}</div>
            </div>
            <div class="trk-tier">{e(t.get('tier','mid').upper())}</div>
          </div>
          {quotes_tbl}
        </div>""")
    tracks_html = "".join(track_rows) or "<div class='empty'>Nenhuma faixa anexada ao deal ainda.</div>"

    deadline_str = deal.get("deadline") or "—"
    html = f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>Resumo · {e(deal['project'])}</title>
<style>
  @page {{ size: A4; margin: 0; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; color: #111; background: #fff; font-size: 11pt; line-height: 1.5; }}

  .hdr {{ background: #0A0A0A; color: #fff; padding: 28px 40px 20px; display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 4px solid #D91627; }}
  .hdr .doc-kind {{ font-size: 10pt; letter-spacing: 3px; color: #D91627; font-weight: 800; }}

  .hero {{ padding: 40px 40px 28px; border-bottom: 1px solid #ececec; }}
  .hero .eyebrow {{ font-size: 9pt; letter-spacing: 3px; color: #D91627; font-weight: 800; }}
  .hero h1 {{ font-family: Georgia, 'Times New Roman', serif; font-size: 34pt; letter-spacing: -1.5px; line-height: 1.02; margin-top: 8px; color: #111; }}
  .hero .client {{ font-size: 13pt; color: #555; margin-top: 10px; }}

  .meta-grid {{ display: table; width: 100%; margin-top: 22px; border-spacing: 10px 0; }}
  .meta-cell {{ display: table-cell; width: 20%; padding: 12px 14px; background: #fafafa; border-radius: 6px; border-left: 3px solid #D91627; }}
  .meta-cell .k {{ font-size: 8pt; letter-spacing: 2px; color: #888; font-weight: 800; text-transform: uppercase; }}
  .meta-cell .v {{ font-size: 12.5pt; font-weight: 700; color: #111; margin-top: 4px; }}

  .content {{ padding: 24px 40px 0; }}
  .section-label {{ font-size: 9pt; letter-spacing: 2.5px; color: #D91627; font-weight: 800; margin: 24px 0 12px; }}

  .brief {{ font-size: 10.5pt; color: #333; background: #fafafa; padding: 14px 18px; border-radius: 6px; border-left: 3px solid #D91627; line-height: 1.6; }}

  /* Options grid */
  .opts {{ display: flex; flex-wrap: wrap; gap: 10px; }}
  .opt-sub {{ font-size: 9.5pt; color: #888; font-style: italic; margin-bottom: 10px; }}
  .opt-card {{ width: calc(33.33% - 10px); background: #0a0a0a; color: #fff; padding: 16px 16px; border-radius: 8px; vertical-align: top; box-sizing: border-box; }}
  .opt-card .opt-label {{ font-size: 10pt; font-weight: 800; letter-spacing: 2.5px; color: #D91627; }}
  .opt-card .opt-meta {{ font-size: 7.5pt; color: #888; margin-top: 4px; letter-spacing: 0.5px; line-height: 1.4; }}
  .opt-card .opt-track {{ display: flex; align-items: center; gap: 8px; margin-top: 10px; padding-top: 10px; border-top: 1px solid #222; }}
  .opt-thumb {{ width: 32px; height: 32px; border-radius: 4px; object-fit: cover; border: 1.5px solid #D91627; flex-shrink: 0; }}
  .opt-thumb-fb {{ width: 32px; height: 32px; border-radius: 4px; background: linear-gradient(135deg, #D91627 0%, #7a0d16 100%); border: 1.5px solid #D91627; flex-shrink: 0; }}
  .opt-track-meta {{ flex: 1; min-width: 0; }}
  .opt-track-title {{ font-size: 9pt; font-weight: 700; color: #fff; }}
  .opt-track-artist {{ font-size: 8pt; color: #888; margin-top: 1px; }}
  .opt-card .opt-total {{ font-family: Georgia, serif; font-size: 22pt; font-weight: 700; margin-top: 12px; letter-spacing: -1px; }}
  .opt-card .opt-range {{ font-size: 8.5pt; color: #aaa; margin-top: 2px; }}

  /* Track detail */
  .trk {{ margin-bottom: 16px; padding: 14px 16px; border: 1px solid #ececec; border-radius: 6px; page-break-inside: avoid; }}
  .trk-head {{ display: flex; align-items: center; gap: 12px; margin-bottom: 10px; }}
  .thumb {{ width: 40px; height: 40px; border-radius: 4px; object-fit: cover; border: 1.5px solid #D91627; flex-shrink: 0; }}
  .thumb-fallback {{ background: linear-gradient(135deg, #D91627 0%, #7a0d16 100%); }}
  .trk-meta {{ flex: 1; min-width: 0; }}
  .trk-title {{ font-family: Georgia, serif; font-size: 14pt; font-weight: 700; color: #111; }}
  .trk-artist {{ font-size: 10pt; color: #666; margin-top: 2px; }}
  .trk-tier {{ font-size: 8pt; letter-spacing: 2px; color: #D91627; font-weight: 800; padding: 3px 8px; border: 1px solid #D91627; border-radius: 10px; }}
  .qtbl {{ width: 100%; border-collapse: collapse; font-size: 9.5pt; }}
  .qtbl th {{ background: #fafafa; color: #888; font-size: 7.5pt; letter-spacing: 1.5px; text-transform: uppercase; font-weight: 800; padding: 7px 8px; text-align: left; border-bottom: 1px solid #eee; }}
  .qtbl td {{ padding: 8px 8px; border-bottom: 1px solid #f3f3f3; }}
  .qtbl tr:last-child td {{ border-bottom: none; }}
  .qtbl td.qlbl {{ font-weight: 800; color: #D91627; }}
  .qtbl td.val {{ font-weight: 700; color: #111; text-align: right; }}
  .qtbl td.range {{ color: #777; font-size: 9pt; }}
  .no-quotes {{ font-size: 10pt; color: #999; font-style: italic; padding: 6px 2px; }}

  .empty {{ font-size: 10.5pt; color: #999; padding: 16px; background: #fafafa; border-radius: 6px; font-style: italic; }}

  .ftr {{ margin-top: 28px; padding: 16px 40px; border-top: 1px solid #ececec; display: flex; justify-content: space-between; font-size: 8.5pt; color: #888; }}
  .ftr b {{ color: #D91627; letter-spacing: 1.5px; }}
</style></head><body>

  <div class="hdr">
    {wordmark_img}
    <div style="text-align: right;">
      <div class="doc-kind">RESUMO DO DEAL</div>
      <div style="font-size:9pt;color:#aaa;margin-top:2px;">Confidencial · {datetime.now().strftime('%d/%m/%Y')}</div>
    </div>
  </div>

  <div class="hero">
    <div class="eyebrow">DEAL · {e(deal.get('status','em-negociação').upper())}</div>
    <h1>{e(deal['project'])}</h1>
    <div class="client">{e(deal['client'])}</div>

    <div class="meta-grid">
      <div class="meta-cell"><div class="k">MÍDIA</div><div class="v">{e(deal['media'])}</div></div>
      <div class="meta-cell"><div class="k">TERRITÓRIO</div><div class="v">{e(deal['territory'])}</div></div>
      <div class="meta-cell"><div class="k">PRAZO</div><div class="v">{e(deal['duration_months'])} meses</div></div>
      <div class="meta-cell"><div class="k">EXCL.</div><div class="v">{e(deal['exclusivity'])}</div></div>
      <div class="meta-cell"><div class="k">BUDGET</div><div class="v">{brl(int(deal.get('budget_brl',0) or 0))}</div></div>
    </div>
  </div>

  <div class="content">
    <div class="section-label">BRIEFING DO CLIENTE</div>
    <div class="brief">{e(deal.get('brief','—') or '—')}</div>

    <div class="section-label">DEADLINE</div>
    <div class="brief"><b>{e(deadline_str)}</b> · {len(deal.get('matched_tracks',[]))} faixa(s) na shortlist</div>

    {options_block}

    <div class="section-label">DETALHE POR FAIXA · {len(deal.get('matched_tracks',[]))} FAIXA(S)</div>
    {tracks_html}
  </div>

  <div class="ftr">
    <span><b>SONY MUSIC BRASIL</b> · Sync Licensing</span>
    <span>Gerado em {datetime.now().strftime('%d/%m/%Y %H:%M')}</span>
  </div>

</body></html>"""
    pdf_bytes = HTML(string=html).write_pdf()
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="deal-{deal_id}.pdf"'},
    )


@api_router.get("/pitch-package/deal/{deal_id}.pptx")
async def pitch_deal_pptx(deal_id: str):
    """Deck de apresentação do Pitch — PPTX bem acabado, marca Sony Music.

    Contém: Capa / Resumo do briefing / Uma faixa por slide (ficha + fee calculado)
    / Fechamento com próximos passos.
    """
    from io import BytesIO
    from pptx import Presentation
    from pptx.util import Inches, Pt, Emu
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import PP_ALIGN

    deal = await _find_deal(deal_id)
    if not deal:
        raise HTTPException(status_code=404, detail="Deal não encontrado")

    def brl(n: int) -> str:
        return f"R$ {n:,.0f}".replace(",", "X").replace(".", ",").replace("X", ".")

    SONY_RED = RGBColor(0xD9, 0x16, 0x27)
    DARK = RGBColor(0x08, 0x08, 0x08)
    OFF = RGBColor(0xE8, 0xE8, 0xE8)
    GREY = RGBColor(0x8C, 0x8C, 0x8C)
    WHITE = RGBColor(0xFF, 0xFF, 0xFF)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    WORDMARK_PATH = Path(__file__).parent / "static" / "sony_music_wordmark.png"
    HAS_WORDMARK = WORDMARK_PATH.exists()

    def set_bg(slide, color):
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
        bg.fill.solid()
        bg.fill.fore_color.rgb = color
        bg.line.fill.background()
        bg.shadow.inherit = False
        return bg

    def add_text(slide, text, x, y, w, h, size=18, bold=False, color=WHITE, align=PP_ALIGN.LEFT, letter_spacing=None):
        tb = slide.shapes.add_textbox(x, y, w, h)
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.alignment = align
        r = p.add_run()
        r.text = text
        r.font.name = "Helvetica Neue"
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
        return tb

    def red_accent(slide, x=Inches(0.65), y=Inches(0.65), w=Inches(0.3), h=Inches(0.08)):
        s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
        s.fill.solid(); s.fill.fore_color.rgb = SONY_RED
        s.line.fill.background()

    def add_sony_header(slide, small=False):
        """Adiciona o wordmark Sony Music no canto superior esquerdo."""
        if HAS_WORDMARK:
            h = Inches(0.42) if small else Inches(0.55)
            slide.shapes.add_picture(
                str(WORDMARK_PATH),
                Inches(0.5),
                Inches(0.35),
                height=h,
            )
        else:
            add_text(slide, "SONY MUSIC · SYNC RADAR",
                     Inches(0.65), Inches(0.5), Inches(8), Inches(0.35),
                     size=12, bold=True, color=SONY_RED)

    # ============ SLIDE 1 — Capa ============
    s = prs.slides.add_slide(blank)
    set_bg(s, DARK)
    # Red bar completa à esquerda na capa
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.25), prs.slide_height)
    bar.fill.solid(); bar.fill.fore_color.rgb = SONY_RED
    bar.line.fill.background()
    add_sony_header(s)
    add_text(s, deal["project"], Inches(0.65), Inches(1.6), Inches(12), Inches(2.5), size=60, bold=True, color=WHITE)
    add_text(s, f"Proposta de Sync Licensing para {deal['client']}", Inches(0.65), Inches(4.5), Inches(12), Inches(0.6), size=20, color=OFF)
    add_text(s, datetime.now().strftime("%d · %m · %Y"), Inches(0.65), Inches(6.7), Inches(6), Inches(0.4), size=12, color=GREY)
    add_text(s, "CONFIDENCIAL", Inches(10.5), Inches(6.7), Inches(2.5), Inches(0.4), size=12, bold=True, color=SONY_RED, align=PP_ALIGN.RIGHT)

    # ============ SLIDE 2 — Briefing ============
    s = prs.slides.add_slide(blank)
    set_bg(s, DARK)
    red_accent(s, x=Inches(0.65), y=Inches(1.05))
    add_sony_header(s, small=True)
    add_text(s, "BRIEFING DO CLIENTE", Inches(0.65), Inches(1.2), Inches(12), Inches(0.35), size=11, bold=True, color=SONY_RED)
    add_text(s, deal["project"], Inches(0.65), Inches(1.65), Inches(12), Inches(1.2), size=38, bold=True, color=WHITE)
    add_text(s, deal["client"], Inches(0.65), Inches(2.7), Inches(12), Inches(0.5), size=18, color=OFF)
    add_text(s, deal.get("brief", "—") or "—", Inches(0.65), Inches(3.6), Inches(12), Inches(2.0), size=18, color=OFF)
    # Grid de metas
    y = Inches(5.9)
    cols = [
        ("MÍDIA", deal["media"]),
        ("TERRITÓRIO", deal["territory"]),
        ("PRAZO", f"{deal['duration_months']} meses"),
        ("EXCLUSIVIDADE", deal["exclusivity"]),
        ("BUDGET", brl(int(deal.get("budget_brl", 0) or 0))),
    ]
    col_w = Inches(2.4)
    for i, (lbl, val) in enumerate(cols):
        x = Inches(0.65 + i * 2.5)
        add_text(s, lbl, x, y, col_w, Inches(0.3), size=9, bold=True, color=GREY)
        add_text(s, val, x, Inches(6.25), col_w, Inches(0.8), size=15, bold=True, color=WHITE)

    # ============ SLIDES POR FAIXA ============
    tracks = []
    for tid in deal.get("matched_tracks", []):
        t = get_track(tid)
        if t:
            tracks.append(t)
    mults_cached = _derive_multipliers(deal)

    COVERS_BASE = Path(__file__).parent / "static" / "covers"

    def _local_cover_path(artwork_url: str) -> Optional[Path]:
        """Converte artwork_url (absoluta ou relativa) em path local, se o arquivo existir."""
        if not artwork_url:
            return None
        # Pega o último segmento do path
        name = artwork_url.rstrip("/").split("/")[-1]
        name = name.split("?")[0]
        if not re.fullmatch(r"(cover_[a-f0-9]+|official_trk_[0-9]+)\.(jpg|jpeg|png|webp)", name):
            return None
        p = COVERS_BASE / name
        return p if p.exists() else None

    for idx, t in enumerate(tracks, start=1):
        base = int(t["base_price_brl"])
        multiplier = mults_cached["terr_mult"] * mults_cached["med_mult"] * mults_cached["dur_mult"] * mults_cached["excl_mult"]
        mid = int(base * multiplier)
        low = int(mid * 0.85)
        high = int(mid * 1.20)

        s = prs.slides.add_slide(blank)
        set_bg(s, DARK)
        red_accent(s, x=Inches(0.65), y=Inches(1.05))
        add_sony_header(s, small=True)
        add_text(s, f"FAIXA {idx:02d} / {len(tracks):02d}", Inches(0.65), Inches(1.2), Inches(8), Inches(0.35), size=11, bold=True, color=SONY_RED)
        add_text(s, t["title"], Inches(0.65), Inches(1.65), Inches(8), Inches(1.1), size=42, bold=True, color=WHITE)
        add_text(s, f"{t['artist']}  ·  {t.get('label','Sony Music')}  ·  {t['year']}", Inches(0.65), Inches(2.65), Inches(8), Inches(0.5), size=16, color=OFF)

        # Cover art no topo direito (capa oficial do álbum)
        cover_path = _local_cover_path(t.get("artwork_url", ""))
        if cover_path:
            # Caixa "moldura" vermelha atrás da capa
            frame = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(8.65), Inches(0.95), Inches(2.1), Inches(2.1))
            frame.fill.solid(); frame.fill.fore_color.rgb = SONY_RED
            frame.line.fill.background()
            try:
                s.shapes.add_picture(str(cover_path), Inches(8.75), Inches(1.05), width=Inches(1.9), height=Inches(1.9))
            except Exception as ex:
                print(f"[deck] cover insert failed for {t['id']}: {ex}")

        # Ficha técnica em duas colunas
        ficha_left = [
            ("GÊNERO", t["genre"]),
            ("BPM / TOM", f"{t['bpm']} · {t['key']}"),
            ("DURAÇÃO", f"{t['duration_sec']}s"),
            ("PICO (HOOK)", f"@ {t['peak_moment_sec']}s"),
        ]
        ficha_right = [
            ("TIKTOK", f"{t['tiktok_score']}%"),
            ("REELS", f"{t['reels_score']}%"),
            ("SHORTS", f"{t['youtube_score']}%"),
            ("TENDÊNCIA", t["trending_delta"]),
        ]
        yy = Inches(3.1)
        for i, (lbl, val) in enumerate(ficha_left):
            add_text(s, lbl, Inches(0.65), yy + Inches(i*0.6), Inches(2), Inches(0.25), size=9, bold=True, color=GREY)
            add_text(s, val, Inches(0.65), yy + Inches(i*0.6) + Inches(0.25), Inches(4), Inches(0.35), size=15, bold=True, color=WHITE)
        for i, (lbl, val) in enumerate(ficha_right):
            add_text(s, lbl, Inches(4.5), yy + Inches(i*0.6), Inches(2), Inches(0.25), size=9, bold=True, color=GREY)
            add_text(s, val, Inches(4.5), yy + Inches(i*0.6) + Inches(0.25), Inches(4), Inches(0.35), size=15, bold=True, color=WHITE)

        # Mood pills
        mood_txt = "  ·  ".join(t["mood"][:6])
        add_text(s, "MOOD", Inches(0.65), Inches(5.55), Inches(2), Inches(0.25), size=9, bold=True, color=GREY)
        add_text(s, mood_txt, Inches(0.65), Inches(5.8), Inches(8), Inches(0.5), size=13, color=OFF)

        # Fee card à direita
        fee_box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(8.8), Inches(3.25), Inches(4.0), Inches(3.3))
        fee_box.fill.solid(); fee_box.fill.fore_color.rgb = RGBColor(0x18, 0x18, 0x18)
        fee_box.line.color.rgb = RGBColor(0x2c, 0x2c, 0x2c)
        add_text(s, "FEE ESTIMADO", Inches(9.0), Inches(3.45), Inches(3.5), Inches(0.3), size=10, bold=True, color=SONY_RED)
        add_text(s, brl(mid), Inches(9.0), Inches(3.75), Inches(3.7), Inches(0.9), size=32, bold=True, color=WHITE)
        add_text(s, f"Faixa {brl(low)} – {brl(high)}", Inches(9.0), Inches(4.75), Inches(3.7), Inches(0.35), size=11, color=OFF)
        add_text(s, "CÁLCULO", Inches(9.0), Inches(5.2), Inches(3.5), Inches(0.25), size=9, bold=True, color=GREY)
        calc_line = (
            f"Base {brl(base)}\n"
            f"× território {mults_cached['terr_mult']:.2f}\n"
            f"× mídia {mults_cached['med_mult']:.2f}\n"
            f"× prazo {mults_cached['dur_mult']:.2f}\n"
            f"× exclusividade {mults_cached['excl_mult']:.2f}"
        )
        tb = s.shapes.add_textbox(Inches(9.0), Inches(5.45), Inches(3.7), Inches(1.1))
        tf = tb.text_frame; tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        for i, line in enumerate(calc_line.split("\n")):
            if i == 0:
                p = tf.paragraphs[0]
            else:
                p = tf.add_paragraph()
            r = p.add_run()
            r.text = line
            r.font.name = "Helvetica Neue"
            r.font.size = Pt(10.5)
            r.font.color.rgb = OFF

    # ============ Fechamento ============
    s = prs.slides.add_slide(blank)
    set_bg(s, DARK)
    red_accent(s, x=Inches(0.65), y=Inches(1.05))
    add_sony_header(s, small=True)
    add_text(s, "PRÓXIMOS PASSOS", Inches(0.65), Inches(1.2), Inches(12), Inches(0.35), size=11, bold=True, color=SONY_RED)
    add_text(s, "Como seguir deste ponto.", Inches(0.65), Inches(1.65), Inches(12), Inches(1.1), size=44, bold=True, color=WHITE)
    steps = [
        ("01", "Cliente confirma a faixa (ou shortlist)."),
        ("02", "Sony Music emite o contrato de sync licensing com os parâmetros deste deck."),
        ("03", "Entrega dos stems/master para pós-produção."),
        ("04", "Pagamento upfront 50% · 50% na entrega."),
    ]
    for i, (num, txt) in enumerate(steps):
        yy = Inches(3.1 + i*0.9)
        add_text(s, num, Inches(0.65), yy, Inches(1.0), Inches(0.6), size=36, bold=True, color=SONY_RED)
        add_text(s, txt, Inches(1.8), yy + Inches(0.15), Inches(10), Inches(0.5), size=18, color=OFF)
    add_text(s, "sync@sonymusic.com.br", Inches(0.65), Inches(6.9), Inches(10), Inches(0.4), size=12, color=GREY)

    buf = BytesIO()
    prs.save(buf)
    buf.seek(0)
    return Response(
        content=buf.read(),
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        headers={"Content-Disposition": f'inline; filename="pitch-{deal_id}.pptx"'},
    )


# ---------------------------------------------------------------------------
# Legal clearance portal
# ---------------------------------------------------------------------------
@api_router.get("/clearance")
async def list_clearance():
    return {
        "flagged": all_flagged_tracks(CATALOG),
        "counts": {
            "blocked": sum(
                1 for t in CATALOG
                if enriched_status(t) == "blocked"
            ),
            "pending": sum(
                1 for t in CATALOG
                if enriched_status(t) == "pending"
            ),
            "warning": sum(
                1 for tid, conflicts in CLEARANCE_CONFLICTS.items()
                if any(c["severity"] == "warning" for c in conflicts)
            ),
            "total_flagged": len(all_flagged_tracks(CATALOG)),
        },
    }


@api_router.get("/clearance/{track_id}")
async def clearance_for_track(track_id: str):
    t = get_track(track_id)
    if not t:
        raise HTTPException(status_code=404, detail="Track not found")
    return {
        "track": t,
        "enriched_status": enriched_status(t),
        "conflicts": get_conflicts(track_id),
    }


# ---------------------------------------------------------------------------
# Docs — spec técnica + spec comercial em HTML, PDF, PPTX
# ---------------------------------------------------------------------------
@api_router.get("/docs")
async def api_docs():
    return list_docs()


# ---------------------------------------------------------------------------
# Brand Studio — custom brand skins persisted in Mongo
# ---------------------------------------------------------------------------
BRAND_COVER_LIBRARY = [
    {"id": "midnight-city", "label": "Midnight City",
     "url": "https://images.pexels.com/photos/378570/pexels-photo-378570.jpeg"},
    {"id": "neon-studio", "label": "Neon Studio",
     "url": "https://images.pexels.com/photos/1105666/pexels-photo-1105666.jpeg"},
    {"id": "gold-hour", "label": "Gold Hour",
     "url": "https://images.pexels.com/photos/1763067/pexels-photo-1763067.jpeg"},
    {"id": "abstract-red", "label": "Abstract Red",
     "url": "https://images.pexels.com/photos/14212135/pexels-photo-14212135.jpeg"},
    {"id": "deep-space", "label": "Deep Space",
     "url": "https://images.pexels.com/photos/1032658/pexels-photo-1032658.jpeg"},
    {"id": "sunset-desert", "label": "Sunset Desert",
     "url": "https://images.pexels.com/photos/1287145/pexels-photo-1287145.jpeg"},
    {"id": "moody-forest", "label": "Moody Forest",
     "url": "https://images.pexels.com/photos/1671324/pexels-photo-1671324.jpeg"},
    {"id": "chrome-wave", "label": "Chrome Wave",
     "url": "https://images.pexels.com/photos/3721941/pexels-photo-3721941.jpeg"},
]


def _hex_to_rgba(hex_color: str, alpha: float = 0.18) -> str:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r}, {g}, {b}, {alpha})"


def _slugify(name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", name.strip().lower()).strip("-")
    return s[:24] or "custom"


class CustomBrandRequest(BaseModel):
    label: str = Field(..., min_length=1, max_length=40)
    accent: str = Field(..., pattern=r"^#[0-9A-Fa-f]{6}$")
    tagline: str = Field("sync licensing intelligence", max_length=80)
    hero_image: Optional[str] = None
    surface: str = "#050505"


def _brand_doc_to_dict(doc: dict) -> dict:
    return {
        "id": doc["id"],
        "label": doc["label"],
        "tagline": doc.get("tagline") or "sync licensing intelligence",
        "accent": doc["accent"],
        "accent_soft": doc.get("accent_soft") or _hex_to_rgba(doc["accent"]),
        "surface": doc.get("surface") or "#050505",
        "hero_image": doc.get("hero_image") or BRAND_COVER_LIBRARY[0]["url"],
        "custom": True,
    }


async def _custom_brands() -> List[dict]:
    docs = await db.custom_brands.find({}, {"_id": 0}).sort("created_at", -1).to_list(50)
    return [_brand_doc_to_dict(d) for d in docs]


async def _resolve_brand(brand_id: Optional[str]) -> dict:
    if not brand_id:
        return _get_builtin_brand(None)
    bid = brand_id.lower()
    if bid in BRANDS:
        return _get_builtin_brand(bid)
    doc = await db.custom_brands.find_one({"id": bid}, {"_id": 0})
    if doc:
        return _brand_doc_to_dict(doc)
    return _get_builtin_brand(None)


@api_router.get("/branding")
async def api_branding():
    builtin = _list_builtin_brands()
    custom = await _custom_brands()
    return builtin + custom


@api_router.get("/branding/covers")
async def api_covers():
    return BRAND_COVER_LIBRARY


@api_router.post("/branding/custom")
async def api_create_custom_brand(req: CustomBrandRequest):
    base_slug = _slugify(req.label)
    slug = base_slug
    n = 2
    while (
        slug in BRANDS
        or await db.custom_brands.find_one({"id": slug}, {"_id": 1})
    ):
        slug = f"{base_slug}-{n}"
        n += 1
    doc = {
        "id": slug,
        "label": req.label.strip(),
        "tagline": req.tagline.strip() or "sync licensing intelligence",
        "accent": req.accent.upper(),
        "accent_soft": _hex_to_rgba(req.accent, 0.18),
        "surface": req.surface,
        "hero_image": req.hero_image or BRAND_COVER_LIBRARY[0]["url"],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.custom_brands.insert_one(doc)
    return _brand_doc_to_dict(doc)


@api_router.delete("/branding/custom/{brand_id}")
async def api_delete_custom_brand(brand_id: str):
    result = await db.custom_brands.delete_one({"id": brand_id.lower()})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Custom brand not found")
    return {"ok": True, "id": brand_id.lower()}


async def _live_ctx(slug: str):
    if slug != "comercial":
        return None
    return build_live_ctx(_dashboard_data())


@api_router.get("/docs/{slug}.pdf")
async def doc_pdf(slug: str, brand: str = "sony"):
    if slug not in DOC_SLUGS:
        raise HTTPException(status_code=404, detail="Doc not found")
    ctx = await _live_ctx(slug)
    brand_dict = await _resolve_brand(brand)
    pdf = render_doc_pdf(slug, brand=brand_dict, live_ctx=ctx)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="sync-radar-{slug}-{brand}.pdf"'},
    )


@api_router.get("/docs/{slug}.pptx")
async def doc_pptx(slug: str, brand: str = "sony"):
    if slug not in DOC_SLUGS:
        raise HTTPException(status_code=404, detail="Doc not found")
    ctx = await _live_ctx(slug)
    brand_dict = await _resolve_brand(brand)
    pptx = render_doc_pptx(slug, brand=brand_dict, live_ctx=ctx)
    return Response(
        content=pptx,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        headers={
            "Content-Disposition": f'attachment; filename="sync-radar-{slug}-{brand}.pptx"'
        },
    )


@api_router.get("/docs/{slug}", response_class=HTMLResponse)
async def doc_html(slug: str, brand: str = "sony"):
    if slug not in DOC_SLUGS:
        raise HTTPException(status_code=404, detail="Doc not found")
    ctx = await _live_ctx(slug)
    brand_dict = await _resolve_brand(brand)
    return HTMLResponse(render_doc_html(slug, brand=brand_dict, live_ctx=ctx))


@api_router.api_route("/covers/{filename}", methods=["GET", "HEAD"])
async def api_cover(filename: str, request: Request):
    """Serve cover art persistida localmente — garante que o mobile sempre renderize
    mesmo quando o CDN externo bloqueia a rede do celular.

    Aceita GET e HEAD (o loader de imagens do React Native/Expo faz HEAD antes
    do GET para checar Content-Length). Usa FileResponse para streaming + headers
    corretos (Accept-Ranges, Content-Length, Cache-Control)."""
    from fastapi.responses import FileResponse
    # Sanitize: aceita cover_<hex>.ext ou official_trk_<n>.ext
    if not re.fullmatch(r"(cover_[a-f0-9]+|official_trk_[0-9]+)\.(jpg|jpeg|png|webp)", filename):
        raise HTTPException(status_code=404, detail="Not found")
    path = Path(__file__).parent / "static" / "covers" / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Not found")
    ext = filename.rsplit(".", 1)[-1].lower()
    mt = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
    return FileResponse(
        path=str(path),
        media_type=mt,
        headers={
            "Cache-Control": "public, max-age=604800, immutable",
            "Accept-Ranges": "bytes",
            "Access-Control-Allow-Origin": "*",
        },
    )


@api_router.get("/showcase.mp4")
async def api_showcase_video():
    from fastapi.responses import FileResponse
    path = Path(__file__).parent / "static" / "sync_radar_showcase.mp4"
    return FileResponse(
        path,
        media_type="video/mp4",
        headers={"Content-Disposition": 'inline; filename="sync_radar_showcase.mp4"'},
    )


@api_router.get("/showcase.pptx")
async def api_showcase_pptx():
    from fastapi.responses import FileResponse
    path = Path(__file__).parent / "static" / "sync_radar_showcase.pptx"
    return FileResponse(
        path,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        headers={
            "Content-Disposition": 'attachment; filename="sync-radar-showcase.pptx"',
            "Cache-Control": "no-cache",
        },
    )


# ---------------------------------------------------------------------------
# App wiring
# ---------------------------------------------------------------------------
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
