"""Camera views for the preview: the brackets from the front, the rods along their length, the discs on the face with the slit or flange side."""
from .catalogue import extent

VIEW = {"bracket": (-0.5, 0.4), "flag-bracket": (-2.4, 0.35), "flag-rod": (-0.6, 0.4), "set-disc": (0.6, 0.7), "slit-disc": (-0.5, 0.8)}


def views(part):
    x, y, z = extent(part)
    target = {"bracket": [0, y / 2, z / 2], "flag-bracket": [x / 2, 0, z / 2], "flag-rod": [x / 2, 0, 0]}.get(part.figure, [0, 0, z / 2])
    yaw, pitch = VIEW[part.figure]
    return [("", {"target": target, "yaw": yaw, "pitch": pitch, "distance": 2.4 * max(x, y, z)})]
