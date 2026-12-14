"""Report checker selection from a saved inspect.measure assembly reply.

Run as a module with CODE and a JSON reply file. This reads existing output;
it never inserts a model or infers features from catalog values.
"""
import argparse
import json
from .check import assembly_components
from .guideway import parse


def report(code, measurement):
    part = parse(code)
    if part.kind != 'assembly':
        raise ValueError('An assembly ordering code is required')
    selected = assembly_components(part, measurement)
    return {
        'code': part.code,
        'selection_valid': bool(selected),
        'bodies': [dict(display_name=body.get('name'), bbox=body.get('bbox'),
                        closed=body.get('closed'))
                   for body in measurement.get('bodies', [])],
        'selected': [dict(selector=selector, display_name=body.get('name'),
                          bbox=body['bbox']) for selector, body in selected],
        'note': 'Feature faces require model.faces with each selected recipe selector; '
                'a saved bounds reply alone does not establish hole geometry.',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('code')
    parser.add_argument('reply', type=argparse.FileType('r'))
    args = parser.parse_args()
    with args.reply as stream:
        measurement = json.load(stream)
    print(json.dumps(report(args.code, measurement), indent=2))


if __name__ == '__main__':
    main()
