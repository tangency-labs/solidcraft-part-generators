"""Camera view for the preview: the inside corner and the profile end of the bracket."""
from .catalogue import FLANGE, TRIANGLE


def views(part):
    row = TRIANGLE[part.key] if part.key in TRIANGLE else FLANGE[part.key]
    leg, width = row["leg"], row["width"]
    return [("", {"target": [0, leg / 3, leg / 3], "yaw": 0.75, "pitch": 0.45, "distance": 3.0 * max(leg, width)})]
