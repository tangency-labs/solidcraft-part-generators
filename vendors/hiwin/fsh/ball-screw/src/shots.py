"""Camera views of a ball screw: it lies along X, the shorter side of the nut on the left and the oil hole up."""


def views(part):
    middle = part.nut_x + part.nut["nut_l"] / 2
    reach = max(part.length, part.nut["nut_l"], 2 * part.nut["flange_d"]) * 1.6
    target = [middle, 0, 0]
    return [("", {"target": target, "yaw": -2.4, "pitch": .4, "distance": reach}),
            ("side", {"target": target, "yaw": -1.5708, "pitch": 0, "distance": reach}),
            ("end", {"target": target, "yaw": 3.1416, "pitch": 0, "distance": reach})]
