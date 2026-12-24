"""Camera view for the preview: from the nut side and a little above (the shaft is X, the mounting face at the bottom)."""
from .catalogue import SET_GAP


def views(part):
    fixed, support = part.fixed, part.support
    high = fixed.L3 + fixed.L2 if fixed else support.L
    low = -SET_GAP - support.L if fixed and support else 0
    unit = fixed or support
    return [("", {"target": [(low + high) / 2, 0, unit.H / 2 - unit.h], "yaw": 0.7, "pitch": 0.45,
                  "distance": 2.4 * max(unit.B, unit.H, high - low)})]
