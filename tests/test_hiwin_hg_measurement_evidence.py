"""Missing face evidence must not masquerade as a missing mounting feature."""
import importlib
import unittest

checker = importlib.import_module('vendors.hiwin.hg.guideway.src.check')


class MeasurementEvidenceTests(unittest.TestCase):
    def test_supported_response_shapes_preserve_measured_faces(self):
        faces = [{'cylinder': {'radius': 2, 'axis': [0, 0, 1],
                               'origin': [0, 0, 0]}}]
        for response in ({'faces': faces}, [{'faces': faces}]):
            self.assertIs(checker.measured_faces('test_Block1', response), faces)

    def test_missing_or_empty_faces_report_body_and_evidence_failure(self):
        for response in ({}, {'faces': []}, [], [{'faces': []}],
                         {'faces': None}, {'faces': 'invalid'}):
            with self.subTest(response=response):
                with self.assertRaisesRegex(ValueError, 'No measured faces.*test_Block1'):
                    checker.measured_faces('test_Block1', response)


class EdgeEvidenceTests(unittest.TestCase):
    def test_supported_wrappers_preserve_boundaries(self):
        edges = [dict(start=[0, 0, 0], end=[1, 0, 0],
                      mid=[.5, 0, 0], length=1)]
        for response in ({'edges': edges}, [{'edges': edges}]):
            self.assertIs(checker.measured_edges('test_Block1', response), edges)

    def test_missing_boundaries_name_the_body(self):
        for response in ({}, {'edges': []}, [], [{'edges': []}],
                         {'edges': None}, {'edges': 'invalid'}):
            with self.subTest(response=response):
                with self.assertRaisesRegex(ValueError, 'No measured edges.*test_Block1'):
                    checker.measured_edges('test_Block1', response)
