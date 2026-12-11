"""Casting views for the existing SolidCraft preview tool."""
def views(part):
    leg = float(part.spec["leg"])
    width = float(part.spec["width"])
    target = [width / 2, -leg / 2, leg / 2]
    return [("", {"target": target, "yaw": -0.7, "pitch": 0.5, "distance": 3 * leg}),
            ("side", {"target": target, "yaw": -1.5708, "pitch": 0.0, "distance": 3 * leg})]
