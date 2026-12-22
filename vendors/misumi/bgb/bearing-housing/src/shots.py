"""Views of a bearing with housing for previews and proofs: the shaft axis along X, the mounting face at z = 0."""
def views(part):
    left = part.T - part.W if part.W else 0
    target = [(left + part.T) / 2, 0, part.H / 2]
    reach = max(part.H, part.L, part.T - left) * 3
    yaw = 2.4 if part.design == "l-shape" else -.7       # the L-shape from its foot, the others from the retaining ring side
    return [('', dict(target=target, yaw=yaw, pitch=.4, distance=reach))]
