"""Complete assembly probe ledger, independent of insertion configuration tables.

This is a measurement contract, not a builder or a claim that probes exist.
Each block probe maps printed p.210 labels to independently measured lengths.
Both perpendicular rails have separate probes, including their hole patterns.
"""
from . import check, rail


def evaluate(part, measured):
    """Collect rows for every block and rail without turning absence into PASS.

    ``blocks`` is a sequence of dictionaries keyed by p.210 dimension labels;
    ``x`` and ``y`` contain the geometric rail probes documented in rail.py.
    Rail-only labels are checked on the rails, not duplicated on every block.
    The caller supplies one perpendicular rail pair for this contract. The
    block count is the p.203 number per rail, checked across that pair.
    This contract does not infer a complete matched set from the Roman numeral.
    """
    from runtime.check import Rows
    rows = Rows()
    blocks = measured.get('blocks', [])
    if blocks is None:
        blocks = []
    count = 2 * part.blocks
    rows.eq('assembly block count', count, len(blocks), 'S203 p.203')
    rail_labels = {'WR', 'HR', 'D', 'h', 'd', 'P'}
    for index in range(count):
        probes = blocks[index] if blocks is not None and index < len(blocks) else {}
        for key, expected, source in check.specifications(part.model):
            if key in rail_labels:
                continue
            name = 'block ' + str(index + 1) + ' ' + key
            actual = probes.get(key)
            rows.num(name, expected, actual, .005, source)
    for axis in ('x', 'y'):
        if getattr(part, axis + '_mounting') == 'R':
            rows.rows.extend(rail.evaluate(part, axis, measured.get(axis) or {}).rows)
        else:
            check.declared_gap(rows, axis + ' bottom-mount rail', None,
                               'S204 p.204', 'HG rail dimensions not supplied')
    for name in ('block mass', 'rail mass per metre'):
        check.declared_gap(rows, name, None, 'S210 p.210',
                           'No mass or material density published in supplied chapter')
    return rows


def evaluate_geometry(part, measured):
    """Evaluate raw rail inspection responses alongside the block probe ledger.

    Each axis maps to body, faces and optional edges for exactly one selected
    rail. No body is selected using its expected dimensions. Block probes still
    require independent extraction; absent block probes fail their printed requirements.
    This pure adapter does not run a model or claim insertion validation.
    """
    from . import rail_measure
    # Preserve block and mass rows while replacing the summary rail probes.
    rows = evaluate(part, {'blocks': measured.get('blocks', [])})
    rows.rows = [row for row in rows.rows
                 if not row[1].startswith(('x rail ', 'y rail '))]
    for axis in ('x', 'y'):
        if getattr(part, axis + '_mounting') != 'R':
            continue  # evaluate already records the HG-dimensions GAP.
        probe = measured.get(axis)
        if probe is None:
            # Keep each printed requirement visible even when extraction is absent.
            # A single inspection failure would hide the missing dimension ledger.
            rows.rows.extend(rail.evaluate(part, axis, {}).rows)
            continue
        rows.rows.extend(rail_measure.evaluate(
            part, axis, probe.get('body', {}), probe.get('faces', []),
            probe.get('edges')).rows)
    if 'block_geometry' in measured:
        rows.rows = [row for row in rows.rows if row[1] != 'assembly block count']
        rows.eq('assembly block count', 2 * part.blocks,
                sum(probe is not None for _, probe in measured['block_geometry']),
                'S203 p.203')
    from . import block_measure
    for index, (axis, probe) in enumerate(measured.get('block_geometry', []), 1):
        prefix = 'block ' + str(index) + ' '
        rows.true(prefix + 'unique named body', probe is not None, 'S203 p.203')
        if probe is None:
            continue
        rows.true(prefix + 'closed body', probe.get('body', {}).get('closed', False),
                  'S210 p.210')
        mounting = block_measure.evaluate(part.model, probe.get('faces', []),
                                         0 if axis == 'x' else 1,
                                         probe.get('edges'))
        mounting.rows.extend(block_measure.envelope(
            part.model, probe.get('body', {}), 0 if axis == 'x' else 1).rows)
        # A geometric requirement replaces its unavailable summary probe.
        # Keep the individual hole/face rows, including failures: collapsing
        # them to one value could conceal a defect on the other mounting face.
        inspected = {label for label in ('M', 'B', 'C', 'l', 'L')
                     if any(row[1].endswith(' ' + label)
                            for row in mounting.rows)}
        rows.rows = [row for row in rows.rows
                     if row[1] not in {prefix + label for label in inspected}]
        rows.rows.extend((status, prefix + label.removeprefix('block '), *rest)
                         for status, label, *rest in mounting.rows)
    return rows
