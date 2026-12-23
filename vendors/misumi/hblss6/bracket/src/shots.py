"""Camera view for the preview: the inside corner and the right end of the bracket, as the catalog draws it."""
from .catalogue import FLANGE, THIN, TRIANGLE


def views(part):
    row = THIN.get(part.shape) or TRIANGLE.get(part.shape) or FLANGE[part.shape]
    leg = max(row.get("leg") or 0, row.get("foot_leg") or 0, row.get("up_leg") or 0)
    return [("", {"target": [0, leg / 3, leg / 3], "yaw": 0.75, "pitch": 0.45, "distance": 3.0 * max(leg, row["width"])})]
