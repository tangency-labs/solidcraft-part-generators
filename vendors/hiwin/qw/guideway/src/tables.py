"""Compile cited design tables; the independent checker never imports these.

Printed values come from data/dimensions.csv; drawn section values (appearance,
never dimension-checked) from data/sections.csv. Missing labels, ambiguous keys
and disagreements between the two printed rail tables stop compilation rather
than choosing one silently.
"""
import csv
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / 'data'
DESIGNS = ('qw-guideway', 'qw-block', 'qw-assembly')
RAIL_LABELS = {
    'WR': 'rail_width', 'WB': 'rail_rows', 'HR': 'rail_height',
    'D': 'counterbore_d', 'h': 'counterbore_depth', 'd': 'rail_hole_d',
    'P': 'pitch', 'E': 'standard_end', 'rail_kg_m': 'rail_kg_m',
}
BLOCK_LABELS = {
    'H': 'assembly_height', 'H1': 'block_base', 'N': 'overhang',
    'W': 'block_width', 'B': 'mount_span_x', 'B1': 'mount_edge_x',
    'C': 'mount_span_y', 'L1': 'body_length', 'L': 'block_length',
    'K1': 'end_offset_k1', 'K2': 'end_offset_k2', 'G': 'grease_g',
    'M': 'mount_spec', 'T': 'flange_thickness', 'H2': 'height_h2',
    'H3': 'height_h3', 'T1': 'flange_step_t1', 'block_kg': 'block_kg',
}


def read(name):
    with (DATA / name).open(newline='') as stream:
        return list(csv.DictReader(stream))


def csv_rows(records):
    columns = list(records[0])
    return [columns] + [[r[c] for c in columns] for r in records]


def compile_tables(dimensions, rails, patterns):
    """Pivot only published labels, preserving '-' rather than inventing zero."""
    models = {}
    expected = set(RAIL_LABELS) | set(BLOCK_LABELS)
    for row in dimensions:
        model, label = row['model'], row['label']
        labels = models.setdefault(model, {})
        if label in labels:
            raise ValueError(f'{model}: duplicate dimension {label}')
        if label not in expected:
            raise ValueError(f'{model}: unknown dimension {label}')
        if not row['source'] or not row['page']:
            raise ValueError(f'{model} {label}: missing citation')
        labels[label] = row
    for model, labels in models.items():
        required = expected if model.startswith('QWW') else expected - {'T1'}
        if set(labels) != required:
            raise ValueError(f'{model}: missing dimensions {sorted(required-set(labels))}')
    blocks, rail_records = [], []
    by_pattern = {}
    for row in patterns:
        if row['model'] in by_pattern:
            raise ValueError('duplicate block pattern '+row['model'])
        by_pattern[row['model']] = row
    for model, labels in sorted(models.items()):
        citations = {(r['source'], r['page']) for r in labels.values()}
        if len(citations) != 1:
            raise ValueError(model+': mixed dimension citations')
        source, page = citations.pop()
        pattern = by_pattern[model]
        if (pattern['source'], pattern['page']) != (source, page):
            raise ValueError(model+': mounting pattern citation differs')
        block = {'key': model}
        block.update({name: labels[label]['value'] if label in labels else 'NONE'
                      for label, name in BLOCK_LABELS.items()})
        nominal, separator, depth = block['mount_spec'].partition('x')
        if not separator:
            depth = 'NONE'  # Flange table prints nominal diameter only.
        block.update(mount_d=nominal.removeprefix('M'), mount_depth=depth,
                     hole_count=pattern['hole_count'], source=source, page=page,
                     status='needs_review')
        blocks.append(block)
    seen = set()
    for length_row in rails:
        size = length_row['size']
        if size in seen:
            raise ValueError('duplicate rail size '+size)
        seen.add(size)
        square, flange = (models[f'QW{typ}{size}C{suffix}']
                          for typ, suffix in [('H', 'A'), ('W', 'C')])
        rail = {'key': size}
        for label, name in RAIL_LABELS.items():
            if square[label]['value'] != flange[label]['value']:
                raise ValueError(f'size {size}: conflicting rail dimension {label}')
            rail[name] = square[label]['value']
        if (rail['pitch'], rail['standard_end']) != (length_row['pitch'], length_row['end']):
            raise ValueError('size '+size+': conflicting rail length rule')
        rail.update(max_length=length_row['max_length'],
                    max_standard=length_row['max_standard'],
                    standard_lengths=length_row['standard_lengths'],
                    source=square['WR']['source'], page=square['WR']['page'],
                    alternate_source=flange['WR']['source'], alternate_page=flange['WR']['page'],
                    length_source=length_row['source'], length_page=length_row['page'],
                    status='needs_review')
        rail_records.append(rail)
    return {'blocks.csv': csv_rows(blocks), 'rails.csv': csv_rows(rail_records)}


def sections(records):
    """(kind, key) -> {parameter name: value}; a repeated name is an error."""
    result = {}
    for row in records:
        values = result.setdefault((row['kind'], row['key']), {})
        if row['name'] in values:
            raise ValueError('duplicate section value %s %s' % (row['key'], row['name']))
        values[row['name']] = row['value']
    return result


def with_columns(table, extra):
    """Append the per-key extra values as columns; every row must have the same set."""
    header, body = table[0], table[1:]
    names = list(extra[body[0][0]])
    for row in body:
        if sorted(extra[row[0]]) != sorted(names):
            raise ValueError(row[0] + ': section columns differ')
    return [header + names] + [row + [extra[row[0]][n] for n in names] for row in body]


def recipe_values(block):
    """Recipe parameters that follow from the printed row (same names as the recipe)."""
    model = block['key']
    flange = model.startswith('QWW')
    depth = block['mount_depth']
    return {
        # Square: thread depth l of Mxl and drawn hole depth T.  Flange: thread
        # depth T, then drill through the ear T1 into the bolt clearance below.
        'thread_depth': block['flange_thickness'] if flange else depth,
        'hole_depth': '%g' % (float(block['flange_step_t1']) + 1) if flange else block['flange_thickness'],
        'ear': block['flange_step_t1'] if flange else block['flange_thickness'],
        'pocket_d': '%g' % (1.5 * float(block['mount_d'])),
        'cols': '%d' % (int(block['hole_count']) // 2),
    }


def tables(design):
    if design not in DESIGNS:
        raise ValueError('unknown QW design ' + design)
    result = compile_tables(read('dimensions.csv'), read('rails.csv'), read('block-patterns.csv'))
    drawn = sections(read('sections.csv'))
    blocks = result['blocks.csv']
    records = [dict(zip(blocks[0], row)) for row in blocks[1:]]
    result['blocks.csv'] = with_columns(blocks, {
        r['key']: {**recipe_values(r), **drawn['block', r['key']]} for r in records})
    result['rails.csv'] = with_columns(result['rails.csv'], {
        row[0]: drawn['rail', row[0]] for row in result['rails.csv'][1:]})
    records = []
    for original in read('protection.csv'):
        records.append({'key': original['size'] + '-' + original['option'], **original})
    result['protection.csv'] = csv_rows(records)
    return result
