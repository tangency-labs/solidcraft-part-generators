"""Camera view for the preview: the inside corner and one side wall of the bracket."""
from .catalogue import CAST, NUT_FIXING, THICK


def views(part):
    row = CAST.get(part.row) or NUT_FIXING.get(part.row) or THICK[part.row]
    leg = row.get("leg_z") or row["leg"]
    return [("", {"target": [0, leg / 3, leg / 3], "yaw": 0.75, "pitch": 0.45, "distance": 3.2 * max(leg, row["width"])})]
