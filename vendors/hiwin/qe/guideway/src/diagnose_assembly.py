"""Report checker selection from a saved inspect.measure assembly reply.

Run as a module with CODE and a JSON reply file. This reads existing output;
it never inserts a model or infers features from catalog values.
"""
import argparse
import json
from dataclasses import replace
from .check import (assembly_components, inspected_faces, measured_cylinders,
                    rail_measurements, depth_commands)
from .guideway import parse


def report(code, measurement, face_replies=None):
    part = parse(code)
    if part.kind != 'assembly':
        raise ValueError('An assembly ordering code is required')
    selected = assembly_components(part, measurement)
    # Replies are keyed by the exact model.faces selector used by the checker.
    # Never use display names to associate a saved face payload with a body.
    face_replies = {} if face_replies is None else face_replies
    inspections = []
    for selector, body in selected:
        faces = inspected_faces(face_replies.get(selector))
        cylinders = measured_cylinders(faces)
        inspection = dict(selector=selector, faces_available=faces is not None,
                          cylindrical_walls=cylinders)
        if selector == 'Rail':
            rail = replace(part, kind='rail', code=selector)
            observed = {'bodies': [body]}
            inspection['measurements'] = rail_measurements(rail, observed, faces, inspection)
            inspection['depth_requests'] = depth_commands(rail, observed, faces)
        inspections.append(inspection)
    return {
        'code': part.code,
        'selection_valid': bool(selected),
        'bodies': [dict(display_name=body.get('name'), bbox=body.get('bbox'),
                        closed=body.get('closed'))
                   for body in measurement.get('bodies', [])],
        'selected': [dict(selector=selector, display_name=body.get('name'),
                          bbox=body['bbox']) for selector, body in selected],
        'inspections': inspections,
        'note': 'Feature faces require model.faces with each selected recipe selector; '
                'a saved bounds reply alone does not establish hole geometry.',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('code')
    parser.add_argument('reply', type=argparse.FileType('r'))
    parser.add_argument('--faces', type=argparse.FileType('r'),
                        help='JSON object mapping recipe selectors to model.faces replies')
    args = parser.parse_args()
    with args.reply as stream:
        measurement = json.load(stream)
    face_replies = None
    if args.faces:
        with args.faces as stream:
            face_replies = json.load(stream)
    print(json.dumps(report(args.code, measurement, face_replies), indent=2))


if __name__ == '__main__':
    main()
