"""Camera view for the preview: the part lies along X; a screw is seen from the socket end."""


def views(part):
    size = max(part.length + part.S, 2 * (part.A or part.M)) if part.family != "pad" else part.d
    return [("", {"target": [part.length / 2, 0, 0], "yaw": 2.4, "pitch": 0.5, "distance": 3 * size})]
