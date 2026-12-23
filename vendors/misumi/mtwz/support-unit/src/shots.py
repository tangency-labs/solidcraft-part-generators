"""Views of the inserted part; the preview picture is produced by CI."""
from .catalogue import layout


def views(part):
    v = layout(part)
    size = max(v['base_w'], v.get('plate_top', v['top_z']))
    return [('', dict(target=[10, 0, v['axis_h']], yaw=.6, pitch=.45, distance=(5 if part.set else 3)*size))]
