"""Camera views: the whole guide, and the rail end at x = 0."""


def views(part):
    middle = [part.rail_length / 2, 0, part.size["H"] / 2]
    return [("", {"target": middle, "yaw": -0.7, "pitch": 0.5, "distance": 1.6 * part.rail_length}),
            ("end", {"target": [0, 0, part.size["H"] / 2], "yaw": 0, "pitch": 0, "distance": 3 * part.size["W"]})]
