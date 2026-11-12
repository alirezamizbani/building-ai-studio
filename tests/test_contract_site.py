from decimal import Decimal, localcontext

import pytest
from pydantic import ValidationError

from building_ai.contracts import SiteSpec
from building_ai.foundation.identifiers import new_uuid


@pytest.fixture
def site_ids():
    return {"site_id": new_uuid(), "frame_id": new_uuid()}


def test_rectangle_area(site_ids):
    site = SiteSpec(**site_ids, boundary_kind="RECTANGLE", width_m="12", length_m="20")
    assert site.area_m2() == Decimal(240)


def test_decimal_dimensions_and_area_keep_precision(site_ids):
    width = Decimal("1.234567890123456789012345678901")
    site = SiteSpec(**site_ids, boundary_kind="RECTANGLE", width_m=width, length_m="0.02")
    with localcontext() as context:
        context.prec = 4
        assert site.area_m2() == Decimal("0.02469135780246913578024691357802")
    restored = SiteSpec.model_validate_json(site.model_dump_json())
    assert restored.width_m.as_tuple() == width.as_tuple()
    assert restored == site


@pytest.mark.parametrize(
    "width",
    [Decimal(0), "-1", Decimal("NaN"), Decimal("Infinity"), "-Infinity", 1.25, 1, True, "1_2"],
)
def test_rectangle_rejects_invalid_dimensions(site_ids, width):
    with pytest.raises(ValidationError):
        SiteSpec(**site_ids, boundary_kind="RECTANGLE", width_m=width, length_m="20")


def test_polygon_requires_only_an_artifact_reference(site_ids):
    with pytest.raises(ValidationError, match="requires a boundary artifact"):
        SiteSpec(**site_ids, boundary_kind="POLYGON_REF")
    artifact_id = new_uuid()
    site = SiteSpec(**site_ids, boundary_kind="POLYGON_REF", boundary_artifact_id=artifact_id)
    assert site.boundary_artifact_id == artifact_id
    assert site.area_m2() is None
    with pytest.raises(ValidationError, match="forbids dimensions"):
        SiteSpec(
            **site_ids, boundary_kind="POLYGON_REF", boundary_artifact_id=artifact_id, length_m="4"
        )


def test_unknown_does_not_invent_a_boundary(site_ids):
    site = SiteSpec(**site_ids, boundary_kind="UNKNOWN")
    assert site.width_m is site.length_m is site.boundary_artifact_id is None
    assert site.area_m2() is None
    with pytest.raises(ValidationError, match="does not accept"):
        SiteSpec(**site_ids, boundary_kind="UNKNOWN", width_m="4")


def test_rejects_incomplete_or_contradictory_rectangle(site_ids):
    with pytest.raises(ValidationError, match="requires both"):
        SiteSpec(**site_ids, boundary_kind="RECTANGLE", width_m="4")
    with pytest.raises(ValidationError, match="does not accept"):
        SiteSpec(
            **site_ids,
            boundary_kind="RECTANGLE",
            width_m="4",
            length_m="4",
            boundary_artifact_id=new_uuid(),
        )


def test_site_rejects_extra_fields_invalid_uuid_and_mutation(site_ids):
    with pytest.raises(ValidationError, match="extra"):
        SiteSpec(**site_ids, boundary_kind="UNKNOWN", epsg=4326)
    with pytest.raises(ValidationError, match="UUID"):
        SiteSpec(**(site_ids | {"frame_id": "bad"}), boundary_kind="UNKNOWN")
    site = SiteSpec(**site_ids, boundary_kind="UNKNOWN")
    with pytest.raises(ValidationError, match="frozen"):
        site.boundary_kind = "RECTANGLE"
