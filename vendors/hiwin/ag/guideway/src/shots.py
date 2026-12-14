"""Preview views of the inserted rails and blocks."""
from .catalogue import SIZES


def views(part):
    height = float(SIZES[part.model]['H'])
    target = [part.x_length / 2, part.y_length / 2, height / 2]
    span = max(part.x_length, part.y_length)
    return [('', dict(target=target, yaw=-0.7, pitch=0.6, distance=2.2 * span)),
            ('block', dict(target=target, yaw=-0.7, pitch=0.35, distance=9 * height))]
