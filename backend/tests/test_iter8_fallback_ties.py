# Iteration 8: fallback keyword scoring must vary by rank (at most 1 tied pair), all confidences > 80
import os
import sys
from collections import Counter

import pytest
import requests

BASE_URL = os.environ.get("EXPO_BACKEND_URL", os.environ.get("EXPO_PUBLIC_BACKEND_URL")).rstrip("/")
GIBBERISH = "xxxxx yyyy zzzz random 1234"


def _tied_pairs(confs):
    return sum(c * (c - 1) // 2 for c in Counter(confs).values())


def _check(confs):
    assert len(confs) == 6, confs
    assert all(c > 80 for c in confs), confs
    assert all(c <= 98 for c in confs), confs
    assert confs == sorted(confs, reverse=True), f"not sorted desc: {confs}"
    assert _tied_pairs(confs) <= 1, f"too many ties: {confs}"


# Direct fallback path (deterministic, forces keyword scoring)
@pytest.mark.parametrize("brief", [GIBBERISH, "xxxxx yyyy zzzz unknown gibberish 1234", "qwerty asdf"])
def test_fallback_direct_no_ties(brief):
    sys.path.insert(0, "/app/backend")
    import server  # noqa
    res = server._fallback_match(brief, 6)
    confs = [m.confidence for m in res.matches]
    print("FALLBACK", brief, "CONFS:", confs)
    _check(confs)
    assert len({m.track_id for m in res.matches}) == 6


# Endpoint path via public URL (whichever path, LLM or fallback)
def test_vibe_search_endpoint_gibberish():
    r = requests.post(f"{BASE_URL}/api/vibe-search",
                      json={"brief": GIBBERISH, "max_results": 6}, timeout=120)
    assert r.status_code == 200
    d = r.json()
    confs = [m["confidence"] for m in d["matches"]]
    print("ENDPOINT SUMMARY:", d["summary"], "CONFS:", confs)
    _check(confs)
