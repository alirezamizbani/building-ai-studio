"""Site-first geometry and nominal furniture, not a loaded neural fixture."""
from collections import Counter

import pytest


def test_native_parcel_geometry_program_and_furniture():
    pytest.importorskip("shapely")
    from shapely.geometry import Polygon, box

    from building_ai.building_model.learned_brief import LearnedBrief
    from building_ai.design.concept_furniture import furnish_concept
    from building_ai.design.site_concept import generate_site_concepts
    from building_ai.verification.concept_furniture import verify_furniture
    from building_ai.verification.learned_plan import verify_placement

    site = Polygon([(0, 0), (20, 0), (20, 10), (15, 14), (5, 14), (0, 10)])
    brief = LearnedBrief.parse({"target_clear_m2": 135, "min_kitchen_m2": 8, "min_bedroom_m2": 10})
    options, search = generate_site_concepts(site, (10, 0), brief)
    assert options, repr(search)
    assert search["layouts_considered"] > 10
    assert search["valid_layouts"] >= len(options)
    for raw, plan, gate, review, design in options:
        assert raw["provider"] == "SITE_NATIVE"
        assert design["parcel_geometry_used_before_room_generation"]
        assert gate == verify_placement(site, plan)
        assert site.covers(plan["footprint"])
        assert Counter(role for role, _ in plan["rooms"].values()) == {
            "bedroom": 2, "bathroom": 1, "living": 1, "kitchen": 1, "balcony": 1, "circulation": 1,
        }
        assert not review["rooms_requiring_bedroom_transit"]
        assert review["required_minimum_areas"] == "PASS"
        assert review["target_absolute_error_m2"] < 35
        furniture, missing = furnish_concept(plan)
        assert len(furniture) >= 5, missing
        assert verify_furniture(plan, furniture)["status"] == "PASS"
        with pytest.raises(ValueError, match="outside"):
            verify_furniture(plan, [{**furniture[0], "geometry": box(-9, -9, -8, -8)}])


def test_native_envelope_is_not_bounding_rectangle():
    pytest.importorskip("shapely")
    from shapely.geometry import Polygon, box

    from building_ai.design.site_concept import _envelopes

    hexagon = Polygon([(0, 0), (20, 0), (20, 10), (15, 14), (5, 14), (0, 10)])
    rectangle = box(0, 0, 20, 14)
    envelopes = list(_envelopes(hexagon, (10, 0), 180))
    assert envelopes
    assert all(hexagon.covers(p) for p in envelopes)
    assert any(p.area < (p.bounds[2]-p.bounds[0])*(p.bounds[3]-p.bounds[1])-.1 for p in envelopes)
    assert all(p.area == pytest.approx((p.bounds[2]-p.bounds[0])*(p.bounds[3]-p.bounds[1]), abs=.1)
               for p in _envelopes(rectangle, (10, 0), 180))


def test_native_impossible_program_has_no_geometry():
    pytest.importorskip("shapely")
    from shapely.geometry import box

    from building_ai.building_model.learned_brief import LearnedBrief
    from building_ai.design.site_concept import generate_site_concepts

    options, search = generate_site_concepts(box(0, 0, 20, 14), (10, 0), LearnedBrief.parse({
        "target_clear_m2": 135, "min_bedroom_m2": 200}))
    assert options == []
    assert search["valid_layouts"] == 0
