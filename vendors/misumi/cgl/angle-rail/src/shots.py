"""Suggested camera for a future SolidCraft preview."""

def views(part):
    return [("", {"target": [part.length / 2, part.width / 2, part.height / 2],
                  "yaw": -0.7, "pitch": 0.45, "distance": 2.6 * max(part.length, part.width, part.height)})]
