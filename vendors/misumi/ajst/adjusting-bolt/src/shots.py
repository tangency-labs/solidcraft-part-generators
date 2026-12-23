"""Camera view for the preview: the bolt from the side, its head toward the viewer (the axis is X, the head at -X)."""


def views(part):
    head = part.row["B"] + part.row["T"] + part.shoulder_l + part.row.get("C", part.row.get("A"))
    return [("", {"target": [(part.length - head) / 2, 0, 0], "yaw": -0.7, "pitch": 0.45, "distance": 1.6 * (part.length + head)})]
