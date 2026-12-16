"""Design inputs generated from cited catalog rows, never checker inputs."""
import csv
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data'


def tables(design):
    if design not in ('cg-guideway', 'cg-block', 'cg-assembly'):
        raise ValueError(design)
    result = {}
    for filename, key in (('blocks', 'model'), ('lengths', 'size'),
                          ('bottom-rails', 'size'), ('seal-lengths', 'family'),
                          ('cover-end-jigs', 'model')):
        with (DATA / (filename + '.csv')).open(newline='') as stream:
            reader = csv.DictReader(stream)
            columns = [key] + [c for c in reader.fieldnames if c != key]
            result[filename.replace('-', '_') + '.csv'] = [columns] + [
                [row[c] for c in columns] for row in reader]
    return result
