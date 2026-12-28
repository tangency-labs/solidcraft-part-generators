"""Camera on the standard rectangle, with T along Z."""
def views(part):
    return [("", {"target": [part.A / 2, part.B / 2, part.T / 2], "yaw": -.7, "pitch": .7,
                   "distance": 2.5 * max(part.A, part.B)})]
