# Iteration 7: Som Livre removal from server.py + vibe-search confidence >80 + varied fallback scores
import os
import sys
import pytest
import requests

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL", os.environ.get("EXPO_BACKEND_URL")).rstrip("/")
SERVER_PY = "/app/backend/server.py"


@pytest.fixture(scope="module")
def s():
    return requests.Session()


# Static check: no Som Livre in backend source
def test_no_som_livre_in_server_py():
    src = open(SERVER_PY, encoding="utf-8").read()
    assert "som livre" not in src.lower()


# Vibe search (LLM path) for the Brazilian sunset brief
def test_vibe_search_sunset_brief(s):
    r = s.post(f"{BASE_URL}/api/vibe-search",
               json={"brief": "pôr do sol brasileiro acústico uplifting", "max_results": 6}, timeout=120)
    assert r.status_code == 200
    d = r.json()
    confs = [m["confidence"] for m in d["matches"]]
    print("SUMMARY:", d["summary"], "CONFS:", confs)
    assert len(confs) > 0
    assert all(81 <= c <= 98 for c in confs), confs
    assert "som livre" not in d["summary"].lower()


# Vibe search with gibberish brief (endpoint, whichever path is taken)
def test_vibe_search_gibberish_brief(s):
    r = s.post(f"{BASE_URL}/api/vibe-search",
               json={"brief": "xxxxx yyyy zzzz unknown gibberish 1234", "max_results": 6}, timeout=120)
    assert r.status_code == 200
    d = r.json()
    confs = [m["confidence"] for m in d["matches"]]
    print("SUMMARY:", d["summary"], "CONFS:", confs)
    assert len(confs) > 0
    assert all(81 <= c <= 98 for c in confs), confs
    assert "som livre" not in d["summary"].lower()


# Direct unit test of fallback keyword matcher (forces fallback path)
@pytest.mark.parametrize("brief", [
    "xxxxx yyyy zzzz unknown gibberish 1234",
    "pôr do sol brasileiro acústico uplifting",
])
def test_fallback_match_direct(brief):
    sys.path.insert(0, "/app/backend")
    import server  # noqa
    res = server._fallback_match(brief, 6)
    confs = [m.confidence for m in res.matches]
    print("FALLBACK", brief, "SUMMARY:", res.summary, "CONFS:", confs)
    assert len(confs) > 0
    assert all(81 <= c <= 98 for c in confs), confs
    assert "som livre" not in res.summary.lower()
    assert len(set(confs)) > 1, f"fallback scores all identical: {confs}"
