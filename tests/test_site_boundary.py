"""Bounded plot extraction and rejection evidence."""

import json
import re
from decimal import Decimal
from hashlib import sha256
from io import StringIO
from pathlib import Path

import ezdxf
import pytest

from building_ai.drawing.site_boundary import inspect_rectangular_plot


def drawing(points=None, units=6, **attrs):
    doc = ezdxf.new("R2000", units=units)
    doc.modelspace().add_lwpolyline(
        points or [(0, 0), (10, 0), (10, 8), (0, 8)], close=True, dxfattribs=attrs
    )
    stream = StringIO()
    doc.write(stream)
    return stream.getvalue().encode()


def test_translated_fixture():
    data = (Path(__file__).parents[1] / "fixtures/site_to_plan/translated-mm.dxf").read_bytes()
    result = inspect_rectangular_plot(data, "translated-mm.dxf")
    assert result["source"]["sha256"] == sha256(data).hexdigest()
    assert result["source"]["handle"]
    assert result["origin_raw"] == ["12000.0", "-3000.0"]
    assert Decimal(result["width_m"]) == 10
    assert Decimal(result["length_m"]) == 8
    assert result["status"] == "READY_FOR_CONFIRMATION"
    assert result["local_vertices"][0] == ["0.0000", "0.0000"]
    json.dumps(result, allow_nan=False)


@pytest.mark.parametrize("unit,scale", [(4, "0.001"), (5, "0.01"), (6, "1")])
def test_declared_units(unit, scale):
    assert inspect_rectangular_plot(drawing(units=unit))["scale_to_m"] == scale


def test_unknown_units_and_override():
    data = drawing(units=0)
    result = inspect_rectangular_plot(data)
    assert result["status"] == "NEEDS_INPUT" and result["width_m"] is None
    assert result["local_vertices"] == []
    assert inspect_rectangular_plot(data, unit_override="m")["width_m"] == "10.0"
    with pytest.raises(ValueError, match="only for unknown"):
        inspect_rectangular_plot(drawing(), unit_override="mm")
    with pytest.raises(ValueError, match="override"):
        inspect_rectangular_plot(data, unit_override="in")
    with pytest.raises(ValueError, match="INSUNITS"):
        inspect_rectangular_plot(drawing(units=1))


@pytest.mark.parametrize("points", [
    [(0, 0), (10, 0), (8, 8), (0, 8)],
    [(0, 0), (1, 1), (0, 2), (-1, 1)],
    [(0, 0), (10, 8), (10, 0), (0, 8)],
    [(0, 0), (10, 0), (10, 0), (0, 8)],
    [(0, 0), (10, 0), (10, 8), (0, 8), (0, 0)],
    [(1e10, 0), (1e10 + 10, 0), (1e10 + 10, 8), (1e10, 8)],
])
def test_reject_geometry(points):
    with pytest.raises(ValueError):
        inspect_rectangular_plot(drawing(points))


@pytest.mark.parametrize("attrs", [{"elevation": 1}, {"extrusion": (0, 0, -1)},
                                   {"const_width": 1}, {"thickness": 1}])
def test_reject_attributes(attrs):
    with pytest.raises(ValueError):
        inspect_rectangular_plot(drawing(**attrs))


def test_ambiguity_open_polyline_and_polyline():
    for kind in ("second", "open", "classic"):
        doc = ezdxf.read(StringIO(drawing().decode()))
        if kind == "second":
            doc.modelspace().add_lwpolyline([(20, 0), (21, 0), (21, 1)], close=True)
        elif kind == "open":
            next(iter(doc.modelspace())).closed = False
        else:
            doc.modelspace().add_polyline2d([(0, 0), (1, 0), (1, 1)], close=True)
        stream = StringIO()
        doc.write(stream)
        with pytest.raises(ValueError):
            inspect_rectangular_plot(stream.getvalue().encode())


def test_bulge_nonfinite_precision_malformed_and_size():
    data = drawing()
    for changed in (re.sub(rb"(\n *10\n)10\.0(\n *20\n0\.0)", rb"\g<1>NaN\2", data),
                    re.sub(rb"(\n *10\n)10\.0(\n *20\n0\.0)", rb"\g<1>10.000000000000001\2", data),
                    b"bad", b"x" * 2_000_001):
        with pytest.raises(ValueError):
            inspect_rectangular_plot(changed)
    doc = ezdxf.read(StringIO(data.decode()))
    entity = next(iter(doc.modelspace()))
    entity.set_points([(0, 0, 0.1), (10, 0, 0), (10, 8, 0), (0, 8, 0)], format="xyb")
    stream = StringIO()
    doc.write(stream)
    with pytest.raises(ValueError, match="Bulges"):
        inspect_rectangular_plot(stream.getvalue().encode())


def test_negative_origin_winding_ignored_context_and_no_grid_restriction():
    data = drawing([(-5, -2), (-5, 6), (5.03, 6), (5.03, -2)])
    result = inspect_rectangular_plot(data)
    assert Decimal(result["width_m"]) == Decimal("10.03")
    assert result["origin_raw"] == ["-5.0", "-2.0"]


def test_context_and_paperspace_are_not_candidates():
    doc = ezdxf.read(StringIO(drawing().decode()))
    doc.modelspace().add_line((0, 0), (1, 1))
    doc.modelspace().add_lwpolyline([(0, 0), (1, 1)])
    doc.layout().add_lwpolyline([(0, 0), (1, 0), (1, 1)], close=True)
    stream = StringIO()
    doc.write(stream)
    result = inspect_rectangular_plot(stream.getvalue().encode())
    assert result["ignored_entities"] == 2


def test_entity_count_budget():
    doc = ezdxf.read(StringIO(drawing().decode()))
    for _ in range(10_000):
        doc.modelspace().add_point((0, 0))
    stream = StringIO()
    doc.write(stream)
    with pytest.raises(ValueError, match="entity limit"):
        inspect_rectangular_plot(stream.getvalue().encode())
