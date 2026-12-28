"""Axial bearing views; no vendor images."""
def views(part):
    size = part.values["D"]
    return [("", dict(target=[0, 0, 0], yaw=-.7, pitch=.5, distance=size * 3))]
