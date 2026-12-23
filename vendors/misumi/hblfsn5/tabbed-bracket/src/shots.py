"""Camera view for the preview: the inside corner and one side wall of the bracket."""
from .catalogue import CAST, NUT_FIXING


def views(part):
    row = CAST.get(part.row) or NUT_FIXING[part.row]
    leg = row["leg_z"]
    return [("", {"target": [0, leg / 3, leg / 3], "yaw": 0.75, "pitch": 0.45, "distance": 3.2 * max(leg, row["width"])})]
