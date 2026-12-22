"""Hand-built PDF operations interpreted without a PDF library."""
import importlib.util
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch

reader = ModuleType("pypdf")
generic = ModuleType("pypdf.generic")
reader.PdfReader = Mock()
generic.ContentStream = Mock(side_effect=lambda content, rd: SimpleNamespace(operations=content))
spec = importlib.util.spec_from_file_location("isolated_pdfvec", Path(__file__).resolve().parents[1] / "runtime/proof/pdfvec.py")
pdfvec = importlib.util.module_from_spec(spec)
with patch.dict(sys.modules, {"pypdf": None}):          # the module itself loads without the library
    spec.loader.exec_module(pdfvec)


class Object(dict):
    def get_object(self):
        return self


class Page(Object):
    mediabox = SimpleNamespace(height=100, left=10, bottom=20)

    def get_contents(self):
        return self["content"]


def ops(*commands):
    return [(list(args), op.encode()) for op, *args in commands]


class Paths(unittest.TestCase):
    def paths(self, content, resources=None):
        page = Page(content=content)
        if resources is not None:
            page["/Resources"] = resources
        reader.PdfReader.return_value = SimpleNamespace(pages=[None, page])
        with patch.dict(sys.modules, {"pypdf": reader, "pypdf.generic": generic}):
            result = pdfvec.page_paths("drawing.pdf", 1)
        reader.PdfReader.assert_called_with("drawing.pdf")
        return result

    def test_a_path_wholly_outside_the_active_clip_is_not_read(self):
        """5050 and 100100 of MISUMI p.2-579: the page keeps a copy of the outline under a clipping path, so it is never drawn; read as an outline it
        skewed the drawing's centre and scale (max 4.57 and 8.9 mm to ours). A path with any part inside the clip is kept; Q restores the clip."""
        result = self.paths(ops(("q",), ("re", 10, 20, 50, 50), ("W",), ("n",),
                                ("m", 20, 30), ("l", 30, 40), ("S",),           # inside: drawn
                                ("m", 20, 30), ("l", 90, 40), ("S",),           # crosses the edge: partly drawn, kept
                                ("m", 80, 80), ("l", 90, 90), ("S",),           # outside: hidden
                                ("Q",), ("m", 80, 80), ("l", 90, 90), ("S",)))  # no clip any more: drawn
        self.assertEqual([p["items"][0][1][0] for p in result], [10, 10, 70])

    def test_coordinates_colours_width_and_state(self):
        result = self.paths(ops(("Q",), ("q",), ("cm", 2, 0, 0, 2, 10, 20),
                                ("w", 3), ("RG", 1, 0.5, 0), ("g", 0.25),
                                ("m", 0, 0), ("l", 4, 5), ("S",), ("Q",),
                                ("m", 10, 20), ("l", 11, 21), ("S",)))
        self.assertEqual(result, [
            {"op": "stroke", "width": 6, "stroke": (1, 0.5, 0), "fill": (0.25,) * 3,
             "items": [("l", (0, 100), (8, 90))]},
            {"op": "stroke", "width": 1, "stroke": (0, 0, 0), "fill": (0, 0, 0),
             "items": [("l", (0, 100), (1, 99))]}])

    def test_curves_and_close(self):
        result = self.paths(ops(("m", 10, 20), ("c", 11, 21, 12, 22, 13, 23),
                                ("v", 14, 24, 15, 25), ("y", 16, 26, 17, 27), ("s",)))
        self.assertEqual(result[0]["items"], [
            ("c", (0, 100), (1, 99), (2, 98), (3, 97)),
            ("c", (3, 97), (3, 97), (4, 96), (5, 95)),
            ("c", (5, 95), (6, 94), (7, 93), (7, 93)),
            ("l", (7, 93), (0, 100))])

    def test_paint_operators_and_discard(self):
        for op, kind in [("S", "stroke"), ("s", "stroke"), ("f", "fill"), ("F", "fill"),
                         ("f*", "fill"), ("B", "fillstroke"), ("B*", "fillstroke"),
                         ("b", "fillstroke"), ("b*", "fillstroke")]:
            with self.subTest(op=op):
                result = self.paths(ops(("S",), ("m", 10, 20), ("l", 11, 21), ("n",),
                                        ("re", 10, 20, 2, 3), ("h",), (op,), ("S",)))
                self.assertEqual(len(result), 1)
                self.assertEqual(result[0]["op"], kind)
                self.assertEqual(result[0]["items"], [
                    ("l", (0, 100), (2, 100)), ("l", (2, 100), (2, 97)),
                    ("l", (2, 97), (0, 97)), ("l", (0, 97), (0, 100))])

    def test_colour_conversion(self):
        for op, args, expected in [("G", [0.4], (0.4,) * 3),
                                    ("K", [0, 0.5, 1, 0.2], (0.8, 0.4, 0)),
                                    ("RG", [1, 0, 0.5], (1, 0, 0.5)),
                                    ("SCN", ["/Pattern"], (0, 0, 0))]:
            self.assertEqual(pdfvec._rgb(op, args), expected)
        result = self.paths(ops(("SCN", "/ignored", 0.5), ("sc", 1, 0, 0),
                                ("m", 10, 20), ("l", 12, 22), ("B",)))
        self.assertEqual(result[0]["stroke"], (0.5,) * 3)
        self.assertEqual(result[0]["fill"], (1, 0, 0))

    def test_form_matrix_and_ignored_objects(self):
        form = Object({"/Subtype": "/Form", "/Matrix": [1, 0, 0, 1, 10, 20]})
        # The stub ContentStream accepts the form's explicit operation list.
        form_ops = ops(("m", 0, 0), ("l", 2, 3), ("S",))
        resources = Object({"/XObject": Object({"/form": form, "/image": Object({"/Subtype": "/Image"})})})
        with patch.object(generic, "ContentStream", side_effect=lambda content, rd:
                          SimpleNamespace(operations=form_ops if content is form else content)):
            result = self.paths(ops(("Do", "/missing"), ("Do", "/image"), ("BT",),
                                    ("Do", "/form")), resources)
        self.assertEqual(result[0]["items"], [("l", (0, 100), (2, 97))])

    def test_clip_inclusive_and_curve_controls(self):
        path = {"items": [("c", (0, 0), (2, 3), (4, 5), (6, 7))]}
        self.assertTrue(pdfvec.in_clip(path, (0, 0, 6, 7)))
        self.assertFalse(pdfvec.in_clip(path, (0, 0, 6, 6)))
        self.assertTrue(pdfvec.in_clip({"items": []}, (0, 0, 0, 0)))

    def test_reader_errors_propagate(self):
        with patch.dict(sys.modules, {"pypdf": reader, "pypdf.generic": generic}), \
                patch.object(reader, "PdfReader", side_effect=ValueError("invalid PDF")):
            with self.assertRaisesRegex(ValueError, "invalid PDF"):
                pdfvec.page_paths("bad.pdf")


if __name__ == "__main__":
    unittest.main()
