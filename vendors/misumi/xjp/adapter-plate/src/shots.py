"""Camera framing of the catalog accessory."""
def views(part):
    span = max(float(part.row.get(k, 0)) for k in ("width", "height", "thick", "length", "outer_d"))
    return [("", {"target": [0, 0, 0], "yaw": -0.6, "pitch": 0.6, "distance": span * 2.8})]
