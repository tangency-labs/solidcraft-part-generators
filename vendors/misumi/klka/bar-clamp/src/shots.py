"""Camera views: from the slit or saddle side and above, so that the bore, the slit and the counterbore are seen; and the front view of the page."""


def views(part):
    s = part.spec
    back, front = (s["E"], s["A"]) if part.design == "arm" else (s["E"], s["G"])
    target = [(front + part.length - back) / 2, 0, 0]
    reach = 2.2 * (back + front + part.length)
    return [("", {"target": target, "yaw": -2.1, "pitch": .55, "distance": reach}),
            ("front", {"target": target, "yaw": -1.5708, "pitch": 0, "distance": reach})]
