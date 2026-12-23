"""Camera view for the preview: the closed catch from above and from one side."""


def views(part):
    target = {"mgcc": [0, 8, 6], "mgccu": [0, 0, 5], "jmcg": [11, 0, 4]}[part.family]
    return [("", {"target": target, "yaw": -0.6, "pitch": 0.7, "distance": {"mgcc": 130, "mgccu": 150, "jmcg": 80}[part.family]})]
