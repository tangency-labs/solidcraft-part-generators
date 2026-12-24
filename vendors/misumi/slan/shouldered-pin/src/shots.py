"""Camera view for the preview: the pin from the side, a little above, the flange flat toward the viewer."""
from .check import stations


def views(part):
    length = stations(part)["end"]
    return [("", {"target": [length / 2, 0, 0], "yaw": -0.6, "pitch": 0.45, "distance": 2.2 * max(length, part.h)})]
