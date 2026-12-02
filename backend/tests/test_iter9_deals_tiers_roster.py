# Iteration 9: Strict 33-artist roster, price tiers, license quote PT/EN, deals workflow, pitch package PDFs, vibe search
import os
import pytest
import requests

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"

ALLOWED = {
    # Sony BR
    "Luan Santana", "Ludmilla", "Pedro Sampaio", "Zaynara", "Raphaela Santos", "Panda",
    "Capital Inicial", "Gusttavo Lima", "Zé Vaqueiro", "Roberto Carlos", "Dennis DJ",
    "Luísa Sonza", "Marina Sena", "Baco Exu do Blues", "Pabllo Vittar",
    # Som Livre
    "Luan Pereira", "Marília Mendonça", "Dilsinho", "Zé Neto & Cristiano", "Jota.pê", "Djavan",
    "Melly", "Bruna Black", "Ayla & Julio Cesar", "Silva", "Maiara & Maraisa",
    "Israel & Rodolffo", "Menos É Mais",
    # Sony Int
    "Adele", "Beyoncé", "Harry Styles", "The Weeknd", "Shakira",
}

TIER_RANGES = {
    "classic-br": (175_000, 285_000),
    "hits-br": (115_000, 225_000),
    "international": (375_000, 755_000),
}


@pytest.fixture(scope="module")
def s():
    sess = requests.Session()
    sess.headers.update({"Content-Type": "application/json"})
    return sess


@pytest.fixture(scope="module")
def tracks(s):
    r = s.get(f"{API}/tracks", timeout=30)
    assert r.status_code == 200
    return r.json()


# ---- Catalog / dashboard ----
class TestCatalog:
    def test_dashboard_catalog_size(self, s):
        r = s.get(f"{API}/dashboard", timeout=20)
        assert r.status_code == 200
        assert r.json()["catalog_size"] == 300

    def test_tracks_count_300(self, tracks):
        assert len(tracks) == 300

    def test_all_artists_in_roster(self, tracks):
        bad = sorted({t["artist"] for t in tracks if t["artist"] not in ALLOWED})
        assert not bad, f"Artists outside roster: {bad}"

    def test_roster_coverage(self, tracks):
        present = {t["artist"] for t in tracks}
        missing = ALLOWED - present
        print("missing roster artists:", missing)
        assert not missing, f"Roster artists without tracks: {missing}"

    def test_tier_and_preview(self, tracks):
        bad_tier = [t["id"] for t in tracks if t.get("tier") not in {"classic-br", "hits-br", "international", "mid"}]
        assert not bad_tier, f"bad tier: {bad_tier[:10]}"
        bad_prev = [t["id"] for t in tracks if not str(t.get("preview_url", "")).split("?")[0].lower().endswith(".mp3")]
        assert not bad_prev, f"bad preview_url: {bad_prev[:10]}"

    def test_tier_price_ranges(self, tracks):
        out = []
        for t in tracks:
            rng = TIER_RANGES.get(t["tier"])
            if rng and not (rng[0] <= t["base_price_brl"] <= rng[1]):
                out.append((t["id"], t["tier"], t["base_price_brl"]))
        assert not out, f"Out of range: {out[:10]}"

    def test_unique_ids(self, tracks):
        ids = [t["id"] for t in tracks]
        assert len(ids) == len(set(ids))


# ---- License quote ----
class TestLicenseQuote:
    def _check(self, data, base_mult=None):
        assert data["low_brl"] > 0 and data["mid_brl"] > 0 and data["high_brl"] > 0
        assert data["low_brl"] < data["mid_brl"] < data["high_brl"]
        if base_mult is not None:
            assert data["mid_brl"] == int(data["base_price_brl"] * base_mult)
            assert data["low_brl"] == int(data["mid_brl"] * 0.85)
            assert data["high_brl"] == int(data["mid_brl"] * 1.20)

    def test_ptbr_keys(self, s, tracks):
        tid = tracks[0]["id"]
        r = s.post(f"{API}/license/quote", json={"track_id": tid, "territory": "brasil", "media": "tv-aberta",
                                                 "duration_months": 6, "exclusivity": "não-exclusivo"})
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["multiplier"] == 1.0
        self._check(d, 1.0)

    def test_en_legacy_keys(self, s, tracks):
        tid = tracks[0]["id"]
        r = s.post(f"{API}/license/quote", json={"track_id": tid, "territory": "worldwide", "media": "tv",
                                                 "duration_months": 12, "exclusivity": "non-exclusive"})
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["breakdown"]["territory"] == 1.9
        self._check(d, 1.9 * 1.0 * 1.6 * 1.0)

    def test_latam_mundial_exclusive(self, s, tracks):
        tid = tracks[5]["id"]
        for terr, tm in (("latam", 1.35), ("mundial", 1.9)):
            r = s.post(f"{API}/license/quote", json={"track_id": tid, "territory": terr, "media": "digital",
                                                     "duration_months": 24, "exclusivity": "exclusivo-categoria"})
            assert r.status_code == 200
            d = r.json()
            assert d["breakdown"] == {"territory": tm, "media": 0.55, "duration": 2.4, "exclusivity": 1.8}
            self._check(d, tm * 0.55 * 2.4 * 1.8)

    def test_quote_unknown_track_404(self, s):
        r = s.post(f"{API}/license/quote", json={"track_id": "nope", "territory": "brasil", "media": "tv-aberta",
                                                 "duration_months": 6, "exclusivity": "não-exclusivo"})
        assert r.status_code == 404


# ---- Deals workflow ----
@pytest.fixture(scope="module")
def deal(s):
    payload = {"client": "TEST_ Test Client Iter9", "project": "TEST_Proj", "brief": "Campanha verão, energia",
               "budget_brl": 500000, "media": "TV + Digital", "territory": "Brasil", "duration_months": 12,
               "exclusivity": "não-exclusivo"}
    r = s.post(f"{API}/deals", json=payload, timeout=20)
    assert r.status_code == 200, r.text
    d = r.json()
    yield d
    # Cleanup by id only
    from pymongo import MongoClient
    from dotenv import load_dotenv
    load_dotenv("/app/backend/.env")
    c = MongoClient(os.environ["MONGO_URL"])
    c[os.environ["DB_NAME"]].deals.delete_one({"id": d["id"]})


class TestDeals:
    def test_create_deal(self, deal):
        assert deal["id"].startswith("deal_")
        assert deal["custom"] is True
        assert deal["client"] == "TEST_ Test Client Iter9"
        assert deal["budget_brl"] == 500000
        assert deal["duration_months"] == 12
        assert deal["matched_tracks"] == [] and deal["saved_quotes"] == []

    def test_list_unified(self, s, deal):
        r = s.get(f"{API}/deals")
        assert r.status_code == 200
        ids = [d["id"] for d in r.json()]
        assert deal["id"] in ids
        assert any(i.startswith("brf_") for i in ids)

    def test_add_track_and_builtin_400(self, s, deal, tracks):
        tid = tracks[0]["id"]
        r = s.post(f"{API}/deals/{deal['id']}/tracks", json={"track_id": tid})
        assert r.status_code == 200
        assert tid in r.json()["matched_tracks"]
        # idempotent
        r = s.post(f"{API}/deals/{deal['id']}/tracks", json={"track_id": tid})
        assert r.json()["matched_tracks"].count(tid) == 1
        g = s.get(f"{API}/deals/{deal['id']}").json()
        assert tid in g["matched_tracks"] and g["tracks"][0]["id"] == tid
        r = s.post(f"{API}/deals/brf_001/tracks", json={"track_id": tid})
        assert r.status_code == 400
        r = s.post(f"{API}/deals/{deal['id']}/tracks", json={"track_id": "nope"})
        assert r.status_code == 404

    def test_save_multiple_quotes_and_delete(self, s, deal, tracks):
        tid = tracks[0]["id"]
        tid2 = tracks[1]["id"]
        q = s.post(f"{API}/license/quote", json={"track_id": tid, "territory": "latam", "media": "digital",
                                                 "duration_months": 12, "exclusivity": "não-exclusivo"}).json()
        ids = []
        for i, label in enumerate(["Opção 1", "Opção 2"]):
            body = {"track_id": tid, "option_label": label, "territory": "latam", "media": "digital",
                    "duration_months": 12, "exclusivity": "não-exclusivo", "low_brl": q["low_brl"],
                    "mid_brl": q["mid_brl"], "high_brl": q["high_brl"], "note": f"TEST note {i}"}
            r = s.post(f"{API}/deals/{deal['id']}/quotes", json=body)
            assert r.status_code == 200, r.text
            ids.append(r.json()["saved_quotes"][-1]["id"])
        assert all(i.startswith("quote_") for i in ids)
        g = s.get(f"{API}/deals/{deal['id']}").json()
        sq = g["saved_quotes"]
        assert [x["option_label"] for x in sq] == ["Opção 1", "Opção 2"]
        for k in ("low_brl", "mid_brl", "high_brl", "option_label", "territory", "media",
                  "duration_months", "exclusivity", "note"):
            assert k in sq[0]
        assert sq[0]["mid_brl"] == q["mid_brl"] and sq[1]["note"] == "TEST note 1"
        # quote on new track auto-adds track
        body = {"track_id": tid2, "option_label": "Opção 1", "territory": "brasil", "media": "tv-aberta",
                "duration_months": 6, "exclusivity": "não-exclusivo", "low_brl": 1, "mid_brl": 2, "high_brl": 3}
        r = s.post(f"{API}/deals/{deal['id']}/quotes", json=body)
        assert tid2 in r.json()["matched_tracks"]
        # builtin 400
        r = s.post(f"{API}/deals/brf_001/quotes", json=body)
        assert r.status_code == 400
        # delete quote
        r = s.delete(f"{API}/deals/{deal['id']}/quotes/{ids[0]}")
        assert r.status_code == 200
        g = s.get(f"{API}/deals/{deal['id']}").json()
        assert ids[0] not in [x["id"] for x in g["saved_quotes"]]
        assert ids[1] in [x["id"] for x in g["saved_quotes"]]
        # delete track removes its quotes
        r = s.delete(f"{API}/deals/{deal['id']}/tracks/{tid}")
        assert r.status_code == 200
        g = s.get(f"{API}/deals/{deal['id']}").json()
        assert tid not in g["matched_tracks"]
        assert all(x["track_id"] != tid for x in g["saved_quotes"])
        assert any(x["track_id"] == tid2 for x in g["saved_quotes"])

    def test_deal_404(self, s):
        assert s.get(f"{API}/deals/deal_nonexistent").status_code == 404
        assert s.delete(f"{API}/deals/deal_nonexistent/quotes/quote_x").status_code == 404

    def test_create_deal_validation(self, s):
        r = s.post(f"{API}/deals", json={"client": "", "project": "x"})
        assert r.status_code == 422


# ---- Pitch package ----
class TestPitchPackage:
    def test_package_track_only(self, s, tracks):
        r = s.post(f"{API}/pitch-package", json={"track_id": tracks[0]["id"]})
        assert r.status_code == 200
        docs = r.json()["documents"]
        assert len(docs) == 1 and docs[0]["download_url"].endswith("onepager.pdf")

    def test_package_with_deal(self, s, tracks, deal):
        r = s.post(f"{API}/pitch-package", json={"track_id": tracks[0]["id"], "deal_id": deal["id"]})
        assert r.status_code == 200
        docs = r.json()["documents"]
        assert len(docs) == 2
        assert docs[1]["download_url"] == f"/api/pitch-package/deal/{deal['id']}.pdf"
        r = s.post(f"{API}/pitch-package", json={"track_id": tracks[0]["id"], "deal_id": "brf_001"})
        assert len(r.json()["documents"]) == 2

    def test_onepager_pdf(self, s, tracks):
        for t in (tracks[0], tracks[-1]):
            r = s.get(f"{API}/pitch-package/{t['id']}/onepager.pdf", timeout=60)
            assert r.status_code == 200
            assert r.headers["content-type"].startswith("application/pdf")
            assert r.content[:4] == b"%PDF" and len(r.content) > 1000

    def test_deal_pdf(self, s, deal):
        for did in (deal["id"], "brf_001"):
            r = s.get(f"{API}/pitch-package/deal/{did}.pdf", timeout=60)
            assert r.status_code == 200
            assert r.content[:4] == b"%PDF" and len(r.content) > 1000
        assert s.get(f"{API}/pitch-package/deal/deal_nope.pdf").status_code == 404


# ---- Vibe search ----
class TestVibe:
    def test_vibe_search(self, s, tracks):
        r = s.post(f"{API}/vibe-search", json={"brief": "Comercial de cerveja no verão, energia alta, festa na praia"},
                   timeout=90)
        assert r.status_code == 200, r.text
        m = r.json()["matches"]
        assert len(m) > 0
        confs = [x["confidence"] for x in m]
        assert all(c > 80 for c in confs), confs
        assert confs == sorted(confs, reverse=True)
        ids = {t["id"] for t in tracks}
        assert all(x["track_id"] in ids for x in m)
