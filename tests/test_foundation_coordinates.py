from dataclasses import FrozenInstanceError

import pytest

from building_ai.foundation.coordinates import LocalCoordinateSystem
from building_ai.foundation.identifiers import derive_uuid, new_uuid


def test_frame_has_fixed_conventions_and_optional_origin():
    frame_id = new_uuid()
    frame = LocalCoordinateSystem(frame_id, "Grid intersection A/1")
    assert frame.frame_id == frame_id
    assert frame.origin_description == "Grid intersection A/1"
    assert (frame.dimensions, frame.handedness, frame.up_axis, frame.unit) == (
        3, "right-handed", "Z", "m",
    )


def test_frame_accepts_uuid5_without_origin():
    frame_id = derive_uuid(new_uuid(), "building", "local-frame")
    frame = LocalCoordinateSystem(frame_id)
    assert frame.frame_id == frame_id
    assert frame.origin_description is None


def test_frame_is_immutable_and_conventions_cannot_be_overridden():
    frame = LocalCoordinateSystem(new_uuid())
    with pytest.raises(FrozenInstanceError):
        frame.up_axis = "Y"
    with pytest.raises(TypeError):
        LocalCoordinateSystem(new_uuid(), handedness="left-handed")


def test_frame_rejects_invalid_identity_and_origin_type():
    with pytest.raises(ValueError, match="canonical"):
        LocalCoordinateSystem("invalid")
    with pytest.raises(TypeError, match="description"):
        LocalCoordinateSystem(new_uuid(), 123)
