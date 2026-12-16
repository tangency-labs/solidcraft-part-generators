"""Shared split-block recipe construction for standalone blocks and sets.

Only catalog lengths are exact; cap, seal, nipple and screw shapes are
appearance, approximate. XYZ is width, rail length, height.
"""
from copy import deepcopy


def accessories(body, center):
    def box(name, width, y, inset):
        return {'command': 'solid.box', 'params': {
            'name': name+' (appearance, approximate)', 'body_name': name,
            'length': f'block_width-{inset}', 'width': width,
            'height': 'assembly_height-bottom_height',
            'corner': [f'-block_width/2+({inset})/2', f'({center})+({y})', 'bottom_height']}}
    result = []
    for end, tag in ((-1, 'A'), (1, 'B')):
        cap = body+' cap'+tag
        seal = body+' seal'+tag
        y = '-seal_length/2+0.5' if end < 0 else 'steel_length/2'
        result.append(box(cap, '(seal_length-steel_length)/2-0.5', y, '0.2'))
        y = '-seal_length/2' if end < 0 else 'seal_length/2-0.5'
        result.append(box(seal, '0.5', y, '0.4'))
        # Small screw projections establish the parenthesized maximum on p.114.
        result.append({'command': 'solid.box', 'params': {
            'name': cap+' screw projection (appearance, approximate)',
            'length': '1', 'width': '(block_length-seal_length)/2+0.6', 'height': '1',
            'corner': ['3', f'({center})'+('-block_length/2' if end < 0 else '+seal_length/2-0.6'),
                       'assembly_height-2'], 'operation': 'join', 'targets': [cap]}})
    result.append({'command': 'solid.cylinder', 'params': {
        'name': body+' nipple (appearance, approximate)', 'body_name': body+' nipple',
        'diameter': '2', 'height': 'grease_projection', 'axis': 'Y',
        'base': ['0', f'({center})-seal_length/2-grease_projection', 'assembly_height-end_height']}})
    return result


def split(commands, lengths):
    """Upgrade an unsplit recipe using the same accessory commands everywhere."""
    commands = deepcopy(commands)
    additions = []
    current = None
    for command in commands:
        p = command['params']
        if command['command'] == 'solid.box' and p.get('body_name', '').startswith('Block'):
            current = p['body_name']
            old = p['corner'][1]
            center = old.replace('-block_length/2', '0')
            p['width'] = 'steel_length'
            p['corner'][1] = f'({center})-steel_length/2'
            additions.extend(accessories(current, center))
        if command['command'] == 'config.row':
            v = p['values']; model, protection = p['name'].split(':')
            v['param:seal_length'], v['param:grease_projection'] = lengths[model, protection]
        if command['command'] == 'config.configure':
            p['params'].extend(['seal_length', 'grease_projection'])
    declarations = [{'command': 'parameters.add', 'params': {
        'name': name, 'expression': value, 'unit': 'mm',
        'comment': 'Printed length, pp.114,116-118.'}}
        for name, value in [('seal_length', '56.8'), ('grease_projection', '5.7')]]
    # Accessories precede cuts so clearance and cap pockets operate on them.
    index = next(i for i,c in enumerate(commands) if c['command'].startswith('solid.'))
    commands[index:index] = additions
    for c in commands:
        p = c['params']
        if c['command'] == 'solid.cylinder' and any(k in p.get('name','') for k in ('TopPort','SideScrew','EndPort')):
            name = p['name']; base = name.split('_')[0] if name.startswith('Block') else 'Block'
            end = -1 if ('Port-1' in name or 'Screw-1' in name) else 1
            p['targets'] = [base+' cap'+('A' if end < 0 else 'B')]
            if 'SideScrew' in name:
                p['base'][0] = p['base'][0].replace('-block_width/2','-block_width/2+0.1').replace('block_width/2-0.8','block_width/2-0.9')
            if 'EndPort' in name:
                p['base'][1] = p['base'][1].replace('block_length/2','seal_length/2-0.5')
                if end < 0:
                    p['base'][1] = p['base'][1].replace('-seal_length/2-0.5', '-seal_length/2+0.5')
    # Repeated rail bores use a feature pattern to keep sets within package limits.
    if any(c['command'] == 'solid.cylinder' and c['params'].get('name') == 'Bore0' for c in commands):
        def rail_feature(name):
            return name.startswith(('Bore', 'Counterbore'))
        filtered = []
        for c in commands:
            p = c['params']
            name = p.get('name', '')
            if c['command'] == 'solid.cylinder' and rail_feature(name) and name not in ('Bore0', 'Counterbore0'):
                continue
            if c['command'] == 'timeline.suppress' and rail_feature(p.get('feature', '')):
                continue
            if c['command'] == 'config.configure':
                p['features'] = [n for n in p['features'] if not rail_feature(n)]
            if c['command'] == 'config.rule':
                p['rules'] = [r for r in p['rules'] if not rail_feature(r['effect']['feature'])]
            filtered.append(c)
            if c['command'] == 'solid.cylinder' and name == 'Counterbore0':
                filtered.append({'command': 'solid.pattern.rectangular', 'params': {
                    'name': 'Rail mounting stations', 'features': ['Bore0', 'Counterbore0'],
                    'dir1': [0, 1, 0], 'count1': 'intervals+1', 'spacing1': 'pitch'}})
        commands = filtered
    return declarations+commands
