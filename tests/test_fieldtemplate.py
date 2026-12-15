"""Public ordering-code parsing, printing and package loading."""
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from runtime.fieldtemplate import Template, TemplateError, TemplateSet, Refusal, default_no_match, load, prefixes


class Prefixes(unittest.TestCase):
    def test_repository_patterns(self):
        cases = [
            ("MGN{size}{tail: rest}", {"size": [7, 9, 12, 15]}, ["MGN7", "MGN9", "MGN12", "MGN15"]),
            ("{series}{ordering_code: text 1..32}", {"series": ["QH", "HGR"]}, ["QH", "HGR"]),
            ("[K:fixed]{x: int 1..9}", {}, []),
            ("{kind: C=standard, H=heavy}{x: int 1..9}", {}, ["C", "H"]),
            (r"a-b_c /d.e\-{n: int 1..9}", {}, ["ABCDE"]),
            ("AB[K:fixed]{x: int 1..9}", {}, ["AB"]),
            ("{x: text 1..32}ABC", {}, []),
            ("{x: int 1..9}ABC", {}, []),
            ("{x: decimal 1..9}ABC", {}, []),
            ("{a: A|B}{b: C|D}", {}, ["A", "B"]),
            ("", {}, []),
            ("{a}", {"a": []}, []),
            ("{a}", {"a": ["-"]}, ["-"]),
            # as SolidCraft: separators drop out of the literal, a choice value is only upper-cased
            ("pack-{a}", {"a": ["hntt-6", "HNTA6"]}, ["PACKHNTT-6", "PACKHNTA6"]),
            ("{part_type}[-{m: int 1..9}]", {"part_type": ["PACK-HNTT6"]}, ["PACK-HNTT6"]),
            ("mgn{size}{tail: rest}", {"size": [7]}, ["MGN7"]),
        ]
        for pattern, choices, expected in cases:
            with self.subTest(pattern=pattern):
                self.assertEqual(prefixes(Template.parse(pattern, choices)), expected)

    def test_limit_and_warning_count(self):
        for count in (64, 65):
            template = Template.parse("P{x}", {"x": list(range(count))})
            if count == 65:
                with self.assertWarnsRegex(UserWarning, "65 values"):
                    result = prefixes(template)
            else:
                import warnings
                with warnings.catch_warnings(record=True) as notices:
                    result = prefixes(template)
                self.assertEqual(notices, [])
            self.assertEqual(result, [f"P{i}" for i in range(64)])


class Templates(unittest.TestCase):

    def test_empty(self):
        template = Template.parse("")
        self.assertEqual(template.match(""), {})
        self.assertIsNone(template.match("A"))
        self.assertEqual(template.print({}), "")

    def test_choices_flags_and_canonical_print(self):
        template = Template.parse("P{size: int 1..99}{kind: C|CH}[E:special]")
        self.assertEqual(template.match("p 12 ch"), {"size": 12, "kind": "CH", "special": False})
        self.assertEqual(template.match("P12CHE"), {"size": 12, "kind": "CH", "special": True})
        self.assertEqual(template.print({"size": 12, "kind": "CH", "special": True}), "P12CHE")
        for code in ("P012C", "P0C", "P100C", "P12Q", "P--12C", "-P12C", "P12C-"):
            with self.subTest(code=code):
                self.assertIsNone(template.match(code))

    def test_backtracking(self):
        template = Template.parse("{a: int 1..99}{b: int 1..9}")
        self.assertEqual(template.match("123"), {"a": 12, "b": 3})

    def test_required_separator(self):
        template = Template.parse(r"P{a: int 1..9}\-{b: int 1..9}")
        self.assertEqual(template.match("P2-3"), {"a": 2, "b": 3})
        self.assertIsNone(template.match("P23"))
        self.assertEqual(template.print({"a": 2, "b": 3}), "P2-3")

    def test_map_and_declared_choices(self):
        template = Template.parse("{kind: C=standard, H=heavy}{finish}",
                                  choices={"finish": ["S", "SS"]})
        self.assertEqual(template.match("hss"),
                         {"kind": "heavy", "kind_code": "H", "finish": "SS"})
        self.assertEqual(template.print({"kind": "standard", "finish": "S"}), "CS")

    def test_declared_parameters_and_defaults(self):
        template = Template.parse("P[{n}]", parameters={
            "n": {"type": "int", "min": 1, "max": 5, "step": 2, "default": 3}})
        self.assertEqual(template.match("P"), {"n": 3})
        self.assertEqual(template.match("P5"), {"n": 5})
        self.assertIsNone(template.match("P2"))

    def test_decimal_range_step_and_precision(self):
        template = Template.parse("D{n: decimal 0..2 step 0.25 digits 2}")
        self.assertEqual(template.match("D1.25"), {"n": 1.25})
        self.assertEqual(template.print({"n": 1.5}), "D1.5")
        for code in ("D", "D.5", "D1.", "D1.2.5", "D2.25", "D1.10", "D1.250"):
            with self.subTest(code=code):
                self.assertIsNone(template.match(code))

    def test_text_preserves_case_and_checks_escape(self):
        template = Template.parse("T{name}", parameters={
            "name": {"type": "text", "min": 1, "max": 5, "escape": "[A-Za-z0-9-]+"}})
        self.assertEqual(template.match("TAb-2"), {"name": "Ab-2"})
        self.assertEqual(template.print({"name": "Ab-2"}), "TAb-2")
        self.assertIsNone(template.match("T!"))
        with self.assertRaisesRegex(ValueError, "field name: text contains a character outside its escape class"):
            template.print({"name": "!"})

    def test_bag_keeps_order_repeats_and_unknown_tokens(self):
        template = Template.parse("P{opts: bag(M:num, F:int, LKC)}")
        self.assertEqual(template.match("P"), {"opts": []})
        self.assertEqual(template.match("P-F2-M3.5-F4-LKC-X9"),
                         {"opts": [["F", "2"], ["M", "3.5"], ["F", "4"],
                                   ["LKC", None], ["?", "X9"]]})
        self.assertEqual(template.print({"opts": [["F", "2"], ["?", "X9"]]}), "P-F2-X9")
        self.assertIsNone(template.match("P-"))

    def test_rest_keeps_raw_text(self):
        template = Template.parse("P{tail: rest}")
        self.assertEqual(template.match('P-"quoted"'), {"tail": '-"quoted"'})
        self.assertIsNone(template.match("P"))

    def test_print_diagnostics(self):
        template = Template.parse("{n: int 1..9}{c: A|B}")
        for params, message in [
            ({}, "field n: no value"),
            ({"n": True}, "field n: True is outside 1..9"),
            ({"n": 10}, "field n: 10 is outside 1..9"),
            ({"n": 2, "c": "Z"}, "field c: 'Z' is not one of ['A', 'B']")]:
            with self.subTest(params=params):
                with self.assertRaises(ValueError) as caught:
                    template.print(params)
                self.assertEqual(str(caught.exception), message)

    def test_parse_diagnostics(self):
        for pattern, message in [
            ("]", "unmatched ]"), ("[A", "unclosed ["),
            ("{n}", "field {n} has no spec and no choice list"),
            ("{n: int}", "a number field needs a range"),
            ("{o: bag(M:float)}", "bag option 'M': argument must be int or num"),
            ("A" * 257, "template longer than 256 characters"),
            ("{x:A}" * 33, "more than 32 fields")]:
            with self.subTest(pattern=pattern):
                with self.assertRaises(TemplateError) as caught:
                    Template.parse(pattern)
                self.assertEqual(str(caught.exception), message)

    def test_code_limit_and_refusal_attributes(self):
        with self.assertRaises(Refusal) as caught:
            Template.parse("A").match("A" * 129)
        self.assertEqual(caught.exception.kind, "invalid")
        self.assertEqual(caught.exception.message, "code longer than 128 characters")

    def test_template_set_order_and_print_fallback(self):
        templates = TemplateSet([Template.parse("A{x: int 1..9}"),
                                 Template.parse("B{y: C|D}")])
        self.assertEqual(templates.match("BC"), (1, {"y": "C"}))
        self.assertIsNone(templates.match(""))
        self.assertEqual(templates.print({"y": "D"}), "BD")
        self.assertEqual(templates.print({"x": 2}, index=0), "A2")

    def test_default_diagnostic(self):
        self.assertEqual(default_no_match("  A 2  ", "Widget"),
                         "`A 2` is not a Widget ordering code")
        self.assertEqual(default_no_match("A--2", "Widget"),
                         "`A--2` is not a Widget ordering code: unexpected '-' at character 3")


class PackageLoading(unittest.TestCase):
    def test_load_parameters_and_reject_template_escape(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "generator.toml"
            path.write_text('name = "Widget"\n[[template]]\npattern = "P{kind}"\n'
                            '[parameters.kind]\ntype = "choice"\nvalues = ["A", "B"]\n')
            templates = load(directory)
            self.assertEqual(templates.name, "Widget")
            self.assertEqual(templates.match("pb"), (0, {"kind": "B"}))
            self.assertEqual(templates.print({"kind": "A"}), "PA")
            path.write_text('[[template]]\npattern = "P"\nescape = "[A-Z]+"\n')
            with self.assertRaisesRegex(TemplateError, "escape belongs on a text parameter, not a template"):
                load(directory)


if __name__ == "__main__":
    unittest.main()
