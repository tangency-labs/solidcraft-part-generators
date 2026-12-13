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
