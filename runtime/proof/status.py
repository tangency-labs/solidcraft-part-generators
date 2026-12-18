"""Row statuses of a proof: pure functions, no PDF or image libraries (so they import anywhere, CI's quick job included)."""
from __future__ import annotations

CONFLICT = "CONFLICT"
GAP = "GAP"

def indep_status(r):
    """(percent difference, status) of an independent row: "match", "OUTSIDE", "CONFLICT" (outside, and the generator declares why:
    the source's printed values contradict each other) or "STALE CONFLICT" (declared, yet inside its band: the declaration must go)."""
    # A non-empty gap declares missing model detail, independently of the band.
    if r.get("gap") and r["ours"] is None:
        return None, GAP
    pct = (r["ours"] / r["published"] - 1) * 100; ok = abs(pct) <= r["tol_pct"] + 1e-9
    if r.get("gap"):
        return pct, GAP
    if r.get("conflict"):
        return pct, ("STALE CONFLICT" if ok else CONFLICT)
    return pct, ("match" if ok else "OUTSIDE")

def spec_label(ok) -> str:
    return ok if ok in (CONFLICT, GAP) else ("PASS" if ok else "FAIL")

def beyond_rounding(r) -> bool:
    """A matching independent row whose value lies outside the source's own printed rounding (the row's optional "rounding": half a
    unit of the last printed digit), though inside its band. The verdict names these rather than folding them into "matches"."""
    return r.get("rounding") is not None and abs(r["ours"] - r["published"]) > r["rounding"] + 1e-9

def verdict_beyond(wide) -> str:
    """The verdict's sentence for the rows beyond the printed rounding: [(item, percent, rounding)]."""
    return (" Inside the band but beyond the source's printed rounding: "
            + "; ".join(f"{i} ({p:+.2f} %, printed to +-{r:g})" for i, p, r in wide) + ".") if wide else ""
