"""Camera view for the preview: each part seen from the front and a little above."""


def views(part):
    if part.design == "hnfjn-leveling-mount":
        top = part.row["H_" + part.part_type] + part.length
        target, size = [0, 0, top / 2], max(top, float(part.row["D"]))
    elif part.design == "hnfjn-door-caster":
        target, size = [10, 0, 41], 220
    else:
        target, size = [part.row["hole_x"] / 2, 0, part.row["height"] / 2], part.row["height"]
    return [("", {"target": target, "yaw": -0.9, "pitch": 0.35, "distance": 2.2 * size})]
