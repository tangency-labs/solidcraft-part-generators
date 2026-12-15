"""List configured recipe features per block; does not claim CAD insertion.

Run with ordering codes as arguments. Defaults reproduce the CI failure examples.
The independent catalog parser selects topology and block count; no CAD is run.
"""
import json
from pathlib import Path
import sys

from .catalogue import parse

RECIPE = Path(__file__).parents[1] / 'parametric/hg-guideway/hg-guideway.recipe.json'
EXAMPLES = ('HGH20CA2R1000ZAH', 'HGW20HB2R820ZBC', 'HGW30CA1R445ZAH')


def terminal_features(active):
    """Select each body's last operation, rather than its intermediate solids.

    A rectangular pattern copies feature results. Selecting the initial box
    alongside later cuts can retain a bare copy of that box. The complete seed
    history stays active; only its final result belongs in the pattern.
    """
    terminals = {}
    for name, command in active.items():
        params = command['params']
        if params.get('operation') == 'new':
            terminals[name] = name
        for body in params.get('targets', []):
            if body in terminals:
                terminals[body] = name
    return [feature for body, feature in terminals.items()
            if not body.endswith('_Rail')]


def body_histories(active):
    """Require cuts to follow their own body's creation in recipe order."""
    histories = {}
    for name, command in active.items():
        params = command['params']
        if params.get('operation') == 'new':
            histories[name] = [name]
        if params.get('operation') == 'cut':
            for target in params.get('targets', []):
                if target not in histories:
                    raise ValueError('Cut precedes its body: ' + name)
                histories[target].append(name)
    return {body: history for body, history in histories.items()
            if not body.endswith('_Rail')}


def inventory(code, commands=None):
    part = parse(code)
    shape = 'F' if part.series == 'HGW' else 'S'
    topology = ('set' + part.rail_mount if part.kind == 'set' else 'block') + shape
    if part.kind == 'rail':
        raise ValueError('Block inventory requires a block or assembly code')
    if commands is None:
        commands = json.loads(RECIPE.read_text())['commands']
    prefix = 'g' + topology + '_'
    row = next(c['params']['values'] for c in commands
               if c['command'] == 'config.row' and c['params']['name'] == topology)
    active = {c['params']['name']: c for c in commands
              if c['command'].startswith('solid.')
              and c['params'].get('name', '').startswith(prefix)
              and row.get('suppress:' + c['params']['name']) is False}
    seeds = sorted(n for n in active if n.startswith(prefix + 'block0_'))
    required = ['SideStep', 'SideStepOpposite', 'Channel', 'EndChannel-1', 'EndChannel1']
    required += ['MountingHoles' + str(n) for n in range(1, 5)]
    required += [n + ' (appearance, approximate)' for n in
                 ('End-1', 'End1', 'TopPort-1', 'TopPort1',
                  'SidePort-1', 'SidePort1', 'Grease')]
    missing = [prefix + 'block0_' + n for n in required
               if prefix + 'block0_' + n not in active]
    if missing:
        raise ValueError('Missing active block features: ' + ', '.join(missing))
    body = prefix + 'Block1'
    if body not in active:
        raise ValueError('Missing active block body: ' + body)
    for name in seeds:
        params = active[name]['params']
        if params.get('operation') == 'cut':
            targets = params.get('targets', [])
            if not targets or any(target not in active for target in targets):
                raise ValueError('Block cut has missing active targets: ' + name)
            if 'MountingHoles' in name and targets != [body]:
                raise ValueError('Mounting hole must cut the steel block: ' + name)
    histories = body_histories(active)
    # Name presence alone cannot show that a cut belongs to the intended body.
    expected = {'Channel': body}
    for side in (-1, 1):
        end = prefix + f'block0_End{side} (appearance, approximate)'
        expected[f'EndChannel{side}'] = end
        for port in ('TopPort', 'SidePort'):
            expected[f'{port}{side} (appearance, approximate)'] = end
    for suffix, target in expected.items():
        name = prefix + 'block0_' + suffix
        if active[name]['params'].get('targets') != [target]:
            raise ValueError('Feature must cut its own body: ' + name)
    if part.kind == 'set':
        pattern = active.get(prefix + 'Blocks', {}).get('params', {})
        names = list(active)
        pattern_index = names.index(prefix + 'Blocks')
        if any(names.index(name) >= pattern_index
               for history in histories.values() for name in history):
            raise ValueError('Assembly pattern precedes completed block bodies')
        if pattern.get('count1') != 'block_count':
            raise ValueError('Assembly pattern does not use block_count')
        if pattern.get('spacing1') != 'block_step' or pattern.get('dir1') != [1, 0, 0]:
            raise ValueError('Assembly pattern must follow block_step along X')
        if pattern.get('features') != terminal_features(active):
            raise ValueError('Assembly pattern must select final body features only')
    return [{'block': n, 'topology': topology, 'features': seeds, 'body_histories': histories,
             'pattern_sources': terminal_features(active) if part.kind == 'set' else []}
            for n in range(1, part.n_blocks + 1)]


if __name__ == '__main__':
    for code in sys.argv[1:] or EXAMPLES:
        print(json.dumps({'code': code, 'evidence': 'static recipe inventory',
                          'blocks': inventory(code)}))
