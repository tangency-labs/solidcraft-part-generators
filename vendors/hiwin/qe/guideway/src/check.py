"""Fail-closed catalogue ledger; unmeasured dimensions remain GAPs."""
import csv
from runtime.check import Rows
from .guideway import DATA

with (DATA/'dimensions.csv').open(newline='') as f:
    SPEC = list(csv.DictReader(f))

def evaluate(part, measurements):
    rows = Rows()
    for row in SPEC:
        if row['model'] != (part.block or 'QEH'+part.size+'CA'):
            continue
        name = row['dimension']
        source = row['source']+' p.'+row['page']
        if name in measurements:
            rows.num(name,float(row['value']),measurements[name],.005,source)
        else:
            rows.gap(name,float(row['value']),None,source,
                     'Independent model measurement unavailable; never counted as a pass.')
    return rows

def check(part, design, out):
    return evaluate(part,{})
