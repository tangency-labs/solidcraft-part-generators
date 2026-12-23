"""Views of a bearing with housing for previews and proofs: the shaft axis along X, seen from the counterbore side."""


def views(part):
    target = [part.v("T") / 2, 0, 0]
    reach = max(part.v("H"), part.v("T")) * 3
    return [('', dict(target=target, yaw=-.7, pitch=.4, distance=reach))]
