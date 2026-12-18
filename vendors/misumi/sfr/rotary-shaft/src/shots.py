"""Views of a rotary shaft for previews and proofs: the shaft lies along X from the origin."""
def views(part):
    target = [part.length / 2, 0, 0]
    reach = max(part.length, 20) * 1.6
    return [('', dict(target=target, yaw=-.7, pitch=.5, distance=reach))]
