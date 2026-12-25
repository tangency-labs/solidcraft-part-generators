"""The Rhai reader reads number cells with num(table(...)) / tnum(...): a cell that is empty for one profile made SolidCraft fail with a bare
`no function to_float (())` on every 6 series code (the 3030 has no wrench hole distances), and the Python mirror never saw it. For every design,
every column the reader turns into a number must be present and numeric in every row of its table, unless the reader reads it only when a
guard column says so (GUARDED, mirrored from the reader)."""
import csv, glob, os, re, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# columns the reader reads only under a guard: column -> (guard column, the guard's value that means "read it")
GUARDED = {("sections", "wrench_h"): ("wrench_modelled", "1"), ("sections", "wrench_j"): ("wrench_modelled", "1"),
           ("sections", "wrench_k"): ("wrench_modelled", "1"), ("sections", "tap_depth"): ("tap_thread", "*"),
           ("plates", "height"): ("top_from", ""),
           # panel profiles: only the slide spacer is sold in one fixed length
           ("profiles", "length_fixed"): ("length_fixed", "*"),
           # CG and QR blocks: a flange block has T1 (and C1 where the hole pitches differ), a square one a tap depth
           ("blocks", "T1"): ("T1", "*"), ("blocks", "C1"): ("C1", "*"), ("blocks", "tap_depth"): ("T1", "")}
# columns the reader tests for an empty cell itself before reading the number
OPTIONAL = {"void_r", "max_len_carbon", "below"}
# columns of a nut size table that only one form of code reads
NUT_COLUMNS = {"L_min", "L_max", "H"}
# readers that call parse_float only on the code's own text and have no cell() helper: excused while they turn no table cell into a number
CODE_TEXT_ONLY = ("vendors/misumi/hdh/bearing-unit/", "vendors/misumi/piss/pipe/", "vendors/misumi/srbn/disk-spring/", "vendors/misumi/sswa/washer/")
# columns numbers are read from and the tables they live in, found in the reader by this test (others: params rows, checked separately)
PAT = [re.compile(r'tnum\(\s*"(\w+)"\s*,\s*\w+\s*,\s*"(\w+)"\s*\)'), re.compile(r'num\(\s*table\(\s*"(\w+)"\s*,\s*[^,]+,\s*"(\w+)"\s*\)\s*\)'),
       re.compile(r'parse_float\(\s*cell\(\s*"(\w+)"\s*,\s*[^,]+,\s*"(\w+)"\s*\)\s*\)'),
       re.compile(r'(?<![\w.])cell\(\s*"(\w+)"\s*,\s*[^,()]+,\s*"(\w+)"\s*\)\s*\.to_float\(\)'),
       # tenths(table, row, column) is tnum in tenths of a millimeter (the stepped and grinding spacers).
       re.compile(r'(?<![\w.])tenths\(\s*"(\w+)"\s*,\s*\w+\s*,\s*"(\w+)"\s*\)')]

def reader_cells(src):
    return {m.groups() for p in PAT for m in p.finditer(src)}

def table_numbers(src):
    """True when a parse_float / to_float argument is a table cell, directly or through a `let`."""
    named = set(re.findall(r"\blet (\w+) = [^;]*\b(?:table|cell)\(", src))
    args = re.findall(r"parse_float\(((?:[^()]|\((?:[^()]|\([^()]*\))*\))*)\)", src) + re.findall(r"([\w.\[\]]+(?:\([^()]*\))?)\.to_float\(\)", src)
    return any(re.search(r"\b(?:table|cell)\(", a) or set(re.findall(r"(?<![\w.\"])\w+", a)) & named for a in args)

def needs_messages(path, src):
    """Whether a reader must name a missing cell. table_numbers cannot follow a cell through a helper or a map (the lead screws compute with
    cell() values), so any number conversion asks for the messages unless the reader is listed as CODE_TEXT_ONLY."""
    if reader_cells(src) or table_numbers(src):
        return True
    if any(p in path.replace(os.sep, "/") for p in CODE_TEXT_ONLY):
        return False
    return "to_float" in src or "parse_float" in src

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

    def test_a_cell_computed_with_out_of_sight_still_asks_for_the_messages(self):
        path = "vendors/misumi/mts/lead-screw/parametric/lead-screw/generator.rhai"
        with open(os.path.join(ROOT, path)) as f:
            src = f.read().replace("a table value the reader needs is missing", "")
        self.assertTrue(needs_messages(path, src))
        hdh = "vendors/misumi/hdh/bearing-unit/parametric/pilot/generator.rhai"
        self.assertFalse(needs_messages(hdh, "let size = parse_float(d);"))
        self.assertTrue(needs_messages(hdh, 'let e = parse_float(table("types", typ, "e"));'))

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
            if not cells and not table_numbers(src_):
                continue                      # every number the reader turns comes from the code's own text
            self.assertTrue(cells, rhai)
            for tbl, col in sorted(cells):
                if tbl == "params":
                    continue
                for r in rows(os.path.join(d, "tables", f"{tbl}.csv")):
                    with self.subTest(design=os.path.basename(d), table=tbl, col=col, row=r.get("key")):
                        self.assertIn(col, r)
                        if col in OPTIONAL and not r[col]:
                            continue
                        if (tbl, col) in GUARDED:
                            g, want = GUARDED[(tbl, col)]
                            if not (r.get(g, "") == want or (want == "*" and r.get(g))):
                                continue
                        if "/sntrc/nut/" in d.replace(os.sep, "/") and col in NUT_COLUMNS and not r[col]:
                            continue          # test_a_nut_size_has_the_length_its_form_reads holds these exactly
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

    def test_a_nut_size_has_the_length_its_form_reads(self):
        for design in glob.glob(os.path.join(ROOT, "vendors/misumi/sntrc/nut/parametric/*")):
            forms = {r["key"]: r["form"] for r in rows(os.path.join(design, "tables/lists.csv"))}
            for r in rows(os.path.join(design, "tables/sizes.csv")):
                typ = max((t for t in forms if r["key"].startswith(t)), key=len)
                if forms[typ] == "<M>-<L>":
                    self.assertTrue(isnum(r["L_min"]) and isnum(r["L_max"]), (design, r["key"]))
                elif design.endswith("tall-nut") and forms[typ] != "<M>-<D>-<T>":
                    self.assertTrue(isnum(r["H"]), (design, r["key"]))

    def test_the_readers_name_the_missing_cell(self):
        for rhai in glob.glob(os.path.join(ROOT, "vendors", "**", "parametric", "*", "generator.rhai"), recursive=True):
            with open(rhai) as f:
                s = f.read()
            if not needs_messages(rhai, s):
                continue                          # lookup-only reader: it reads no number, so it has no number to miss
            self.assertIn("a table value the reader needs is missing", s)
            self.assertIn("has no value", s)

if __name__ == "__main__":
    unittest.main()
