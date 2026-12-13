"""Camera views for collar previews."""
def views(part):
    diameter = float(part.spec['D1'])
    width = float(part.spec.get('width', part.spec['B']))
    return [("", {"target": [0, 0, width/2], "yaw": -0.7,
                  "pitch": 0.5, "distance": 3*diameter})]
