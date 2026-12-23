"""Views of a ring or pin for previews and proofs: the part lies in the XY plane."""


def views(part):
    d = part.dims
    if part.design == "internal-ring":
        size, target = d["d3"], [0, 0, d["t"] / 2]
    elif part.design == "cotter-pin":
        size = d["b"] + part.length + d["a"]
        target = [(part.length + d["a"] - d["b"]) / 2, 0, 0]
    else:
        size, target = d["L"], [d["L"] / 2, d["h"], 0]
    return [('', dict(target=target, yaw=-.5, pitch=.9, distance=size * 2.5)),
            ('top', dict(target=target, yaw=0, pitch=1.55, distance=size * 2.5))]
