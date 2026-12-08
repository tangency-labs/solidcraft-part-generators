"""Row statuses of a proof: pure functions, no PDF or image libraries (so they import anywhere, CI's quick job included)."""
from __future__ import annotations

CONFLICT = "CONFLICT"

def indep_status(r):
    """(percent difference, status) of an independent row: "match", "OUTSIDE", "CONFLICT" (outside, and the generator declares why:
    the source's printed values contradict each other) or "STALE CONFLICT" (declared, yet inside its band: the declaration must go)."""
    pct = (r["ours"] / r["published"] - 1) * 100; ok = abs(pct) <= r["tol_pct"] + 1e-9
    if r.get("conflict"):
        return pct, ("STALE CONFLICT" if ok else CONFLICT)
    return pct, ("match" if ok else "OUTSIDE")

def spec_label(ok) -> str:
    return CONFLICT if ok == CONFLICT else ("PASS" if ok else "FAIL")
