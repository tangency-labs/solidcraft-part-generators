"""Camera view for the preview: the near end and the slotted or tapped face, from above."""


def views(part):
    shown = min(part.length, 6 * part.width)          # a long rail: its first end, not a thin line
    return [("", {"target": [shown / 2, 0, part.height / 2], "yaw": -0.9, "pitch": 0.7, "distance": 1.6 * shown})]
