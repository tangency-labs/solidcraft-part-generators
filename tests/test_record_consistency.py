"""Record lint needs no SolidCraft process."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from runtime import record_consistency
from runtime.registry import Generator


class RecordConsistency(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.g = Generator.__new__(Generator)
        self.g.dir = Path(self.tmp.name)
        self.g.id = "example.series.part"
        (self.g.dir / "codes.txt").write_text("AA option\n!BAD\n")
        self.directory = self.g.dir / "checks" / "0.64.0"
        self.directory.mkdir(parents=True)
        self.record("AA-option", "1/1 passed\n")
        self.record("_invalid", "BAD\trefused\n")
        self.badge = patch("runtime.record_consistency.provenance.badge", return_value=("Checked", ""))
        self.badge.start()
        self.addCleanup(self.badge.stop)

    def record(self, name, text):
        (self.directory / (name + ".txt")).write_text(text)

    def problems(self):
        result = record_consistency.problems(self.g)
        for message in result:
            self.assertIn("example.series.part: checks/", message)
        return "\n".join(result)

    def test_exact_records_and_options(self):
        self.assertEqual(self.problems(), "")

    def test_missing_in_older_version(self):
        (self.g.dir / "checks" / "0.55.0").mkdir()
        text = self.problems()
        self.assertIn("checks/0.55.0: AA: missing record AA-option.txt", text)
        self.assertIn("checks/0.55.0: BAD: _invalid.txt", text)

    def test_orphan_and_invalid_record(self):
        self.record("OLD", "1/1 passed\n")
        self.record("BAD", "1/1 passed\n")
        text = self.problems()
        self.assertIn("OLD: orphan record", text)
        self.assertIn("BAD: orphan record", text)

    def test_colliding_and_duplicate_entries(self):
        (self.g.dir / "codes.txt").write_text("AA option\nAA option\n!BAD\n")
        self.assertIn("AA: multiple codes.txt entries share record", self.problems())

    def test_invalid_missing_extra_and_duplicate(self):
        self.record("_invalid", "OLD\trefused\nOLD\trefused again\n")
        text = self.problems()
        self.assertIn("BAD: _invalid.txt has 0 entries; expected 1", text)
        self.assertIn("OLD: _invalid.txt has 2 entries; expected 0", text)
        self.record("_invalid", "BAD\tx\nBAD\ty\n")
        self.assertIn("BAD: _invalid.txt has 2 entries; expected 1", self.problems())

    def test_fail_in_historical_record_for_all_published_levels(self):
        old = self.g.dir / "checks" / "0.55.0"
        old.mkdir()
        (old / "AA-option.txt").write_text("FAIL dimension\n0/1 passed\n")
        for level in ("Checked", "Reviewed", "Drawing-matched"):
            with patch("runtime.record_consistency.provenance.badge", return_value=(level, "")):
                self.assertIn(f"AA: FAIL row in {level}", self.problems())

    def test_unchecked_fail_is_allowed(self):
        self.record("AA-option", "FAIL dimension\n0/1 passed\n")
        with patch("runtime.record_consistency.provenance.badge", return_value=(None, "not passing")):
            self.assertEqual(self.problems(), "")

    def test_no_versions_has_no_record_obligation(self):
        self.g.dir = self.g.dir / "draft"
        self.g.dir.mkdir()
        (self.g.dir / "codes.txt").write_text("AA\n!BAD\n")
        self.assertEqual(self.problems(), "")
