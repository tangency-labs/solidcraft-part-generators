"""Expand SolidCraft configuration inheritance for recipe assertions."""
import json


def commands(text):
    result = json.loads(text)['commands']
    rows = {}
    for command in result:
        if command['command'] == 'config.row':
            row = command['params']
            values = dict(rows[row['from']]) if 'from' in row else {}
            values.update(row['values'])
            row['values'] = values
            rows[row['name']] = values
    return result
