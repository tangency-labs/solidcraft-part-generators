"""Turn the replies a checker measures into those of the mirror image of the part, or of a part with a feature on both sides.

A checker that only measures distances passes a mirrored part: every number is right. So each family has a test that hands its checker the
mirrored replies and names the row that must fail (docs/review.md, "Letters and features"; tests/test_mirror.py has the examples).

    mirrored(replies, 'y')                    left and right swapped, through y = 0
    mirrored(replies, 'x', middle(replies, 'x'))    the two ends swapped; the part stays where it is
    two_sided(faces, 'y', one_side)           the faces that one_side(face) picks, on the other side as well

The replies may be recorded ones, hand-made ones or those of tests/recipe_replies.py, whole or in part. They are copied, never changed.
A distance between two picked faces is the same on the mirror image and stays as it is: only a row that says on which side something
lies can tell the two apart.
"""
import copy

PLACES = ('centroid', 'origin', 'point', 'start', 'mid', 'end', 'center', 'axis_point')
WAYS = ('plane_normal', 'normal', 'axis', 'direction', 'delta')


def middle(replies, axis, body=None):
    """The middle of the measured bodies (or of one of them) along x, y or z."""
    i = 'xyz'.index(axis)
    boxes = [b['bbox'] for b in bodies(replies) if body in (None, b.get('name'))]
    return (min(b['min'][i] for b in boxes) + max(b['max'][i] for b in boxes)) / 2


def bodies(replies):
    if isinstance(replies, dict):
        return replies.get('bodies', [])
    return [b for reply in replies if isinstance(reply, (dict, list, tuple)) for b in bodies(reply)]


def mirrored(replies, axis, at=0.0):
    """A copy of the replies as the part's mirror image would give them, through the plane x, y or z = at."""
    i = 'xyz'.index(axis)

    def turn(value, key=None):
        if isinstance(value, dict):
            if set(value) == {'min', 'max'}:            # a box: the mirrored high side is the new low side
                low, high = turn(value['max'], 'point'), turn(value['min'], 'point')
                return {'min': [low[k] if k == i else v for k, v in enumerate(value['min'])],
                        'max': [high[k] if k == i else v for k, v in enumerate(value['max'])]}
            return {k: turn(v, k) for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            if len(value) == 3 and all(isinstance(v, (int, float)) for v in value) and key in PLACES + WAYS:
                return [(2 * at if key in PLACES else 0) - v if k == i else v for k, v in enumerate(value)]
            return type(value)(turn(v) for v in value)
        return copy.deepcopy(value)
    return turn(replies)


def two_sided(faces, axis, one_side, at=0.0):
    """The faces, and the mirror image of those that one_side(face) picks: a feature on both sides where the page shows one."""
    return copy.deepcopy(faces) + mirrored([f for f in faces if one_side(f)], axis, at)
