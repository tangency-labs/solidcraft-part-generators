"""Camera view for the preview: the straight carrier with both brackets, from above and to one side."""


def views(part):
    length = part.links * part.P + 2 * (part.end_len + part.comb_len)
    return [("", {"target": [part.links * part.P / 2, 0, part.B / 2], "yaw": -0.6, "pitch": 0.7, "distance": 1.5 * length})]
