"""Report CSV column mapping coverage without loading catalog PDFs."""
import csv
from pathlib import Path
from string import Formatter
import tomllib


def column_coverage(gen):
    """Yield (CSV, column, status, reason) for every data header."""
    path = gen / 'table-check.toml'
    config = tomllib.loads(path.read_text()) if path.exists() else {}
    checked = set()
    for table in config.get('table', []):
        csv_name = Path(table['csv']).as_posix()
        templates = table.get('value_templates', {})
        for column in table.get('columns', {}):
            template = templates.get(column, '{' + table.get('value_column', column) + '}')
            for _, field, _, _ in Formatter().parse(template):
                if field:
                    checked.add((csv_name, field))
    unchecked = {}
    for entry in config.get('unchecked', []):
        reason = entry.get('reason', '')
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError('unchecked column requires a nonempty reason')
        unchecked[(Path(entry['csv']).as_posix(), entry['column'])] = reason.strip()
    for path in sorted(gen.glob('data/*.csv')):
        name = path.relative_to(gen).as_posix()
        with path.open(newline='') as stream:
            columns = next(csv.reader(stream), [])
        for column in columns:
            key = (name, column)
            if key in checked:
                yield name, column, 'checked', ''
            elif key in unchecked:
                yield name, column, 'unchecked', unchecked[key]
            else:
                yield name, column, 'unmapped', ''


def report(generators, root, strict=False):
    failed = False
    for gen in generators:
        try:
            for csv_name, column, status, reason in column_coverage(gen):
                print(f'{gen.relative_to(root) if gen.is_relative_to(root) else gen}: '
                      f'{csv_name}: {column}: {status}' + (f' ({reason})' if reason else ''))
                failed |= strict and status == 'unmapped'
        except (OSError, ValueError, KeyError) as error:
            print(f'{gen.name}: {error}')
            failed = True
    return int(failed)
