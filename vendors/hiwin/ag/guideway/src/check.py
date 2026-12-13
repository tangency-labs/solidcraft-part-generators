"""Independent specification ledger for the catalog dimensions and assembly."""
from runtime.check import run_measure
from .catalogue import SIZES


def declared_gap(rows, name, expected, source, reason):
    """An unmeasured foundation requirement is a declaration, never a result.

    Rows.gap treats absent model measurements as FAIL, so record the explicit
    GAP status here. Do not invent a zero mass or a measured value.
    """
    from runtime.check import GAP
    spec = "-" if expected is None else f"{expected:.4g}"
    rows.rows.append((GAP, name, spec, "-", "", source, "DECLARED GAP: " + reason))

def specifications(model):
    row = SIZES[model]
    return [(key, float(value), 'S210 p.210') for key, value in row.items()
            if key not in ('model', 'source', 'page', 'status') and value != '-']

def evaluate(model, measured):
    """Only an absent inspection declares measurement GAPs; incomplete ones fail."""
    absent = measured is None
    measured = {} if absent else measured
    from runtime.check import Rows
    rows = Rows()
    for key, expected, source in specifications(model):
        actual = measured.get(key)
        if actual is None and absent:
            declared_gap(rows, key, expected, source, 'Built-model probe unavailable')
        else:
            rows.num(key, expected, actual, .005, source)
    declared_gap(rows, 'block mass', None, 'S210 p.210', 'No mass or material density published in supplied chapter')
    declared_gap(rows, 'rail mass per metre', None, 'S210 p.210', 'No mass or material density published in supplied chapter')
    return rows

def block_slots(count):
    """Stable global identities: X blocks first, then Y blocks, without reuse."""
    return [(axis, index, f"Block {offset + index}")
            for axis, offset in (('x', 0), ('y', count))
            for index in range(1, count + 1)]


def check(part, design, out):
    """Inspect named rails without selecting bodies by their expected sizes.

    Missing or ambiguous bodies retain failed requirements. Named blocks are
    inspected for nominal mounting-hole patterns; unextracted labels still fail.
    """
    from .assembly import evaluate as evaluate_assembly, evaluate_geometry
    if design is None:
        return evaluate_assembly(part, {})
    measurement = run_measure(design, [
        {'command': 'inspect.measure', 'params': {}}
    ], out, 'ag-bodies')[0]
    # The host returns a list of body records for geometry queries.
    def geometry(response, key):
        if isinstance(response, dict):
            return response.get(key, [])
        return response[0].get(key, []) if len(response) == 1 else []
    probes = {}
    for axis in ('x', 'y'):
        if getattr(part, axis + '_mounting') != 'R':
            continue
        name = axis.upper() + 'Rail'
        bodies = [body for body in measurement.get('bodies', [])
                  if body.get('name') == name]
        if len(bodies) != 1:
            continue
        result = run_measure(design, [
            {'command': 'model.faces', 'params': {'body': name}},
            {'command': 'model.edges', 'params': {'body': name}},
        ], out, 'ag-' + axis + '-rail')
        probes[axis] = dict(body=bodies[0],
                            faces=geometry(result[0], 'faces'),
                            edges=geometry(result[1], 'edges'))
    # Block identity is a recipe contract, never inferred from expected sizes.
    # Keep slots for missing blocks so a later block cannot impersonate one.
    block_geometry = []
    for axis, index, name in block_slots(part.blocks):
        bodies = [body for body in measurement.get('bodies', [])
                  if body.get('name') == name]
        probe = None
        if len(bodies) == 1:
            result = run_measure(design, [
                {'command': 'model.faces', 'params': {'body': name}},
                {'command': 'model.edges', 'params': {'body': name}},
            ], out, 'ag-' + axis + '-block-' + str(index))
            probe = dict(body=bodies[0],
                         faces=geometry(result[0], 'faces'),
                         edges=geometry(result[1], 'edges'))
        block_geometry.append((axis, probe))
    probes['block_geometry'] = block_geometry
    rows = evaluate_geometry(part, probes)
    expected_names = {name for _, _, name in block_slots(part.blocks)}
    expected_names.update(axis.upper() + 'Rail' for axis in ('x', 'y')
                          if getattr(part, axis + '_mounting') == 'R')
    rows.eq('assembly unexpected bodies', 0,
            sum(body.get('name') not in expected_names
                for body in measurement.get('bodies', [])), 'S203 p.203')
    return rows
