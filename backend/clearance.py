"""Legal clearance overlays — mark specific tracks with territorial/sample conflicts.

Kept separate from the main catalog files so the sync team can maintain it
without touching creative metadata. In production this lives in Postgres.
"""
from typing import Dict, List

# Each entry: track_id → list of conflicts.
# Severity: "blocked" (do NOT quote), "pending" (needs clearance),
# "warning" (deal-ok with condition).
CLEARANCE_CONFLICTS: Dict[str, List[Dict]] = {
    "trk_003": [
        {"territory": "USA", "severity": "warning",
         "issue": "Horn sample 'Chicago Nights' cleared but re-negotiated every 5 years.",
         "expires": "2027-06-30"},
    ],
    "trk_020": [
        {"territory": "SEA (Singapore, Malaysia, Thailand, Indonesia, Vietnam)",
         "severity": "pending",
         "issue": "Local publisher approval required for choir sample. ETA 3 weeks.",
         "expires": None},
        {"territory": "China", "severity": "blocked",
         "issue": "Composer refused China exploitation clauses.",
         "expires": None},
    ],
    "trk_030": [
        {"territory": "Worldwide", "severity": "warning",
         "issue": "Vinyl crackle from 1968 archive — publisher cleared, additional fee ~US$ 4,200.",
         "expires": None},
    ],
    "trk_047": [
        {"territory": "Germany, Austria, Switzerland (DACH)", "severity": "pending",
         "issue": "GEMA registration mismatch on rhythm guitarist. Reconciling.",
         "expires": None},
    ],
    "trk_069": [
        {"territory": "Brazil", "severity": "warning",
         "issue": "ECAD split with co-writer under revision. Deal ok, invoice may adjust.",
         "expires": "2026-12-31"},
    ],
    "trk_099": [
        {"territory": "Japan", "severity": "pending",
         "issue": "Local exclusivity request from previous licensee overlap.",
         "expires": None},
    ],
}


SEVERITY_ORDER = {"blocked": 0, "pending": 1, "warning": 2}


def get_conflicts(track_id: str) -> List[Dict]:
    return CLEARANCE_CONFLICTS.get(track_id, [])


def enriched_status(track: dict) -> str:
    """Return the WORST status considering explicit `clearance_status` and conflicts."""
    conflicts = get_conflicts(track["id"])
    if any(c["severity"] == "blocked" for c in conflicts):
        return "blocked"
    if track.get("clearance_status") == "blocked":
        return "blocked"
    if any(c["severity"] == "pending" for c in conflicts):
        return "pending"
    if track.get("clearance_status") == "pending":
        return "pending"
    return "clear"


def all_flagged_tracks(catalog: List[dict]) -> List[Dict]:
    """Every track that has ANY conflict or is not fully clear."""
    out = []
    for t in catalog:
        conflicts = get_conflicts(t["id"])
        status = enriched_status(t)
        if conflicts or status != "clear":
            out.append({
                "track": {k: v for k, v in t.items() if k != "sample_info"},
                "sample_info": t.get("sample_info"),
                "conflicts": conflicts,
                "enriched_status": status,
            })
    # order: blocked first, then pending, then warning
    def sort_key(row):
        min_sev = min([SEVERITY_ORDER[c["severity"]] for c in row["conflicts"]] or [3])
        # bring status flag into the sort
        status_bump = SEVERITY_ORDER.get(row["enriched_status"], 3)
        return min(min_sev, status_bump)
    out.sort(key=sort_key)
    return out
