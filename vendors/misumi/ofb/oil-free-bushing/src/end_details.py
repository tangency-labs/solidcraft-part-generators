"""Printed straight end details, independent of recipe configuration tables."""
import csv
from pathlib import Path


def details(kind):
    """Return applicable printed labels; missing geometry remains a declared GAP."""
    path = Path(__file__).resolve().parent.parent / 'data/straight-end-details.csv'
    with path.open(newline='') as stream:
        return [row for row in csv.DictReader(stream) if row['type'] == kind]
