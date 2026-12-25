"""Camera view for the preview: a three quarter view of the whole part."""


def views(part):
    low = [part.flats["-" + axis][0] for axis in "XYZ"]
    high = [part.flats["+" + axis][-1] for axis in "XYZ"]
    size = max(b - a for a, b in zip(low, high))
    return [("", {"target": [(a + b) / 2 for a, b in zip(low, high)], "yaw": -0.7, "pitch": 0.45, "distance": 2.4 * size})]
