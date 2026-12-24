"""Proof page of a centering tool: the printed dimensions; loaded on demand. The pages print a side view only, one schematic per series."""
from .catalogue import parse


def drawing(code):
    return None


def dimensions(code, props, drw, build=None):
    part = parse(code)
    box = build["properties"]["bodies"][0]["bbox"] if build else None
    span = lambda axis: box["max"][axis] - box["min"][axis] if box else None
    row = lambda item, printed, axis: dict(item=item, tier=1, printed=printed, drawing=None, ours=span(axis), tol=.005, note=f"{part.source} p.{part.page}")
    return [row("L overall length", part.length, 0), row("D thick end", part.head, 1)]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    return ["The page prints one side view for the whole series, not to scale, so no drawing match is claimed.",
            "No weight or density is printed on the page, so there is no mass check."]
