"""Camera view for the preview: the face with the screw heads from above."""


def views(part):
    return [("", {"target": [part.l / 2, part.w / 2, part.thick / 2], "yaw": -0.7, "pitch": 0.8, "distance": 2.2 * part.l})]
