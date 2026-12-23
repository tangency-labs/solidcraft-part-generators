"""Views of a ring for previews and proofs: the ring lies in the XY plane, its opening at -Y."""


def views(part):
    d = part.dims
    size = d["D"] if part.design == "stwn-e-ring" else d["d3"] + 2 * d["a"]
    target = [0, 0, d["t"] / 2]
    return [('', dict(target=target, yaw=-.5, pitch=.9, distance=size * 2.5)),
            ('top', dict(target=target, yaw=0, pitch=1.55, distance=size * 2.5))]
