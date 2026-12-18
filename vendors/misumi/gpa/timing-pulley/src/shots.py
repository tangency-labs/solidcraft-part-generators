"""Views of a GPA pulley for previews and proofs: the pulley lies along X from x = 0 to x = W, its axis through the origin."""
def views(part):
    target = [part.width_w / 2, 0, 0]
    reach = max(part.width_w, part.flange_f) * 3.2
    return [('', dict(target=target, yaw=-.7, pitch=.5, distance=reach)),
            ('side', dict(target=target, yaw=-1.4, pitch=.2, distance=reach))]
