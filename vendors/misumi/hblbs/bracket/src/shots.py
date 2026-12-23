"""Camera view for the preview: the bracket from the open side."""


def views(part):
    leg = part.values["leg"]
    return [("", {"target": [0, leg / 2, leg / 2], "yaw": -0.7, "pitch": 0.5, "distance": 3 * leg})]
