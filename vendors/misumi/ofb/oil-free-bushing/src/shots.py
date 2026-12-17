"""Views along and across the bushing axis for CI rendering."""
def views(part):
    length = float(part.spec['length_mm'])
    outside = float(part.spec['outer_mm'])
    target = [length / 2, 0, 0]
    distance = 3 * max(length, outside)
    return [("", {"target": target, "yaw": -0.7, "pitch": 0.5, "distance": distance}),
            ("end", {"target": target, "yaw": 0, "pitch": 0, "distance": distance})]
