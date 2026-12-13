"""Diagnostic rail-envelope views; no drawing comparison claimed."""
def views(part):
    span = max(part.x_length, part.y_length)
    return [("", {"target": [0, 0, 0], "yaw": -0.7, "pitch": 0.5,
                   "distance": 3 * span})]
