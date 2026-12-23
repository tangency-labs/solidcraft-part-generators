"""Reproduce reader tables from independently cited catalog rows."""
import csv
from .catalogue import DATA

def tables(design):
    if design not in ('mg-set', 'mgw-set'): raise ValueError(design)
    prefix = 'mgw_' if design == 'mgw-set' else ''
    out = {}
    for name in ('rails', 'blocks', 'caps'):
        with (DATA/(prefix+name+'.csv')).open() as f: rows=list(csv.reader(f))
        if name == 'blocks':
            rows = [['key']+rows[0]]+[[r[0]+r[1]]+r for r in rows[1:]]
        out[name+'.csv']=rows
    return out
