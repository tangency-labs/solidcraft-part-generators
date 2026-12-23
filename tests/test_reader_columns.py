"""The Rhai reader reads number cells with num(table(...)) / tnum(...): a cell that is empty for one profile made SolidCraft fail with a bare
`no function to_float (())` on every 6 series code (the 3030 has no wrench hole distances), and the Python mirror never saw it. For every design,
every column the reader turns into a number must be present and numeric in every row of its table, unless the reader reads it only when a
guard column says so (GUARDED, mirrored from the reader)."""
import csv, glob, os, re, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# columns the reader reads only under a guard: column -> (guard column, the guard's value that means "read it")
GUARDED = {"wrench_h": ("wrench_modelled", "1"), "wrench_j": ("wrench_modelled", "1"), "wrench_k": ("wrench_modelled", "1"),
           "tap_depth": ("tap_thread", "*")}
# columns the reader tests for an empty cell itself before reading the number
OPTIONAL = {"void_r", "max_len_carbon", "below"}
# columns numbers are read from and the tables they live in, found in the reader by this test (others: params rows, checked separately)
PAT = [re.compile(r'tnum\(\s*"(\w+)"\s*,\s*\w+\s*,\s*"(\w+)"\s*\)'), re.compile(r'num\(\s*table\(\s*"(\w+)"\s*,\s*[^,]+,\s*"(\w+)"\s*\)\s*\)'),
       re.compile(r'parse_float\(\s*cell\(\s*"(\w+)"\s*,\s*[^,]+,\s*"(\w+)"\s*\)\s*\)')]
# readers that turn only the code's own text into numbers, never a table cell
CODE_NUMBERS_ONLY = {"vendors/misumi/mts/lead-screw/parametric/lead-screw"}

def reader_cells(src):
    return {m.groups() for p in PAT for m in p.finditer(src)}

def rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))

def isnum(v):
    try:
        float(v); return True
    except ValueError:
        return False

class ReaderColumns(unittest.TestCase):
    def test_the_finder_sees_the_known_cells(self):
        src = 'let a = tnum("sections", prof, "wrench_h"); let b = num(table("sections", prof, "tap_depth"));'
        self.assertEqual(reader_cells(src), {("sections", "wrench_h"), ("sections", "tap_depth")})

    def test_every_number_the_reader_reads_exists_in_every_row(self):
        n = 0
        for rhai in glob.glob(os.path.join(ROOT, "vendors", "**", "parametric", "*", "generator.rhai"), recursive=True):
            d = os.path.dirname(rhai)
            with open(rhai) as f:
                src_ = f.read()
            cells = reader_cells(src_)
            if not cells and "to_float" not in src_ and "parse_float" not in src_:
                continue                      # a lookup-only reader (it turns no cell into a number): nothing to check
            if "fn num(tbl, key, column) { parse_float(cell(" in src_:
                # The circular posts pick the size table by type (`sheet`), so the table is not a literal.
                for t, col in re.findall(r'\bnum\(\s*(sheet|"\w+")\s*,\s*[\w.]+\s*,\s*"(\w+)"\s*\)', src_):
                    names = ("sizes", "psizes") if t == "sheet" else (t.strip('"'),)
                    cells |= {(x, col) for x in names if os.path.exists(os.path.join(d, "tables", f"{x}.csv"))}
            if not cells and os.path.relpath(d, ROOT).replace(os.sep, "/") in CODE_NUMBERS_ONLY:
                continue
            self.assertTrue(cells, rhai)
            for tbl, col in sorted(cells):
                if tbl == "params":
                    continue
                for r in rows(os.path.join(d, "tables", f"{tbl}.csv")):
                    with self.subTest(design=os.path.basename(d), table=tbl, col=col, row=r.get("key")):
                        self.assertIn(col, r)
                        if col in OPTIONAL and not r[col]:
                            continue
                        # These guards belong to the extrusion sections table.
                        # Shaft-holder sizes read numeric tap_depth even for through holes.
                        if tbl == "sections" and col in GUARDED:
                            g, want = GUARDED[col]
                            if not (r[g] == want or (want == "*" and r[g])):
                                continue
                        self.assertTrue(isnum(r[col]), f"{col} is {r[col]!r}")
                        n += 1
        self.assertGreater(n, 10)

    def test_a_guarded_column_is_empty_exactly_where_its_guard_is_off(self):
        """The 3030 has no wrench distances because it models no wrench hole; a profile that models them must have all three."""
        for r in rows(os.path.join(ROOT, "vendors/misumi/hfs/extrusion/parametric/hfs-other-shapes/tables/sections.csv")):
            if r["wrench_modelled"] != "1":
                continue
            for c in ("wrench_h", "wrench_j", "wrench_k"):
                self.assertTrue(isnum(r[c]), (r["key"], c))

    def test_the_readers_name_the_missing_cell(self):
        for rhai in glob.glob(os.path.join(ROOT, "vendors", "**", "parametric", "*", "generator.rhai"), recursive=True):
            with open(rhai) as f:
                s = f.read()
            if not reader_cells(s) and "to_float" not in s and "parse_float" not in s:
                continue                          # lookup-only reader: it reads no number, so it has no number to miss
            self.assertIn("a table value the reader needs is missing", s)
            self.assertIn("has no value", s)

if __name__ == "__main__":
    unittest.main()
