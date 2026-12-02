"""Sync Radar backend — AI-powered sync licensing marketplace for Sony catalog."""
from fastapi import FastAPI, APIRouter, HTTPException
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
from typing import List, Optional, Literal, Dict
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
CATALOG = []
for t in _BASE_CATALOG:
    t2 = dict(t)
    t2.setdefault("brand_categories", [])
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
        "matched_tracks": doc.get("matched_tracks", []),
        "saved_quotes": doc.get("saved_quotes", []),
        "created_at": doc.get("created_at", ""),
        "custom": True,
    }


async def _all_deals() -> List[dict]:
    """Deals = briefings estáticos + custom criados pelo usuário (Mongo)."""
    custom_docs = await db.deals.find({}, {"_id": 0}).sort("created_at", -1).to_list(200)
    customs = [_deal_doc_to_dict(d) for d in custom_docs]
    # Briefings built-in não têm saved_quotes; retornamos no mesmo schema.
    out = []
    for b in BRIEFINGS:
        out.append({**b, "saved_quotes": [], "custom": False})
    return customs + out


async def _find_deal(deal_id: str) -> Optional[dict]:
    doc = await db.deals.find_one({"id": deal_id}, {"_id": 0})
    if doc:
        return _deal_doc_to_dict(doc)
    for b in BRIEFINGS:
        if b["id"] == deal_id:
            return {**b, "saved_quotes": [], "custom": False}
    return None


@api_router.get("/deals")
async def list_deals():
    """Pipeline unificado de deals (built-in + criados no app)."""
    deals = await _all_deals()
    # Enriquecer com tracks
    enriched = []
    for d in deals:
        tracks = [get_track(tid) for tid in d.get("matched_tracks", []) if get_track(tid)]
        enriched.append({**d, "tracks": tracks})
    # Ordem: mais novos primeiro
    enriched.sort(key=lambda x: x.get("created_at", ""), reverse=True)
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
    deal_id = f"deal_{uuid.uuid4().hex[:10]}"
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
        "matched_tracks": [],
        "saved_quotes": [],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.deals.insert_one(doc)
    return _deal_doc_to_dict(doc)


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

    # Preparar snapshot resumido (o frontend exibe esses blocos antes do e-mail)
    onepager = {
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
                "label": "Fee base de sync",
                "value": f"A partir de {_brl_ptbr(track['base_price_brl'])}",
            },
        ],
        "download_url": f"/api/pitch-package/{req.track_id}/onepager.pdf",
    }

    deal_doc = None
    if deal:
        deal_doc = {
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
            ],
            "download_url": f"/api/pitch-package/deal/{deal['id']}.pdf",
        }

    return {
        "track_id": track["id"],
        "deal_id": req.deal_id,
        "documents": [d for d in (onepager, deal_doc) if d],
    }


@api_router.get("/pitch-package/{track_id}/onepager.pdf")
async def pitch_onepager_pdf(track_id: str):
    """Renderiza o one-pager como PDF simples via WeasyPrint."""
    from weasyprint import HTML
    import html as html_mod
    track = get_track(track_id)
    if not track:
        raise HTTPException(status_code=404, detail="Faixa não encontrada")

    def e(v) -> str:
        return html_mod.escape(str(v))

    def brl(n: int) -> str:
        return f"R$ {n:,.0f}".replace(",", "X").replace(".", ",").replace("X", ".")

    samples_line = (
        "contém pré-liberados" if track["has_samples"]
        else "sem samples — 100% original"
    )
    html = (
        f"<html><head><meta charset=\"utf-8\"><title>One-pager {e(track['title'])}</title>"
        "<style>"
        "body { font-family: -apple-system, 'Helvetica Neue', sans-serif; padding: 40px; color: #111; }"
        "h1 { font-size: 28px; margin: 0 0 4px 0; letter-spacing: -1px; }"
        "h2 { font-size: 13px; letter-spacing: 2px; color: #d31027; text-transform: uppercase; margin-bottom: 4px; margin-top: 24px; }"
        ".artist { color: #666; font-size: 15px; margin-bottom: 20px; }"
        ".row { font-size: 13px; line-height: 1.6; margin-bottom: 4px; }"
        ".fee { font-size: 36px; font-weight: 700; margin-top: 10px; color: #111; }"
        ".footer { margin-top: 40px; font-size: 11px; color: #999; }"
        "</style></head><body>"
        "<h2>SONY MUSIC · SYNC RADAR ONE-PAGER</h2>"
        f"<h1>{e(track['title'])}</h1>"
        f"<div class=\"artist\">{e(track['artist'])} · {e(track['year'])}</div>"
        "<h2>Ficha técnica</h2>"
        f"<div class=\"row\">{e(track['genre'])} · {e(track['bpm'])} BPM · {e(track['key'])} · duração {e(track['duration_sec'])}s · pico @ {e(track['peak_moment_sec'])}s</div>"
        "<h2>Mood</h2>"
        f"<div class=\"row\">{e(', '.join(track['mood']))}</div>"
        "<h2>Direitos</h2>"
        f"<div class=\"row\">Compositores: {e(', '.join(track['composers']))}</div>"
        f"<div class=\"row\">Editora: {e(track.get('publisher','—'))}</div>"
        f"<div class=\"row\">Gravadora: {e(track.get('label','Sony Music'))}</div>"
        f"<div class=\"row\">Samples: {e(samples_line)}</div>"
        f"<div class=\"row\">Territórios: {e(', '.join(track['territories_available']))}</div>"
        "<h2>Sinal cultural</h2>"
        f"<div class=\"row\">TikTok {e(track['tiktok_score'])}% · Reels {e(track['reels_score'])}% · Shorts {e(track['youtube_score'])}% · tendência {e(track['trending_delta'])}</div>"
        "<h2>Fee base de sync</h2>"
        f"<div class=\"fee\">{brl(track['base_price_brl'])}</div>"
        "<div class=\"row\" style=\"color:#666\">O valor final se ajusta a território, mídia, janela e exclusividade.</div>"
        "<div class=\"footer\">Sync Radar · Sony Music Brasil — documento gerado automaticamente pelo app.</div>"
        "</body></html>"
    )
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

    # Faixas + cotações salvas enriquecidas
    track_rows = []
    for tid in deal.get("matched_tracks", []):
        t = get_track(tid)
        if not t:
            continue
        quotes = [q for q in deal.get("saved_quotes", []) if q.get("track_id") == tid]
        quote_lines = ""
        if quotes:
            items = "".join(
                f"<li>{e(q.get('option_label','Opção'))}: {brl(int(q['mid_brl']))} "
                f"({brl(int(q['low_brl']))}–{brl(int(q['high_brl']))}) · {e(q['territory'])} · {e(q['media'])} · {e(q['duration_months'])}m · {e(q['exclusivity'])}</li>"
                for q in quotes
            )
            quote_lines = f"<ul style='margin:4px 0 8px 18px; padding:0;'>{items}</ul>"
        track_rows.append(
            f"<div class=\"trk\"><div class=\"row\"><b>{e(t['title'])}</b> — {e(t['artist'])} · {e(t.get('label','Sony Music'))}</div>{quote_lines}</div>"
        )
    tracks_html = "".join(track_rows) or "<div class=\"row\">Nenhuma faixa na shortlist ainda.</div>"

    html = (
        f"<html><head><meta charset=\"utf-8\"><title>Resumo {e(deal['project'])}</title>"
        "<style>"
        "body { font-family: -apple-system, 'Helvetica Neue', sans-serif; padding: 40px; color: #111; }"
        "h1 { font-size: 26px; margin: 0 0 4px 0; letter-spacing: -0.8px; }"
        "h2 { font-size: 13px; letter-spacing: 2px; color: #d31027; text-transform: uppercase; margin-top: 24px; margin-bottom: 4px; }"
        ".client { color: #666; font-size: 14px; margin-bottom: 20px; }"
        ".row { font-size: 13px; line-height: 1.6; }"
        ".budget { font-size: 28px; font-weight: 700; margin-top: 8px; }"
        ".trk { padding: 8px 0; border-bottom: 1px solid #eee; }"
        "ul { font-size: 12px; color: #444; }"
        "</style></head><body>"
        "<h2>SONY MUSIC · SYNC RADAR</h2>"
        f"<h1>{e(deal['project'])}</h1>"
        f"<div class=\"client\">{e(deal['client'])}</div>"
        "<h2>Briefing</h2>"
        f"<div class=\"row\">{e(deal.get('brief','—') or '—')}</div>"
        "<h2>Mídia / Território / Prazo</h2>"
        f"<div class=\"row\">{e(deal['media'])} · {e(deal['territory'])} · {e(deal['duration_months'])} meses · {e(deal['exclusivity'])}</div>"
        "<h2>Budget indicado</h2>"
        f"<div class=\"budget\">{brl(int(deal.get('budget_brl',0)))}</div>"
        f"<h2>Faixas na shortlist · {len(deal.get('matched_tracks',[]))}</h2>"
        f"{tracks_html}"
        "</body></html>"
    )
    pdf_bytes = HTML(string=html).write_pdf()
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="deal-{deal_id}.pdf"'},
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
