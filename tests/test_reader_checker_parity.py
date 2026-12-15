"""Every checker-accepted sample must reach a design's Rhai reader.

Templates are a routing gate, not full catalog validation: matching a template
need not imply checker acceptance. This test does not execute the Rhai reader
or prove geometry. Both valid and !invalid codes.txt entries exercise the gate.
"""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from runtime import fieldtemplate, model, registry


# (generator id, code, sorted option names) -> one-line reason.
# No known differences. Keep exceptions specific to a sample, and fail when an
# exception stops reproducing so future fixes cannot leave stale exemptions.
EXPECTED_DIFFERENCES = {}


class ReaderCheckerParity(unittest.TestCase):
    def test_every_checker_accepted_code_matches_a_design_template(self):
        generators = registry.generators()
        self.assertTrue(generators, "no generators discovered")
        differences = set()
        for generator in generators:
            templates = [fieldtemplate.load(path) for path in model.package_dirs(generator)]
            codes = generator.codes()
            with self.subTest(generator=generator.id):
                self.assertTrue(codes, "no codes.txt samples")
            for sample in codes:
                key = (generator.id, sample.code, tuple(sorted(sample.opts)))
                with self.subTest(generator=generator.id, code=sample.code,
                                  options=sample.opts, valid=sample.valid):
                    # Only a ValueError is a checker refusal. Broken imports,
                    # missing tables and other checker errors must fail the test.
                    try:
                        generator.parse(sample.code, **sample.opts)
                    except ValueError:
                        accepted = False
                    else:
                        accepted = True
                    matched = any(t.match(sample.code) is not None for t in templates)
                    if accepted and not matched:
                        differences.add(key)
                        self.assertIn(key, EXPECTED_DIFFERENCES,
                                      "checker accepts a code no design template matches")
        self.assertEqual(set(EXPECTED_DIFFERENCES), differences,
                         "remove stale expected differences")
        for reason in EXPECTED_DIFFERENCES.values():
            self.assertTrue(reason.strip(), "expected differences need a reason")


if __name__ == "__main__":
    unittest.main()
