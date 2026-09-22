"""Backend tests for Sync Radar API — expanded catalog (100 tracks / 16 brands)."""
import os
import pytest
import requests

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    from pathlib import Path
    env_path = Path("/app/frontend/.env")
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            if line.startswith("EXPO_PUBLIC_BACKEND_URL="):
                BASE_URL = line.split("=", 1)[1].strip().strip('"').rstrip("/")
                break

API = f"{BASE_URL}/api"


@pytest.fixture(scope="module")
def api_client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


# ---------- Root ----------
def test_root(api_client):
    r = api_client.get(f"{API}/", timeout=15)
    assert r.status_code == 200
    data = r.json()
    assert data["app"] == "Sync Radar"
    assert data["status"] == "online"
    assert data["catalog_size"] == 100


# ---------- Dashboard KPIs ----------
def test_dashboard(api_client):
    r = api_client.get(f"{API}/dashboard", timeout=15)
    assert r.status_code == 200
    d = r.json()
    for k in ["total_briefings", "urgent", "pipeline_value_usd", "catalog_size"]:
        assert k in d
    assert d["catalog_size"] == 100
    assert d["total_briefings"] == 6


# ---------- Tracks ----------
def test_list_tracks(api_client):
    r = api_client.get(f"{API}/tracks", timeout=15)
    assert r.status_code == 200
    tracks = r.json()
    assert isinstance(tracks, list)
    assert len(tracks) == 100
    t0 = tracks[0]
    for key in ["id", "title", "artist", "genre", "mood", "bpm", "energy",
                "base_price_usd", "tiktok_score", "peak_moment_sec", "brand_categories"]:
        assert key in t0, f"missing {key} in track"
    # Every track should have a brand_categories list
    for t in tracks:
        assert isinstance(t.get("brand_categories"), list), f"{t['id']} missing brand_categories"


def test_track_detail(api_client):
    r = api_client.get(f"{API}/tracks/trk_001", timeout=15)
    assert r.status_code == 200
    t = r.json()
    assert t["id"] == "trk_001"
    for key in ["composers", "clearance_status", "territories_available",
                "artwork_url", "mood", "publisher", "brand_categories"]:
        assert key in t


def test_track_detail_404(api_client):
    r = api_client.get(f"{API}/tracks/trk_999", timeout=15)
    assert r.status_code == 404


# ---------- Trends ----------
def test_trends(api_client):
    r = api_client.get(f"{API}/trends", timeout=15)
    assert r.status_code == 200
    tr = r.json()
    assert len(tr) == 12
    scores = [t["tiktok_score"] for t in tr]
    assert scores == sorted(scores, reverse=True)


# ---------- Brands ----------
EXPECTED_BRAND_IDS = {
    "automotive", "tech", "luxury", "fashion", "beauty", "sports",
    "food-beverage", "travel", "banking", "telecom-streaming", "gaming",
    "film-trailer", "family-kids", "sustainability", "retail", "pharma-health",
}


def test_brands_list(api_client):
    r = api_client.get(f"{API}/brands", timeout=15)
    assert r.status_code == 200
    brands = r.json()
    assert isinstance(brands, list)
    assert len(brands) == 16
    ids = {b["id"] for b in brands}
    assert ids == EXPECTED_BRAND_IDS
    for b in brands:
        for key in ["id", "label", "emoji", "hint", "track_count"]:
            assert key in b, f"brand {b.get('id')} missing {key}"
        assert isinstance(b["track_count"], int)
        assert b["track_count"] > 0, f"brand {b['id']} has 0 tracks"


def test_brand_detail_automotive(api_client):
    r = api_client.get(f"{API}/brands/automotive", timeout=15)
    assert r.status_code == 200
    b = r.json()
    assert b["id"] == "automotive"
    assert b["label"] == "Automotive"
    assert b["track_count"] >= 20, f"expected >=20, got {b['track_count']}"
    assert isinstance(b["tracks"], list)
    assert len(b["tracks"]) == b["track_count"]
    # every returned track must actually contain 'automotive' in its brand_categories
    for t in b["tracks"]:
        assert "automotive" in t["brand_categories"], f"{t['id']} lacks automotive tag"


def test_brand_detail_404(api_client):
    r = api_client.get(f"{API}/brands/nonexistent", timeout=15)
    assert r.status_code == 404


def test_tracks_filter_by_brand(api_client):
    r = api_client.get(f"{API}/tracks", params={"brand": "luxury"}, timeout=15)
    assert r.status_code == 200
    tracks = r.json()
    assert isinstance(tracks, list)
    assert len(tracks) > 0
    for t in tracks:
        assert "luxury" in t["brand_categories"], f"{t['id']} lacks luxury tag"


# ---------- Briefings ----------
def test_briefings_list(api_client):
    r = api_client.get(f"{API}/briefings", timeout=15)
    assert r.status_code == 200
    briefs = r.json()
    assert isinstance(briefs, list)
    assert len(briefs) == 6
    dates = [b["created_at"] for b in briefs]
    assert dates == sorted(dates, reverse=True)


def test_briefing_detail(api_client):
    r = api_client.get(f"{API}/briefings/brf_001", timeout=15)
    assert r.status_code == 200
    b = r.json()
    assert b["id"] == "brf_001"
    assert "tracks" in b
    for t in b["tracks"]:
        assert "title" in t and "artist" in t


def test_briefing_detail_404(api_client):
    r = api_client.get(f"{API}/briefings/brf_999", timeout=15)
    assert r.status_code == 404


# ---------- Vibe Search (AI) ----------
def test_vibe_search_pt_brief(api_client):
    payload = {
        "brief": "nostálgico anos 80 otimista comercial de carro 30s",
        "max_results": 6,
    }
    r = api_client.post(f"{API}/vibe-search", json=payload, timeout=90)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["brief"] == payload["brief"]
    assert isinstance(data["summary"], str) and data["summary"]
    matches = data["matches"]
    assert len(matches) >= 1
    tracks = api_client.get(f"{API}/tracks", timeout=15).json()
    valid_ids = {t["id"] for t in tracks}
    for m in matches:
        assert m["track_id"] in valid_ids
        assert 0 <= m["confidence"] <= 100
        assert isinstance(m["reasons"], list) and len(m["reasons"]) >= 1
        assert isinstance(m["hook_moment_sec"], int)


def test_vibe_search_brand_keyword(api_client):
    """Brief mentions Nike / sneaker → expect at least one match tagged sports or fashion."""
    payload = {"brief": "Nike sneaker drop urban confident 15s", "max_results": 5}
    r = api_client.post(f"{API}/vibe-search", json=payload, timeout=90)
    assert r.status_code == 200, r.text
    data = r.json()
    matches = data["matches"]
    assert len(matches) >= 1
    hit = False
    for m in matches:
        t = api_client.get(f"{API}/tracks/{m['track_id']}", timeout=15).json()
        cats = set(t.get("brand_categories", []))
        if cats & {"sports", "fashion"}:
            hit = True
            break
    assert hit, f"no match had sports/fashion brand: {[m['track_id'] for m in matches]}"


def test_vibe_search_empty_brief(api_client):
    r = api_client.post(f"{API}/vibe-search", json={"brief": "xyzqqq", "max_results": 3},
                        timeout=60)
    assert r.status_code == 200
    assert len(r.json()["matches"]) >= 1


# ---------- License Quote ----------
def test_license_quote(api_client):
    payload = {
        "track_id": "trk_001",
        "territory": "worldwide",
        "media": "tv",
        "duration_months": 12,
        "exclusivity": "non-exclusive",
    }
    r = api_client.post(f"{API}/license/quote", json=payload, timeout=15)
    assert r.status_code == 200, r.text
    q = r.json()
    assert q["track_id"] == "trk_001"
    assert q["low_usd"] < q["mid_usd"] < q["high_usd"]
    assert q["multiplier"] > 0
    for k in ["territory", "media", "duration", "exclusivity"]:
        assert k in q["breakdown"]


def test_license_quote_404(api_client):
    payload = {
        "track_id": "trk_000",
        "territory": "worldwide",
        "media": "tv",
        "duration_months": 12,
        "exclusivity": "non-exclusive",
    }
    r = api_client.post(f"{API}/license/quote", json=payload, timeout=15)
    assert r.status_code == 404


def test_license_quote_variants(api_client):
    base = {
        "track_id": "trk_001",
        "territory": "single-country",
        "media": "social",
        "duration_months": 3,
        "exclusivity": "non-exclusive",
    }
    expensive = {**base, "territory": "worldwide", "media": "tv",
                 "duration_months": 60, "exclusivity": "fully-exclusive"}
    r1 = api_client.post(f"{API}/license/quote", json=base, timeout=15).json()
    r2 = api_client.post(f"{API}/license/quote", json=expensive, timeout=15).json()
    assert r2["mid_usd"] > r1["mid_usd"]
