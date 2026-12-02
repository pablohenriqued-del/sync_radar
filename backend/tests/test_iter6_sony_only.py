# Iteration 6: Sony-only catalog, vibe-search >80%, BRL docs, no Som Livre
import os
import re
import pytest
import requests

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL", os.environ.get("EXPO_BACKEND_URL")).rstrip("/")
BANNED = {"Anitta", "IZA", "Legião Urbana", "MC João"}


@pytest.fixture(scope="module")
def s():
    return requests.Session()


@pytest.fixture(scope="module")
def tracks(s):
    r = s.get(f"{BASE_URL}/api/tracks", timeout=30)
    assert r.status_code == 200
    d = r.json()
    return d if isinstance(d, list) else d.get("tracks", d.get("items", []))


# Vibe search
class TestVibeSearch:
    def test_vibe_search_above_80(self, s):
        r = s.post(f"{BASE_URL}/api/vibe-search",
                   json={"brief": "pôr do sol brasileiro acústico uplifting", "max_results": 6}, timeout=90)
        assert r.status_code == 200
        d = r.json()
        print("SUMMARY:", d.get("summary"))
        confs = [m["confidence"] for m in d["matches"]]
        print("CONFS:", confs)
        for m in d["matches"]:
            print("REASONS:", m["reasons"])
        assert len(confs) > 0
        assert all(81 <= c <= 98 for c in confs), confs
        assert confs == sorted(confs, reverse=True)
        assert all(len(m["reasons"]) > 0 for m in d["matches"])
        assert "som livre" not in (d.get("summary") or "").lower(), d.get("summary")


# Branding
class TestBranding:
    def test_branding_only_sony(self, s):
        r = s.get(f"{BASE_URL}/api/branding", timeout=30)
        assert r.status_code == 200
        d = r.json()
        print("BRANDING:", str(d)[:600])
        items = d if isinstance(d, list) else d.get("skins", d.get("items", d.get("brands", [])))
        ids = [i.get("id") for i in items]
        assert ids == ["sony"], ids
        txt = str(d).lower()
        for b in ["somlivre", "som livre", "universal", "warner", "bmg"]:
            assert b not in txt, b


# Catalog
class TestCatalog:
    def test_tracks_count(self, tracks):
        assert len(tracks) == 300

    def test_publishers(self, tracks):
        br = [t for t in tracks if t.get("publisher") == "Sony Music Publishing Brasil"]
        intl = [t for t in tracks if t.get("publisher") == "Sony Music Publishing (adm. internacional)"]
        others = {t.get("publisher") for t in tracks} - {"Sony Music Publishing Brasil", "Sony Music Publishing (adm. internacional)"}
        print("BR", len(br), "INTL", len(intl), "OTHERS", others)
        assert len(br) >= 250
        assert len(intl) <= 50
        assert not others

    def test_banned_artists(self, tracks):
        bad = [t["artist"] for t in tracks if t.get("artist") in BANNED]
        assert not bad, bad

    def test_banned_artists_substring(self, tracks):
        bad = [t["artist"] for t in tracks
               if any(b.lower() in t.get("artist", "").lower() for b in ["anitta", "legião urbana", "mc joão"])
               or re.search(r"\bIZA\b", t.get("artist", ""))]
        assert not bad, bad

    def test_ludmilla_present(self, tracks):
        assert any(t.get("artist") == "Ludmilla" for t in tracks)

    def test_no_som_livre_label(self, tracks):
        bad = [t["id"] for t in tracks if "som livre" in str(t).lower()]
        assert not bad, bad[:10]

    def test_unique_ids(self, tracks):
        ids = [t["id"] for t in tracks]
        assert len(ids) == len(set(ids))

    def test_dashboard_catalog_size(self, s):
        r = s.get(f"{BASE_URL}/api/dashboard", timeout=30)
        assert r.status_code == 200
        assert r.json()["catalog_size"] == 300


# Docs
class TestDocs:
    def test_comercial_brl(self, s):
        r = s.get(f"{BASE_URL}/api/docs/comercial", timeout=30)
        assert r.status_code == 200
        html = r.text
        text = re.sub(r"<[^>]+>", " ", html)
        assert "US$" not in text
        assert "USD" not in text
        assert "R$" in text
        m = re.findall(r"R\$\s?[\d.,]+\s?(?:M|mi|K|mil)?", text)
        print("R$ samples:", m[:15])
        assert "som livre" not in text.lower()
