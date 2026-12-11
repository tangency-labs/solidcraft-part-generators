"""Reproduce reader tables from independently cited catalogue rows."""
import csv
from .catalogue import DATA

def tables(design):
    if design != 'mg-set': raise ValueError(design)
    out = {}
    for name in ('rails', 'blocks', 'caps'):
        with (DATA/(name+'.csv')).open() as f: rows=list(csv.reader(f))
        if name == 'blocks':
            rows = [['key']+rows[0]]+[[r[0]+r[1]]+r for r in rows[1:]]
        out[name+'.csv']=rows
    return out
