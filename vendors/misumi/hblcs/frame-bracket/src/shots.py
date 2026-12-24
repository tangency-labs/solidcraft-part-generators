"""Camera view for the preview: the legs of a corner blind bracket, or the profile of an angled one."""
from .catalogue import ANGLE, BLIND


def views(part):
    if part.shape == "blind":
        size = BLIND[part.size]
        reach = size["plate"] + size["gap"] + size["wing_len"]
        return [("", {"target": [reach / 2, reach / 2, reach / 3], "yaw": 0.75, "pitch": 0.45, "distance": 3.0 * reach})]
    row = ANGLE[part.size]
    return [("", {"target": [0, row["arm"] / 3, row["arm"] / 3], "yaw": 0.75, "pitch": 0.45, "distance": 3.0 * row["arm"]})]
