"""Camera view for the preview: the side of the screw with its nut; the axis is X."""


def views(part):
    ahead = part.row.get("H") or (part.row["A"] if part.design == "anb-knob-screw" else 0)
    total = part.length + ahead
    return [("", {"target": [total / 2, 0, 0], "yaw": -0.6, "pitch": 0.35, "distance": 2.2 * max(total, 2.5 * part.row["B"])})]
