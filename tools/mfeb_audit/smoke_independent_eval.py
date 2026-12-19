"""Hand-built positive and adversarial fixtures, independent of generator output."""

import copy
import unittest

from independent_eval import evaluate


def rect(x, y, w, h):
    return {"polygon": {"vertices": [{"x": a, "y": b} for a, b in [(x, y), (x+w, y), (x+w, y+h), (x, y+h)]]}}


def fixture():
    floor = rect(0, 0, 8, 4)
    rooms = [{"element": {"element_id": "a"}, "role": "living", "boundary": rect(0, .2, 3.9, 3.8)},
             {"element": {"element_id": "b"}, "role": "bedroom", "boundary": rect(4.1, .2, 3.9, 3.8)}]
    accesses = [{"relation": {"source_element_id": "site", "target_element_id": "a"},
                 "opening": rect(1, 0, 1, .2), "clear_width_m": 1, "exterior": True},
                {"relation": {"source_element_id": "a", "target_element_id": "b"},
                 "opening": rect(3.9, 1, .2, 1), "clear_width_m": 1, "exterior": False}]
    plan = {"units": "m", "coordinate_convention": "LOCAL_XY_Z_UP", "site_boundary": floor,
            "project": {"site": {"site_id": "site"}}, "floor": {
                "boundary": floor, "spaces": rooms, "accesses": accesses,
                "walls": [rect(0, 0, 8, .2), rect(3.9, .2, .2, 3.8)]}}
    rule = {"min_area_m2": 10, "max_area_m2": 16, "min_side_m": 3, "max_aspect": 2}
    req = {"site_boundary": copy.deepcopy(floor), "site_id": "site",
           "space_rules": {"living": dict(rule), "bedroom": dict(rule)},
           "min_door_width_m": .8, "entry_clear_width_m": .8, "entry_center": {"x": 1.5, "y": 0},
           "corridor_width_m": 1.2, "windows_required": False, "multifloor_required": False}
    return plan, req


class AuditTests(unittest.TestCase):
    def check(self, p, r, name, expected="FAIL"):
        result = evaluate(p, r)
        self.assertEqual(next(c["status"] for c in result["checks"] if c["check"] == name), expected, result)
        self.assertEqual(result["status"], expected if expected in {"FAIL", "UNKNOWN"} else "PASS")

    def test_valid(self):
        p, r = fixture()
        self.assertEqual(evaluate(p, r)["status"], "PASS", evaluate(p, r))

    def test_overlap(self):
        p, r = fixture()
        p["floor"]["spaces"][1]["boundary"] = rect(3, .2, 5, 3.8)
        self.check(p, r, "overlap")

    def test_outside(self):
        p, r = fixture()
        r["site_boundary"] = rect(0, 0, 2, 2)
        self.check(p, r, "containment")

    def test_min_and_max_area(self):
        for field, value in [("min_area_m2", 20), ("max_area_m2", 12)]:
            with self.subTest(field=field):
                p, r = fixture()
                r["space_rules"]["living"][field] = value
                self.check(p, r, "area")

    def test_disconnected(self):
        p, r = fixture()
        p["floor"]["accesses"].pop()
        self.check(p, r, "access_connectivity")

    def test_declared_width(self):
        p, r = fixture()
        p["floor"]["accesses"][0]["clear_width_m"] = .4
        self.check(p, r, "declared_door_width")

    def test_faked_width(self):
        p, r = fixture()
        p["floor"]["accesses"][1]["opening"] = rect(3.9, 1, .2, .4)
        self.check(p, r, "physical_clear_width")

    def test_exterior_interior(self):
        p, r = fixture()
        p["floor"]["accesses"][0]["opening"] = rect(3.9, 1, .2, 1)
        self.check(p, r, "physical_clear_width")

    def test_role_duplicate(self):
        p, r = fixture()
        p["floor"]["spaces"][1]["role"] = "living"
        self.check(p, r, "program")

    def test_void(self):
        p, r = fixture()
        p["floor"]["walls"].pop()
        self.check(p, r, "floor_partition")

    def test_malformed(self):
        p, r = fixture()
        p["floor"]["spaces"][0]["boundary"] = rect(0, 0, 0, 1)
        self.check(p, r, "geometry")

    def test_contract_gaps(self):
        for key in ("windows_required", "multifloor_required"):
            with self.subTest(key=key):
                p, r = fixture()
                r[key] = True
                self.check(p, r, key, "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
