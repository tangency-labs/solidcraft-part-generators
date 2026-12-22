"""Fixed-seed properties for every repository design, without building geometry."""
from pathlib import Path
import random
import string
import time
import unittest

from runtime import fieldtemplate as ft

ROOT = Path(__file__).resolve().parent.parent
SEED = 20261215
SAMPLES = 16
CPU_PER_TEMPLATE = 0.6     # seconds on average; a fixed total would fail with every added family (0.18 on GitHub, 2026-12-22)


def parameters(template, rng, sample):
    """Generate only code fields; derived geometry parameters are not encoded."""
    def value(field):
        if field.kind == 'choice':
            return field.values[sample % len(field.values)]
        if field.kind == 'map':
            return list(field.map.values())[sample % len(field.map)]
        if field.kind in ('int', 'decimal'):
            definition = template.parameters.get(field.name, {})
            lo = max(field.lo, definition.get('min', field.lo))
            hi = min(field.hi, definition.get('max', field.hi))
            step = definition.get('step', field.step) or (1 if field.kind == 'int' else 10 ** -field.digits)
            count = round((hi - lo) / step)
            index = (0, count, rng.randint(0, count))[sample % 3]
            result = lo + index * step
            return int(result) if field.kind == 'int' else round(result, field.digits)
        if field.kind == 'text':
            # Escape classes extend the native alphanumeric alphabet. Use the
            # declared class when present, including its boundary lengths.
            alphabet = sorted((field.cls or set()) | set(string.ascii_letters + string.digits))
            length = (field.lo, field.hi, rng.randint(field.lo, field.hi))[sample % 3]
            return ''.join(rng.choice(alphabet) for _ in range(length))
        raise AssertionError(f'Add a sampler for {field.kind}')

    def visit(nodes):
        result = {}
        for node in nodes:
            if node[0] == 'field':
                result[node[1].name] = value(node[1])
            elif node[0] == 'opt':
                if sample % 4 != 0:
                    if node[2]:
                        result[node[2]] = True
                    result.update(visit(node[1]))
                    continue
                if node[2]:
                    result[node[2]] = False
                for child in template._walk(node[1]):
                    if child[0] == 'opt' and child[2]:
                        result[child[2]] = False
                    elif child[0] == 'field':
                        definition = template.parameters.get(child[1].name, {})
                        if 'default' in definition:
                            result[child[1].name] = definition['default']
        return result
    return visit(template.nodes)


def mutations(code, rng):
    yield code.lower()
    yield code.swapcase()
    for index, character in enumerate(code):
        replacement = rng.choice(string.ascii_letters + string.digits + '-_/. !')
        if replacement == character:
            replacement = '!'
        yield code[:index] + replacement + code[index + 1:]
        if character in ft.SEPARATORS:
            yield code[:index] + code[index + 1:]
            yield code[:index] + character + code[index:]


class RepositoryTemplateProperties(unittest.TestCase):
    def test_round_trips_and_mutations(self):
        started = time.process_time()
        checked = 0
        rng = random.Random(SEED)
        manifests = sorted(ROOT.glob('vendors/*/*/*/parametric/*/generator.toml'))
        self.assertTrue(manifests, 'No design templates discovered')
        for manifest in manifests:
            templates = ft.load(manifest.parent)
            self.assertTrue(templates.templates)
            for index, template in enumerate(templates.templates):
                checked += 1
                successful = 0
                for sample in range(SAMPLES):
                    wanted = parameters(template, rng, sample)
                    with self.subTest(design=str(manifest.relative_to(ROOT)), template=index,
                                      sample=sample, parameters=wanted):
                        try:
                            code = template.print(wanted)
                        except ValueError:
                            # Rust rejects unrepresentable field combinations too.
                            raw = template._print(wanted)
                            read = template.match(raw)
                            self.assertTrue(read is None or read != wanted, repr(raw))
                            continue
                        successful += 1
                        steps = [0]
                        self.assertEqual(template.match(code, steps), wanted, repr(code))
                        self.assertLessEqual(steps[0], ft.MAX_STEPS)
                        for changed in sorted(set(mutations(code, rng))):
                            steps = [0]
                            try:
                                read = template.match(changed, steps)
                            except ft.Refusal as refusal:
                                self.assertEqual(refusal.kind, 'invalid')
                                # The guard increments once before refusing.
                                self.assertLessEqual(steps[0], ft.MAX_STEPS + 1)
                                continue
                            self.assertLessEqual(steps[0], ft.MAX_STEPS, repr(changed))
                            if read is not None:
                                try:
                                    canonical = template.print(read)
                                except ValueError:
                                    # A match may use separators to disambiguate fields
                                    # which cannot be represented by canonical printing.
                                    raw = template._print(read)
                                    self.assertTrue(template.match(raw) != read or
                                                    template._print(template.match(raw)) != raw)
                                    continue
                                self.assertEqual(template.match(canonical), read,
                                                 (changed, canonical))
                                self.assertEqual(template.print(template.match(canonical)), canonical)
                self.assertGreater(successful, 0, template.pattern)
        self.assertLess(time.process_time() - started, CPU_PER_TEMPLATE * checked,
                        f'The property test must stay cheap ({CPU_PER_TEMPLATE} s of CPU time per template)')

    def test_unrepresentable_fields_refuse_printing(self):
        cases = [
            (ft.Template.parse('QH{x}', parameters={
                'x': {'type': 'text', 'min': 1, 'max': 64, 'escape': '[+/]'}}),
             {'x': '/'}),
            (ft.Template.parse('M{n: int 1..999}{tail: text 1..8}'),
             {'n': 1, 'tail': '0A'}),
        ]
        for template, fields in cases:
            with self.subTest(pattern=template.pattern, fields=fields):
                with self.assertRaisesRegex(ValueError, 'printed code'):
                    template.print(fields)

    def test_exhausted_matching_budget_is_a_clean_refusal(self):
        template = ft.Template.parse('P{n: int 1..9}')
        steps = [ft.MAX_STEPS]
        with self.assertRaises(ft.Refusal):
            template.match('P1', steps)
        self.assertEqual(steps[0], ft.MAX_STEPS + 1)
