"""Independent rejection checks against captured, real upstream output."""

import json
import unittest
from pathlib import Path

from bridge import grid, metres, scenarios, validate


class BridgeValidationTests(unittest.TestCase):
    def setUp(self):
        self.raw = json.loads((Path(__file__).parent / "evidence/rectangle.raw.json").read_text())
        self.case = scenarios()[0]

    def test_exact_si_roundtrip(self):
        self.assertEqual(grid("10"), 20)
        self.assertEqual(grid("8"), 16)
        self.assertEqual(metres(-1), "-0.5")
        for value in (-7, 0, 1, 20):
            self.assertEqual(grid(metres(value)), value)

    def test_reject_unrepresentable_si(self):
        for value in ("0.1", "NaN", "Infinity"):
            with self.assertRaises(ValueError):
                grid(value)

    def test_accept_real_output_but_report_limitations(self):
        checked = validate(self.raw, self.case)
        self.assertEqual(checked["bridge_status"], "PASS")
        self.assertEqual(checked["geometry_acceptance"], "LIMITED")
        self.assertTrue(checked["perimeter_vertices_outside_site"])

    def test_reject_overlapping_cells(self):
        self.raw["rooms"][1]["cellsGrid"][0] = self.raw["rooms"][0]["cellsGrid"][0]
        with self.assertRaisesRegex(AssertionError, "Overlapping"):
            validate(self.raw, self.case)

    def test_reject_corrupt_boundary(self):
        self.raw["boundariesGrid"][0][0][1][1] = 999
        with self.assertRaises(AssertionError):
            validate(self.raw, self.case)

    def test_reject_outside_cell(self):
        self.raw["rooms"][0]["cellsGrid"][0][0] = -20
        with self.assertRaises(AssertionError):
            validate(self.raw, self.case)
