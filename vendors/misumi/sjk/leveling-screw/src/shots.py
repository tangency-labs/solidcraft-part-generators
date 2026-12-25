"""Camera view for the preview: the side of the part; the axis is X."""


def views(part):
    size = 2.0 * max(part.row["B"], part.length + (part.row.get("T") or 20))
    return [("", {"target": [part.length / 2, 0, 0], "yaw": -0.6, "pitch": 0.35, "distance": 2.2 * size})]
