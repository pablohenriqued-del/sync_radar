"""Sync Radar backend — AI-powered sync licensing marketplace for Sony catalog."""
from fastapi import FastAPI, APIRouter, HTTPException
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
from typing import List, Optional, Literal
from datetime import datetime, timezone

from catalog import (
    CATALOG as _BASE_CATALOG,
    BRIEFINGS,
    TERRITORY_MULT,
    MEDIA_MULT,
    DURATION_MULT,
    EXCLUSIVITY_MULT,
)
from catalog_extra import BRAND_CATEGORIES, BRAND_MAP_EXISTING, NEW_TRACKS

# Merge: backfill brand_categories on the first 30 tracks and append 70 new ones.
CATALOG = []
for t in _BASE_CATALOG:
    t2 = dict(t)
    t2["brand_categories"] = BRAND_MAP_EXISTING.get(t["id"], [])
    CATALOG.append(t2)
CATALOG.extend(NEW_TRACKS)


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
    track_id: str
    territory: Literal[
        "worldwide", "north-america", "europe", "latin-america", "asia-pacific", "single-country"
    ]
    media: Literal["tv", "digital", "social", "cinema", "in-store", "streaming", "game"]
    duration_months: int  # 3, 6, 12, 24, 60
    exclusivity: Literal["non-exclusive", "category-exclusive", "fully-exclusive"]


class LicenseQuoteResponse(BaseModel):
    track_id: str
    base_price_usd: int
    low_usd: int
    mid_usd: int
    high_usd: int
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
    genre: Optional[str] = None, mood: Optional[str] = None, brand: Optional[str] = None
):
    """List all tracks in the Sony catalog, optionally filtered."""
    tracks = CATALOG
    if genre:
        tracks = [t for t in tracks if genre.lower() in t["genre"].lower()]
    if mood:
        tracks = [t for t in tracks if mood.lower() in [m.lower() for m in t["mood"]]]
    if brand:
        tracks = [t for t in tracks if brand.lower() in t.get("brand_categories", [])]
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


@api_router.get("/dashboard")
async def dashboard():
    """KPIs for the home / radar screen."""
    total_briefings = len(BRIEFINGS)
    urgent = sum(1 for b in BRIEFINGS if b["status"] == "urgent")
    in_neg = sum(1 for b in BRIEFINGS if b["status"] == "in-negotiation")
    won = sum(1 for b in BRIEFINGS if b["status"] == "closed-won")
    pipeline_value = sum(b["budget_usd"] for b in BRIEFINGS if b["status"] != "closed-won")
    return {
        "total_briefings": total_briefings,
        "urgent": urgent,
        "in_negotiation": in_neg,
        "won_this_week": won,
        "pipeline_value_usd": pipeline_value,
        "catalog_size": len(CATALOG),
    }


# ---------------------------------------------------------------------------
# License Calculator
# ---------------------------------------------------------------------------
@api_router.post("/license/quote", response_model=LicenseQuoteResponse)
async def calculate_license(req: LicenseQuoteRequest):
    track = get_track(req.track_id)
    if not track:
        raise HTTPException(status_code=404, detail="Track not found")

    base = track["base_price_usd"]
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
        base_price_usd=base,
        low_usd=low,
        mid_usd=mid,
        high_usd=high,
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
    """Deterministic keyword scoring if LLM is unavailable."""
    brief_lower = brief.lower()
    scored = []
    for t in CATALOG:
        score = 0
        for m in t["mood"]:
            if m.lower() in brief_lower:
                score += 3
        if t["genre"].lower() in brief_lower:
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
    matches = [
        VibeMatch(
            track_id=t["id"],
            confidence=min(95, 55 + s * 5),
            reasons=[f"Matches mood: {', '.join(t['mood'][:2])}", f"{t['genre']}"],
            hook_moment_sec=t["peak_moment_sec"],
        )
        for s, t in top
    ]
    return VibeSearchResponse(
        brief=brief,
        summary="Curated from Sony catalog using keyword + brand resonance.",
        matches=matches,
    )


@api_router.post("/vibe-search", response_model=VibeSearchResponse)
async def vibe_search(req: VibeSearchRequest):
    """Use Claude Sonnet to interpret a creative brief and rank tracks."""
    if not EMERGENT_LLM_KEY:
        return _fallback_match(req.brief, req.max_results)

    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage

        system_msg = (
            "You are Sync Radar's AI curator for Sony Music's sync licensing team. "
            "Given a creative brief from an ad agency / film / brand, you rank tracks "
            "from Sony's catalog by fit and explain WHY in 2-3 short chip-style reasons.\n\n"
            "IMPORTANT: match not just mood but also BRAND CATEGORY (the `brands:` field). "
            "If the brief mentions a category (automotive, tech, luxury, fashion, beauty, sports, "
            "food-beverage, travel, banking, telecom-streaming, gaming, film-trailer, family-kids, "
            "sustainability, retail, pharma-health), heavily weight tracks whose brands include it.\n\n"
            "You MUST respond with ONLY a valid JSON object matching this schema:\n"
            "{\n"
            '  "summary": "<one line curator note>",\n'
            '  "matches": [\n'
            '    {\n'
            '      "track_id": "trk_xxx",\n'
            '      "confidence": 0-100,\n'
            '      "reasons": ["short reason 1", "short reason 2"],\n'
            '      "hook_moment_sec": <int>\n'
            "    }\n"
            "  ]\n"
            "}\n"
            f"Return exactly {req.max_results} matches, sorted by confidence descending. "
            "Only use track_ids from the catalog below.\n\n"
            f"CATALOG:\n{_catalog_snapshot()}"
        )

        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=str(uuid.uuid4()),
            system_message=system_msg,
        ).with_model("anthropic", "claude-sonnet-4-6")

        user_msg = UserMessage(text=f"BRIEF:\n{req.brief}")
        response_text = await chat.send_message(user_msg)

        # Strip code fences
        cleaned = response_text.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?", "", cleaned).strip()
            cleaned = re.sub(r"```$", "", cleaned).strip()

        data = json.loads(cleaned)
        matches = []
        for m in data.get("matches", [])[: req.max_results]:
            tid = m.get("track_id")
            if not get_track(tid):
                continue
            matches.append(
                VibeMatch(
                    track_id=tid,
                    confidence=int(m.get("confidence", 70)),
                    reasons=list(m.get("reasons", []))[:3],
                    hook_moment_sec=int(
                        m.get("hook_moment_sec", get_track(tid)["peak_moment_sec"])
                    ),
                )
            )
        if not matches:
            return _fallback_match(req.brief, req.max_results)

        return VibeSearchResponse(
            brief=req.brief,
            summary=data.get("summary", "AI-curated matches from Sony catalog."),
            matches=matches,
        )
    except Exception as e:
        logging.exception("Vibe search LLM failed, falling back: %s", e)
        return _fallback_match(req.brief, req.max_results)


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
