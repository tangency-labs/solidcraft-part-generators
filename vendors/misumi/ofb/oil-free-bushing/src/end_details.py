"""Printed end details, independent of recipe configuration tables."""
import csv
from pathlib import Path


def details(kind):
    """Return applicable printed labels; missing geometry remains a declared GAP."""
    families = {'MPBZ': 'straight', 'MPBZU': 'straight',
                'MPKZ': 'copper-shoulder', 'MPGZ': 'copper-shoulder', 'SHBZ': 'bronze', 'SHBR': 'bronze', 'SHFZ': 'bronze',
                'SHTNZ': 'flange', 'SHTZ': 'flange', 'MPTZ': 'flange', 'MPTSZ': 'flange', 'MPTNZ': 'flange'}
    path = (Path(__file__).resolve().parent.parent / 'data' /
            (families[{'MPTP': 'MPTZ', 'MPTNP': 'MPTNZ'}.get(kind, kind)] + '-end-details.csv'))
    with path.open(newline='') as stream:
        return [row for row in csv.DictReader(stream) if row['type'] == {'MPTP': 'MPTZ', 'MPTNP': 'MPTNZ'}.get(kind, kind)]
