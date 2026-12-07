"""Camera views of a MISUMI extrusion for tools/shots, tools/preview and tools/proof: the whole part and an end-on view of the section."""

def views(part):
    L = part.length
    end = max(55, 2.6 * max(part.spec.w, part.spec.h))
    return [("", {"target": [L / 2, 0, 0], "yaw": -0.7, "pitch": 0.5, "distance": max(60, L * 1.2)}),
            ("end", {"target": [0, 0, 0], "yaw": -1.5708, "pitch": 0.0, "distance": end})]
