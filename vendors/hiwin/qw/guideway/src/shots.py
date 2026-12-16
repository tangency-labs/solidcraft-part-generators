"""Views of a rail, a block or a rail with blocks in its datum (length along Y)."""


def views(part):
    length = part.length or part.block_length
    return [("", dict(target=[0, length/2, 0], yaw=-.7, pitch=.5,
                      distance=2*length))]
