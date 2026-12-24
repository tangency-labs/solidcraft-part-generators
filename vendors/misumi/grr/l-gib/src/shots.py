"""Camera views for the preview: the counterbored face from above, and the relief from below."""


def views(part):
    middle = [part.a / 2, part.b / 2, part.t / 2]
    return [("", {"target": middle, "yaw": -0.7, "pitch": 0.6, "distance": 2.2 * part.a}),
            ("relief", {"target": middle, "yaw": -0.7, "pitch": -0.6, "distance": 2.2 * part.a})]
