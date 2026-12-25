"""Camera views of a miniature ball screw: it lies along X, the fine thread and the collar at the left."""


def views(part):
    middle = [part.length / 2, 0, 0]
    collar = [part.screw["left_l"] + part.screw["seat_l"], 0, 0]
    return [("", {"target": middle, "yaw": -.7, "pitch": .4, "distance": part.length * 1.5}),
            ("side", {"target": middle, "yaw": -1.5708, "pitch": 0, "distance": part.length * 1.5}),
            ("collar", {"target": collar, "yaw": -1.1, "pitch": .4, "distance": 90}),
            ("end", {"target": [part.nut_x, 0, 0], "yaw": 3.1416, "pitch": 0, "distance": part.length * 1.5})]
