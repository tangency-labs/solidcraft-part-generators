"""Camera view for the preview: the joint from the side of the head, the bit along its length."""


def views(part):
    if part.part_type == "HTJXL":
        return [("", {"target": [part.bit["l"] / 2, 0, 0], "yaw": -0.6, "pitch": 0.4, "distance": 1.6 * part.bit["l"]})]
    reach = max(part.screw["l"], part.plate["l"])
    return [("", {"target": [part.screw["l"] / 3, 0, 0], "yaw": -0.8, "pitch": 0.45, "distance": 2.8 * reach})]
