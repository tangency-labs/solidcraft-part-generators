"""Shared by the proof tests of three MISUMI families: run a proof hook on calculated replies and read its verdict."""
import re

from runtime.proof import section


def evaluate(row):
    """As runtime/proof/page.py judges a row, without its PDF imports."""
    want = row["printed"] if isinstance(row["printed"], (int, float)) else row["drawing"]
    return None if want is None else abs(row["ours"] - want) <= row["tol"] + 1e-12


def outside(proof, code, build):
    """The table rows out of tolerance."""
    return [r["item"] for r in proof.dimensions(code, {}, {}, build) if evaluate(r) is False]


def overlay_box(proof, code, build):
    """(width, height) of the section that the overlay compares with the drawing."""
    meta = proof.drawing(code)
    u0, u1, v0, v1 = section.properties(build["edges"], meta["plane"], meta["at"])["bbox"]
    return round(u1 - u0, 6), round(v1 - v0, 6)


def letters(proof, code, build):
    """The letters that have a dimension line or a leader in the drawn views."""
    views = proof.views(code, build)
    drawn = {d.letter for v in views for d in v.dims if d.side or d.tip}
    text = "".join(v.svg()[0] for v in views)
    missing = [d.label for v in views for d in v.dims if (d.side or d.tip) and not re.search(">" + re.escape(d.label) + "<", text)]
    assert not missing, missing
    return drawn
