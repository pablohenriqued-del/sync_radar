# Regression tests for pt-BR overhaul: dashboard BRL, catalog BR, vibe-search cap/sort/reasons, briefings BRL, branding skins
import os
import pytest
import requests

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL").rstrip("/")

PT_HINTS = ["ç", "ã", "õ", "é", "á", "í", "ó", "ú", "ê", " de ", " com ", " para ", " e ", " do ", " da "]


def looks_pt(text: str) -> bool:
    t = f" {text.lower()} "
    return any(h in t for h in PT_HINTS)


@pytest.fixture(scope="module")
def s():
    sess = requests.Session()
    sess.headers.update({"Content-Type": "application/json"})
    return sess


# Dashboard
class TestDashboard:
    def test_dashboard_brl(self, s):
        r = s.get(f"{BASE_URL}/api/dashboard")
        assert r.status_code == 200
        d = r.json()
        assert "pipeline_value_brl" in d and isinstance(d["pipeline_value_brl"], (int, float))
        assert "pipeline_value_usd" not in d
        assert d["catalog_size"] == 36
        # pipeline = sum of non-closed briefings
        b = s.get(f"{BASE_URL}/api/briefings").json()
        assert d["pipeline_value_brl"] == sum(x["budget_brl"] for x in b if x["status"] != "fechado")


# Catalog
class TestTracks:
    def test_tracks_count_and_key_ids(self, s):
        r = s.get(f"{BASE_URL}/api/tracks")
        assert r.status_code == 200
        tracks = {t["id"]: t for t in r.json()}
        assert len(tracks) == 36
        exp = {
            "trk_001": ("Djavan", "Oceano"),
            "trk_005": ("Anitta", "Envolver"),
            "trk_010": ("Marília Mendonça", "Infiel"),
            "trk_024": ("Alok", "Hear Me Now"),
        }
        for tid, (artist, title) in exp.items():
            assert artist in tracks[tid]["artist"], tid
            assert tracks[tid]["title"] == title, tid
            assert tracks[tid]["publisher"] in ("Sony Music Publishing Brasil", "Som Livre Edições Musicais"), tid

    def test_all_publishers_sony_or_somlivre(self, s):
        for t in s.get(f"{BASE_URL}/api/tracks").json():
            p = t["publisher"].lower()
            assert "sony" in p or "som livre" in p, t["id"]


# Vibe search (LLM)
class TestVibeSearch:
    @pytest.mark.parametrize("brief", [
        "pôr do sol brasileiro acústico uplifting",
        "comercial de carro esportivo, energia alta, eletrônico, noite na cidade",
    ])
    def test_vibe_search_cap_sort_reasons(self, s, brief):
        r = s.post(f"{BASE_URL}/api/vibe-search", json={"brief": brief}, timeout=90)
        assert r.status_code == 200, r.text
        d = r.json()
        m = d["matches"]
        assert len(m) > 0
        confs = [x["confidence"] for x in m]
        print("confs", confs, "summary", d["summary"])
        assert all(0 <= c <= 80 for c in confs)
        assert confs == sorted(confs, reverse=True)
        for x in m:
            assert isinstance(x["reasons"], list) and len(x["reasons"]) > 0
            assert all(isinstance(rr, str) and rr.strip() for rr in x["reasons"])
            print(x["track_id"], x["confidence"], x["reasons"])
        assert looks_pt(d["summary"])
        assert looks_pt(" ".join(m[0]["reasons"]))


# Briefings
class TestBriefings:
    def test_briefings_brl_and_pt_status(self, s):
        r = s.get(f"{BASE_URL}/api/briefings")
        assert r.status_code == 200
        b = r.json()
        assert len(b) > 0
        allowed = {"urgente", "em-negociação", "shortlist", "fechado"}
        for x in b:
            assert "budget_brl" in x and "budget_usd" not in x
            assert x["status"] in allowed, x["status"]


# Branding
class TestBranding:
    def test_only_sony_and_somlivre(self, s):
        r = s.get(f"{BASE_URL}/api/branding")
        assert r.status_code == 200
        builtin = [x["id"] for x in r.json() if not x.get("custom")]
        assert sorted(builtin) == ["somlivre", "sony"]
        for bad in ("universal", "warner", "bmg"):
            assert bad not in [x["id"] for x in r.json()]
