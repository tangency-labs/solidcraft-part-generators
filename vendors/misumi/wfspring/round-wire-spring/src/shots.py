"""Camera views of a spring: it stands on z = 0 with its axis on Z."""


def views(part):
    target = [0, 0, part.length / 2]
    reach = max(part.length, 1.5 * part.outer_d) * 2.4
    return [("", {"target": target, "yaw": -.7, "pitch": .35, "distance": reach}),
            ("side", {"target": target, "yaw": -1.5708, "pitch": 0, "distance": reach})]
