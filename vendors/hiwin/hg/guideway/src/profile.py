"""Drawn-only rail section, independent of dimension checking."""
import csv
from pathlib import Path


def rail_points(width, height):
    """Scale the p.43 size-25 vector measurements to printed WR and HR."""
    with (Path(__file__).parents[1] / 'data/profile.csv').open() as stream:
        return [(float(r['u']) * width / 23, float(r['w']) * height / 22)
                for r in csv.DictReader(stream) if r['outline'] == 'rail']
