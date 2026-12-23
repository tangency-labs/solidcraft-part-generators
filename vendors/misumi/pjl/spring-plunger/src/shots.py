"""Views of a plunger for previews and proofs: it lies along X, the pin nose at x = 0 (fully out), the body on +X."""
def views(part):
    target = [part.overall / 2, 0, 0]
    reach = max(part.overall, part.diameter) * 3.0
    return [('', dict(target=target, yaw=-.7, pitch=.5, distance=reach)),
            ('side', dict(target=target, yaw=-1.55, pitch=.1, distance=reach))]
