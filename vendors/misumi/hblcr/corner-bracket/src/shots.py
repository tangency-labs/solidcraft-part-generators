"""Views of the corner block for previews and proofs: the block fills x 0..19, y 0..18, z 0..19."""
def views(part):
    target = [part.width_x / 2, part.depth_y / 2, part.height_z / 2]
    reach = max(part.width_x, part.depth_y, part.height_z) * 4
    return [("", dict(target=target, yaw=-.7, pitch=.5, distance=reach)),
            ("back", dict(target=target, yaw=2.4, pitch=.5, distance=reach))]
