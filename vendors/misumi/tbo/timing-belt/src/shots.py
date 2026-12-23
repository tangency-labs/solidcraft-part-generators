"""Views of a belt for previews: the strip lies along X from the origin, its width along Z."""


def views(part):
    return [("", {"target": [part.length / 2, 0, part.width / 2], "yaw": -0.7, "pitch": 0.5, "distance": part.length * 1.4}),
            ("end", {"target": [0, 0, part.width / 2], "yaw": -1.2, "pitch": 0.3, "distance": part.width * 6})]
