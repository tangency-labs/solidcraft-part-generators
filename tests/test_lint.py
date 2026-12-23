"""tools/lint on a temporary repository (no git: lint then reads every file). No SolidCraft needed. Forbidden strings are assembled
from parts so that this file itself passes tools/lint."""
import tempfile, unittest
from pathlib import Path
import toolrepo
from toolrepo import run_tool, write

HOME = "/ho" + "me/"
D = "vendors/t/s/g"
SOURCES = '''[[source]]
id = "S1"
url = "https://example.org/a.pdf"

[[source]]
id = "S2"
'''


class Lint(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        toolrepo.copy_tools(self.root, ["lint"], runtime=True)
        write(self.root, f"{D}/generator.toml", 'id = "t.s.g"\nname = "G"\nversion = "0.1.0"\n')
        write(self.root, "tools/holes-exempt.toml", 'exempt = ["t.s.g"]\n')
        write(self.root, f"{D}/sources.toml", SOURCES)
        write(self.root, f"{D}/codes.txt", "A-1\n")
        write(self.root, f"{D}/data/rows.csv", "key,source,page,status\na,S1,p.1,labelled\n")

    def lint(self):
        # Scratch repositories may live inside an ignored worktree directory.
        # Do not discover the enclosing repository when the fixture has no Git.
        r = run_tool(self.root, "lint", GIT_CEILING_DIRECTORIES=str(self.root.parent))
        return r.returncode, [l[len("LINT  "):] for l in r.stdout.splitlines() if l.startswith("LINT  ")]

    def has(self, problems, text):
        self.assertTrue(any(text in p for p in problems), (text, problems))

    def test_a_generator_needs_its_holes_counted(self):
        self.assertFalse([p for p in self.lint()[1] if "[[holes]]" in p])
        write(self.root, "tools/holes-exempt.toml", "exempt = []\n")
        code, ps = self.lint()
        self.assertEqual(code, 1)
        self.has(ps, "has no [[holes]]")

    def test_invalid_codes_need_inline_reasons(self):
        write(self.root, f"{D}/codes.txt",
              "# section reason does not replace an inline reason\n"
              "!A-1\n  !A-2  #   \n!A-3  # size not sold\n!A#4\n")
        code, ps = self.lint()
        self.assertEqual(code, 1)
        for line in (2, 3, 5):
            self.has(ps, f"codes.txt:{line}: invalid code needs a # comment")
        self.assertFalse([p for p in ps if "codes.txt:4:" in p], ps)

    def test_valid_comments_cannot_give_refusal_reasons(self):
        for reason in ("not sold", "unsupported size", "invalid length", "requires a longer rail",
                       "NO dimensions", "blocks do not fit", "length exceeds maximum"):
            with self.subTest(reason=reason):
                write(self.root, f"{D}/codes.txt", f"A-1  # {reason}\n")
                _, ps = self.lint()
                self.has(ps, "codes.txt:1: valid code comment contains refusal wording")

    def test_valid_codes_allow_notes_options_and_embedded_hashes(self):
        write(self.root, f"{D}/codes.txt",
              "# not sold: section heading\n\nA-1\nA-2 caps # aluminum, p.12\nA#4  # screw size\n")
        _, ps = self.lint()
        self.assertFalse([p for p in ps if "codes.txt:" in p], ps)

    def test_good_csv_row_raises_no_row_problem(self):
        _, ps = self.lint()
        self.assertFalse([p for p in ps if "rows.csv" in p], ps)

    def test_row_without_source_id(self):
        write(self.root, f"{D}/data/rows.csv", "key,source,page,status\na,,p.1,labelled\nb,see catalogue,p.2,labelled\n")
        code, ps = self.lint()
        self.assertEqual(code, 1)
        self.has(ps, f"{D}/data/rows.csv:2: no source id")
        self.has(ps, f"{D}/data/rows.csv:3: no source id")

    def test_row_without_page_or_status(self):
        write(self.root, f"{D}/data/rows.csv", "key,source,page,status\na,S1,,labelled\nb,S1,p.1,\nc,S1,p.1,labelled\n")
        _, ps = self.lint()
        self.has(ps, "rows.csv:2: page and status are required")
        self.has(ps, "rows.csv:3: page and status are required")
        self.assertFalse([p for p in ps if "rows.csv:4" in p])

    def test_unknown_source_id(self):
        write(self.root, f"{D}/data/rows.csv", "key,source,page,status\na,S9,p.1,labelled\nb,S1 S7,p.1,labelled\n")
        _, ps = self.lint()
        self.has(ps, "rows.csv:2: unknown source S9")
        self.has(ps, "rows.csv:3: unknown source S7")

    def test_several_ids_in_one_cell(self):
        write(self.root, f"{D}/data/rows.csv", "key,source,page,status\na,S1|S2,p.1,labelled\n")
        _, ps = self.lint()
        self.assertFalse([p for p in ps if "rows.csv" in p], ps)

    def test_cite_column_counts_as_the_source(self):
        write(self.root, f"{D}/data/rows.csv", "key,cite\na,S1\nb,\n")
        _, ps = self.lint()
        self.has(ps, "rows.csv:3: no source id")
        self.assertFalse([p for p in ps if "rows.csv:2" in p])

    def test_source_without_url(self):
        _, ps = self.lint()
        self.has(ps, "source S2 has no url")

    def test_dimension_rows_in_sources_toml(self):
        write(self.root, f"{D}/sources.toml", SOURCES + '''
[[dimension]]
id = "d1"
status = "labelled"

[[dimension]]
id = "d2"
status = "approximate"

[[dimension]]
id = "d3"
status = "labelled"
source = ["S1", "S5"]
''')
        _, ps = self.lint()
        self.has(ps, "row d1 cites no source but is labelled")
        self.assertFalse([p for p in ps if "row d2" in p])
        self.has(ps, "row d3 cites unknown source S5")

    def test_personal_path_in_any_file(self):
        write(self.root, "docs/notes.md", "built in " + HOME + "alice/work\n")
        code, ps = self.lint()
        self.assertEqual(code, 1)
        self.has(ps, "docs/notes.md: personal path or address")

    def test_personal_path_inside_a_csv_and_codes(self):
        write(self.root, f"{D}/codes.txt", "A-1  # " + HOME + "bob\n")
        _, ps = self.lint()
        self.has(ps, f"{D}/codes.txt: personal path or address")

    def test_vendor_cad_and_images(self):
        write(self.root, f"{D}/part.step", "x")
        write(self.root, f"{D}/logo.png", "x")
        write(self.root, f"{D}/icon.svg", '<svg><image href="a.png"/></svg>')
        write(self.root, f"{D}/shots/ok.png", "x")
        _, ps = self.lint()
        self.has(ps, "part.step: vendor CAD / geometry file")
        self.has(ps, "logo.png: image or document file outside")
        self.has(ps, "icon.svg: svg embeds a raster image")
        self.assertFalse([p for p in ps if "shots/ok.png" in p])

    def test_incomplete_generator_folder(self):
        _, ps = self.lint()
        for n in ("README.md", "PROVENANCE.md", "icon.svg", "preview.png"):
            self.has(ps, f"{D}: missing {n}")
        self.has(ps, f"{D}: missing checks/")
        self.has(ps, f"{D}: no design")

    def prefix_manifest(self, pattern, design="d", identifier="test-part", parameters=""):
        import json
        write(self.root, f"{D}/parametric/{design}/generator.toml",
              f'format = "solidcraft-generator/2"\nid = "{identifier}"\nmodel = "x.sc"\n'
              f'[[template]]\npattern = {json.dumps(pattern)}\n' + parameters)

    def test_prefix_errors_name_generator_and_each_template(self):
        self.prefix_manifest("AB{x: int 1..9}")
        path = self.root / D / "parametric/d/generator.toml"
        with path.open("a") as f:
            f.write('[[template]]\npattern = "[K:fixed]{x: int 1..9}"\n')
        self.prefix_manifest("{x: text 1..32}", design="other")
        code, problems = self.lint()
        self.assertEqual(code, 1)
        hits = [p for p in problems if "ordering-code prefixes" in p]
        self.assertEqual(len(hits), 2, problems)
        self.has(hits, "generator test-part template 2 '[K:fixed]{x: int 1..9}'")
        self.has(hits, "parametric/other/generator.toml")


    def test_large_choice_warns_without_prefix_error(self):
        import json
        self.prefix_manifest("{series}{x: int 1..9}", parameters=
                             '[parameters.series]\ntype = "choice"\nvalues = ' +
                             json.dumps([f"A{i}" for i in range(65)]) + "\n")
        result = run_tool(self.root, "lint", GIT_CEILING_DIRECTORIES=str(self.root.parent))
        self.assertIn("WARN  ", result.stdout)
        self.assertIn("65 values", result.stdout)
        self.assertNotIn("ordering-code prefixes", result.stdout)

    def test_missing_recipe(self):
        write(self.root, f"{D}/parametric/d/generator.toml", 'format = "solidcraft-generator/2"\nmodel = "x.sc"\n')
        _, ps = self.lint()
        self.has(ps, "no recipe x.recipe.json")

    def test_a_tracked_model_is_refused_but_an_untracked_one_is_not(self):
        write(self.root, f"{D}/parametric/d/generator.toml", 'format = "solidcraft-generator/2"\nmodel = "x.sc"\n')
        write(self.root, f"{D}/parametric/d/x.sc", "model")
        toolrepo.git(self.root, "init", "-q")
        toolrepo.git(self.root, "add", f"{D}/parametric/d/x.sc")
        _, ps = self.lint()
        self.has(ps, "x.sc: a model is never committed")
        toolrepo.git(self.root, "rm", "-q", "--cached", f"{D}/parametric/d/x.sc")
        _, ps = self.lint()
        self.assertFalse([p for p in ps if "a model is never committed" in p], ps)

    def test_recipe_shape(self):
        write(self.root, f"{D}/parametric/d/generator.toml", 'format = "solidcraft-generator/2"\nmodel = "x.sc"\n')
        write(self.root, f"{D}/parametric/d/x.recipe.json", '{"commands": []}')
        _, ps = self.lint()
        self.has(ps, "`commands` must be a non-empty list")
        write(self.root, f"{D}/parametric/d/x.recipe.json", '{"commands": [{"params": {}}]}')
        _, ps = self.lint()
        self.has(ps, "command 0: needs `command`")
        write(self.root, f"{D}/parametric/d/x.recipe.json", '{"commands": [{"command": "a", "params": {}}]}')
        _, ps = self.lint()
        self.assertFalse([p for p in ps if "recipe" in p], ps)

    def test_design_format_and_model_name(self):
        write(self.root, f"{D}/parametric/d/generator.toml", 'format = "old"\nmodel = "sub/x.sc"\n')
        _, ps = self.lint()
        self.has(ps, "format must be solidcraft-generator/2")
        self.has(ps, "model must be a .sc file name in the design folder")


if __name__ == "__main__":
    unittest.main()
