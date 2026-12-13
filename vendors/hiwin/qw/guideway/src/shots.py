"""Views of the rail in its assembly datum."""
def views(part):
    length = part.length or 110
    return [("", dict(target=[0, length/2, 0], yaw=-.7, pitch=.5,
                       distance=2*length))]
