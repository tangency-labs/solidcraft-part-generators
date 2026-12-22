"""Expand SolidCraft configuration inheritance for recipe assertions."""
import json

from tests import shape_revision


def commands(text, revision=2):
    """The recipe as it evaluates at `revision` (the reader passes the newest), rows filled by inheritance."""
    result = shape_revision.at(json.loads(text)['commands'], revision)
    rows = {}
    for command in result:
        if command['command'] == 'config.row':
            row = command['params']
            values = dict(rows[row['from']]) if 'from' in row else {}
            values.update(row['values'])
            row['values'] = values
            rows[row['name']] = values
    return result
