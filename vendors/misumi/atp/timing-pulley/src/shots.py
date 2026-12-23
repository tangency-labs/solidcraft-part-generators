"""Views of a pulley for previews and proofs: it lies along X from the near end at x = 0, its axis through the origin, the hub on +X."""
def views(part):
    target = [part.overall / 2, 0, 0]
    reach = max(part.overall, part.flange_f, part.od) * 3.2
    return [('', dict(target=target, yaw=-.7, pitch=.5, distance=reach)),
            ('side', dict(target=target, yaw=-1.4, pitch=.2, distance=reach))]
