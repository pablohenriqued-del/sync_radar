# Iteration 5 regression: docs pipeline BRL + robust vibe-search JSON parsing
import os
import re
import pytest
import requests

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL").rstrip("/")

PT_WORDS = re.compile(r"\b(de|da|do|com|para|que|uma|um|e|em|voz|emo|feminin|sertanej)", re.I)


# Bug fix #3 — commercial doc pipeline shows R$, no USD placeholders
class TestDocsComercial:
    def test_dashboard_has_brl(self):
        r = requests.get(f"{BASE_URL}/api/dashboard", timeout=30)
        assert r.status_code == 200
        d = r.json()
        assert "pipeline_value_brl" in d
        assert "pipeline_value_usd" not in d
        print("dashboard pipeline_value_brl:", d["pipeline_value_brl"])

    def test_docs_comercial_pipeline_brl(self):
        r = requests.get(f"{BASE_URL}/api/docs/comercial", timeout=30)
        assert r.status_code == 200
        html = r.text
        assert "{{LIVE_PIPELINE_USD}}" not in html
        assert "{{LIVE_PIPELINE_BRL}}" not in html
        assert "pipeline_value_usd" not in html
        assert not re.search(r"US\$ 0(?![,.\d])", html), "standalone 'US$ 0' found"
        m = re.search(r"Pipeline atual.{0,200}?(R\$\s?[\d.,]+\s?[Mk]?|US\$\s?[\d.,]+)", html, re.S)
        assert m, "pipeline mention not found"
        print("pipeline mention:", m.group(1))
        assert m.group(1).startswith("R$")
        assert re.match(r"R\$ \d+,\d+M", m.group(1)) or re.match(r"R\$ \d+k", m.group(1))
        others = re.findall(r"US\$\s?[\d.,]+|\bUSD\b", html)
        print("other USD mentions in doc (outside pipeline):", others)


# Bug fix #4 — vibe-search robust JSON parse still returns valid matches
class TestVibeSearch:
    def test_vibe_sertanejo(self):
        r = requests.post(
            f"{BASE_URL}/api/vibe-search",
            json={"brief": "sertanejo feminino emocional"},
            timeout=90,
        )
        assert r.status_code == 200, r.text
        d = r.json()
        matches = d.get("matches", [])
        assert len(matches) >= 1
        confs = [m["confidence"] for m in matches]
        print("confs:", confs, "source:", d.get("source"), "summary:", d.get("summary", "")[:120])
        for m in matches:
            assert 55 <= m["confidence"] <= 80, m
            assert isinstance(m["reasons"], list) and len(m["reasons"]) >= 1
            for rs in m["reasons"]:
                assert isinstance(rs, str) and rs.strip()
                assert PT_WORDS.search(rs), f"reason not pt: {rs}"
            print(m["track_id"], m["confidence"], m["reasons"])
        assert confs == sorted(confs, reverse=True)


# Bug fix #4 — unit check of nested _extract_first_json (extracted from server.py source)
def _load_extractor():
    import ast, textwrap, pathlib
    src = pathlib.Path(__file__).parent.parent.joinpath("server.py").read_text()
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "_extract_first_json":
            ns = {}
            exec(textwrap.dedent(ast.get_source_segment(src, node)), ns)
            return ns["_extract_first_json"]
    pytest.fail("_extract_first_json not found")


def test_extract_first_json_trailing_text():
    import json
    fn = _load_extractor()
    raw = '{"matches": [{"track_id": "trk_001", "reasons": ["a } b", "c \\" {d"]}], "summary": "x"}\n\nNota: espero que ajude {extra}'
    data = json.loads(fn(raw))
    assert data["matches"][0]["track_id"] == "trk_001"
    assert data["matches"][0]["reasons"][0] == "a } b"
    pre = 'Aqui está o JSON:\n' + raw
    assert json.loads(fn(pre))["summary"] == "x"
