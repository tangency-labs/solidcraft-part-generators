"""Camera view for the preview: the closed clamp from the front, above and one side."""


def views(part):
    s = part.size
    height = s["grip_z1"] if s.get("style", "vertical") == "vertical" else s["block_top"]
    length = s["base_w"] + s["reach"] + (s.get("overall") or 0) / 2
    return [("", {"target": [-s["reach"] / 3, 0, height / 2], "yaw": -0.5, "pitch": 0.45, "distance": 2.6 * max(length, height)})]
