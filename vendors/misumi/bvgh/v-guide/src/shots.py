"""Camera views for the preview: single parts from the front and the side; tracks and sets from the start of the rail."""


def views(part):
    if part.design == "bvgh-wheel":
        return [("", {"target": [0, 0, 0], "yaw": -0.7, "pitch": 0.4, "distance": 2.8 * part.size["A"]})]
    if part.design == "bvgh-bushing":
        return [("", {"target": [part.size["L"] / 2, 0, 0], "yaw": -0.8, "pitch": 0.4, "distance": 3.5 * part.size["L"]})]
    if part.carriages:
        return [("", {"target": [part.length / 2, 0, 0], "yaw": -0.7, "pitch": 0.5, "distance": 1.6 * max(part.length, 2.5 * part.size["A"])})]
    return [("", {"target": [part.length / 2, 0, 0], "yaw": -0.7, "pitch": 0.5, "distance": 1.6 * part.length}),
            ("end", {"target": [0, 0, 0], "yaw": 0, "pitch": 0, "distance": 90})]
