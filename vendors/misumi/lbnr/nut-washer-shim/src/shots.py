"""Views of a nut, washer or shim ring for previews and proofs: the part is a prism along Z with its lower face on the XY plane."""
def views(part):
    size = max(part.af, part.outer_d, part.inner_d * 2, 1.0)
    height = max(part.height, part.thickness)
    target = [0, 0, height / 2]
    return [('', dict(target=target, yaw=-.7, pitch=.6, distance=size * 4)),
            ('top', dict(target=target, yaw=0, pitch=1.4, distance=size * 4))]
