"""Camera view for the preview."""


def views(part):
    if part.part_type == "SDPT":
        return [("", {"target": [part.A / 2, 0, part.H / 2], "yaw": -0.7, "pitch": 0.6, "distance": 2.6 * max(part.A, part.B)})]
    length = part.L + part.end + part.G
    return [("", {"target": [part.L / 2, 0, 0], "yaw": -0.7, "pitch": 0.5,
                  "distance": 2.0 * max(length, 2 * (part.Y + part.F))})]
