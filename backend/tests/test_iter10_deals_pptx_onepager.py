# Iteration 10: deal deadline + PATCH, generated_docs persistence, PPTX pitch deck, detailed one-pager, tiers upward, docs filter, roster
import io
import os
import subprocess
import tempfile
import zipfile

import pytest
import requests

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
PPTX_MIME = "application/vnd.openxmlformats-officedocument.presentationml.presentation"

ALLOWED = {
    "Luan Santana", "Ludmilla", "Pedro Sampaio", "Zaynara", "Raphaela Santos", "Panda",
    "Capital Inicial", "Gusttavo Lima", "Zé Vaqueiro", "Roberto Carlos", "Dennis DJ",
    "Luísa Sonza", "Marina Sena", "Baco Exu do Blues", "Pabllo Vittar",
    "Luan Pereira", "Marília Mendonça", "Dilsinho", "Zé Neto & Cristiano", "Jota.pê", "Djavan",
    "Melly", "Bruna Black", "Ayla & Julio Cesar", "Silva", "Maiara & Maraisa",
    "Israel & Rodolffo", "Menos É Mais",
    "Adele", "Beyoncé", "Harry Styles", "The Weeknd", "Shakira",
}
TIER_RANGES = {
    "international": (472_000, 1_158_000),
    "classic-br": (297_000, 657_000),
    "hits-br": (192_000, 488_000),
}

CREATED = []


@pytest.fixture(scope="module")
def s():
    sess = requests.Session()
    sess.headers.update({"Content-Type": "application/json"})
    yield sess
    # cleanup by id
    try:
        from pymongo import MongoClient
        from dotenv import dotenv_values
        env = dotenv_values("/app/backend/.env")
        db = MongoClient(env["MONGO_URL"])[env["DB_NAME"]]
        for did in CREATED:
            db.deals.delete_one({"id": did})
        print("cleaned deals:", CREATED)
    except Exception as ex:  # noqa
        print("cleanup failed", ex)


@pytest.fixture(scope="module")
def tracks(s):
    r = s.get(f"{API}/tracks", timeout=30)
    assert r.status_code == 200
    return r.json()


def _create(s, **extra):
    payload = {"client": "TEST_ Iter10 Client", "project": "TEST_Iter10 Proj", "brief": "Campanha verão",
               "budget_brl": 800000, "media": "TV Aberta", "territory": "LATAM", "duration_months": 12,
               "exclusivity": "exclusivo-categoria", "deadline": "2027-01-31"}
    payload.update(extra)
    r = s.post(f"{API}/deals", json=payload, timeout=20)
    assert r.status_code == 200, r.text
    d = r.json()
    CREATED.append(d["id"])
    return d


# ---- Deals: deadline + PATCH ----
class TestDealsDeadlinePatch:
    def test_create_with_deadline_and_get(self, s):
        d = _create(s)
        assert d["deadline"] == "2027-01-31"
        assert d["generated_docs"] == []
        g = s.get(f"{API}/deals/{d['id']}").json()
        for k in ("deadline", "generated_docs", "updated_at"):
            assert k in g, k
        assert g["deadline"] == "2027-01-31"
        assert g["updated_at"]

    def test_patch_status_deadline_fields(self, s):
        d = _create(s)
        r = s.patch(f"{API}/deals/{d['id']}", json={"status": "fechado", "deadline": "2027-02-15",
                                                     "client": "  TEST_ Edited  ", "budget_brl": 999,
                                                     "duration_months": 24})
        assert r.status_code == 200, r.text
        p = r.json()
        assert p["status"] == "fechado" and p["deadline"] == "2027-02-15"
        assert p["client"] == "TEST_ Edited" and p["budget_brl"] == 999 and p["duration_months"] == 24
        assert p["updated_at"] >= d["updated_at"]
        g = s.get(f"{API}/deals/{d['id']}").json()
        assert g["status"] == "fechado" and g["deadline"] == "2027-02-15" and g["client"] == "TEST_ Edited"
        # project untouched
        assert g["project"] == d["project"]

    def test_patch_static_briefing_400(self, s):
        r = s.patch(f"{API}/deals/brf_001", json={"status": "fechado"})
        assert r.status_code == 400

    def test_patch_unknown_deal(self, s):
        r = s.patch(f"{API}/deals/deal_nope_xyz", json={"status": "fechado"})
        print("PATCH unknown deal ->", r.status_code)
        assert r.status_code in (400, 404)


# ---- Docs listing + pitch-package persistence ----
class TestPitchPackage:
    def test_docs_empty_default(self, s):
        d = _create(s)
        r = s.get(f"{API}/deals/{d['id']}/docs")
        assert r.status_code == 200
        assert r.json() == {"deal_id": d["id"], "packages": []}

    def test_package_3_docs_persist_replace_and_add(self, s, tracks):
        d = _create(s)
        t1, t2 = tracks[0]["id"], tracks[1]["id"]
        s.post(f"{API}/deals/{d['id']}/tracks", json={"track_id": t1})
        r = s.post(f"{API}/pitch-package", json={"track_id": t1, "deal_id": d["id"]}, timeout=30)
        assert r.status_code == 200, r.text
        docs = r.json()["documents"]
        assert [x["kind"] for x in docs] == ["onepager", "deal_brief", "pitch_deck"]
        deck = next(x for x in docs if x["kind"] == "pitch_deck")
        assert deck["download_url"] == f"/api/pitch-package/deal/{d['id']}.pptx"
        pk = s.get(f"{API}/deals/{d['id']}/docs").json()["packages"]
        assert len(pk) == 1 and pk[0]["track_id"] == t1 and len(pk[0]["documents"]) == 3
        first_id = pk[0]["id"]
        # same track -> replace
        s.post(f"{API}/pitch-package", json={"track_id": t1, "deal_id": d["id"]}, timeout=30)
        pk = s.get(f"{API}/deals/{d['id']}/docs").json()["packages"]
        assert len(pk) == 1 and pk[0]["id"] != first_id
        # different track -> add
        s.post(f"{API}/pitch-package", json={"track_id": t2, "deal_id": d["id"]}, timeout=30)
        pk = s.get(f"{API}/deals/{d['id']}/docs").json()["packages"]
        assert sorted(p["track_id"] for p in pk) == sorted([t1, t2])
        g = s.get(f"{API}/deals/{d['id']}").json()
        assert len(g["generated_docs"]) == 2

    def test_package_static_briefing_not_persisted(self, s, tracks):
        r = s.post(f"{API}/pitch-package", json={"track_id": tracks[0]["id"], "deal_id": "brf_001"})
        assert r.status_code == 200
        assert len(r.json()["documents"]) == 3
        assert s.get(f"{API}/deals/brf_001/docs").json()["packages"] == []


# ---- PPTX deck ----
class TestPPTX:
    def test_deck_valid(self, s, tracks):
        d = _create(s)
        s.post(f"{API}/deals/{d['id']}/tracks", json={"track_id": tracks[0]["id"]})
        s.post(f"{API}/deals/{d['id']}/tracks", json={"track_id": tracks[1]["id"]})
        r = s.get(f"{API}/pitch-package/deal/{d['id']}.pptx", timeout=60)
        assert r.status_code == 200
        assert r.headers["content-type"].startswith(PPTX_MIME)
        assert r.content[:2] == b"PK"
        from pptx import Presentation
        prs = Presentation(io.BytesIO(r.content))
        n = len(prs.slides)
        print("slides:", n)
        assert n >= 4 and n == 2 + 2 + 1
        txt = " ".join(sh.text_frame.text for sl in prs.slides for sh in sl.shapes if sh.has_text_frame)
        assert tracks[0]["title"] in txt and "PRÓXIMOS PASSOS" in txt

    def test_deck_empty_deal_slide_count(self, s):
        d = _create(s)
        r = s.get(f"{API}/pitch-package/deal/{d['id']}.pptx", timeout=60)
        assert r.status_code == 200
        from pptx import Presentation
        n = len(Presentation(io.BytesIO(r.content)).slides)
        print("empty-deal slides:", n)
        assert n >= 3

    def test_deck_404(self, s):
        assert s.get(f"{API}/pitch-package/deal/deal_nope.pptx").status_code == 404


# ---- One-pager PDF ----
class TestOnePager:
    def test_onepager_with_deal(self, s, tracks):
        d = _create(s)
        r = s.get(f"{API}/pitch-package/{tracks[0]['id']}/onepager.pdf", params={"deal_id": d["id"]}, timeout=60)
        assert r.status_code == 200 and r.content[:4] == b"%PDF"
        assert len(r.content) > 10_000, len(r.content)
        from pypdf import PdfReader
        txt = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(r.content)).pages)
        print("PDF size", len(r.content), "pages", len(PdfReader(io.BytesIO(r.content)).pages))
        print(txt[-1200:])
        for k in ("CÁLCULO DO FEE", "Fee base", "Multiplicador total", "Território", "Mídia", "Prazo", "Exclusividade"):
            assert k in txt, f"missing {k}"
        # LATAM 1.35 x TV aberta 1.0 x 12m 1.6 x categoria 1.8 = 3.89
        assert "3.89×" in txt or "3,89×" in txt, txt[-800:]


# ---- Tiers / docs / roster / quote ----
class TestCatalogTiersDocs:
    def test_tier_ranges(self, tracks):
        bad = []
        for t in tracks:
            rng = TIER_RANGES.get(t["tier"])
            if rng and not (rng[0] <= t["base_price_brl"] <= rng[1]):
                bad.append((t["id"], t["tier"], t["base_price_brl"]))
        tiers = {t["tier"] for t in tracks}
        print("tiers:", tiers)
        assert not bad, bad[:10]

    def test_roster(self, tracks):
        bad = sorted({t["artist"] for t in tracks if t["artist"] not in ALLOWED})
        assert not bad, bad

    def test_docs_only_two(self, s):
        r = s.get(f"{API}/docs")
        assert r.status_code == 200
        assert sorted(x["slug"] for x in r.json()) == ["comercial", "tecnica"]

    def test_removed_docs_404(self, s):
        for slug in ("mercado", "precos"):
            r = s.get(f"{API}/docs/{slug}.pdf")
            print(slug, r.status_code)
            assert r.status_code == 404

    def test_quote_ptbr_and_en(self, s, tracks):
        t = tracks[0]
        r = s.post(f"{API}/license/quote", json={"track_id": t["id"], "territory": "latam", "media": "tv-aberta",
                                                 "duration_months": 12, "exclusivity": "exclusivo-categoria"})
        assert r.status_code == 200
        d = r.json()
        assert d["mid_brl"] == int(t["base_price_brl"] * 1.35 * 1.0 * 1.6 * 1.8)
        r2 = s.post(f"{API}/license/quote", json={"track_id": t["id"], "territory": "worldwide", "media": "tv",
                                                  "duration_months": 6, "exclusivity": "fully-exclusive"})
        assert r2.status_code == 200
        assert r2.json()["breakdown"] == {"territory": 1.9, "media": 1.0, "duration": 1.0, "exclusivity": 3.5}
