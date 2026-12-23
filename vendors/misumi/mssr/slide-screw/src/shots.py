"""Camera view for the preview: the whole part (screws lie along X)."""


def views(part):
    if part.part_type == "MSSRH":
        b = part.bracket
        return [("", {"target": [b["L"] / 2, 0, 0], "yaw": -0.7, "pitch": 0.45, "distance": 3.0 * b["B"]})]
    if part.part_type == "MSSRN":
        return [("", {"target": [part.nut["A"] / 2, 0, 0], "yaw": -0.9, "pitch": 0.45, "distance": 3.0 * part.nut["H"]})]
    return [("", {"target": [part.length / 2, 0, 0], "yaw": -0.6, "pitch": 0.4, "distance": 1.6 * part.length})]
