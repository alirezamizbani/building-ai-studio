import json
from decimal import Decimal
from io import StringIO
from pathlib import Path

import pytest


@pytest.mark.parametrize("policy", ["POLYGON_SEARCH", "POLYGON_RESPLAN_SEARCH"])
def test_sloping_parcel_end_to_end(tmp_path, monkeypatch, policy):
    pytest.importorskip("ortools", reason="Planner acceptance requires --extra plan")
    pytest.importorskip("shapely")
    ezdxf = pytest.importorskip("ezdxf")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]))

    from building_ai.building_model.plan import BuildingPlan
    from building_ai.design.parcel_search import footprint_rows
    from building_ai.design.plan_job import run_job
    from building_ai.drawing.parcel_domain import polygon_binding
    from building_ai.exporters.plan_files import render_source_frame_dxf, shape
    from gateway.plan_publication import check_plan_publication
    from gateway.plan_service import validate

    # Synthetic CAD parcel; no private project coordinates.
    ring = [[str(x), str(y)] for x, y in [(100, 200), (120, 200.04),
        (120, 210), (114, 214), (106, 214), (100, 210)]]
    binding = {"source_sha256": "a"*64, "filename": "synthetic.dxf", "layer": "SITE",
               "origin_raw": ["100.3", "200.3"], "scale_to_m": "1",
               "width_m": "19.4", "length_m": "9.7", "orientation": "NORTH_POSITIVE_Y"}
    binding, witness, entry = polygon_binding(binding, {"parcel_vertices_raw": ring})
    assert witness["scope"] == "POLYGON_DOMAIN"
    assert entry == ("10.0", "0.1")
    data = json.loads(Path("fixtures/plan_mvp/brief.json").read_text())
    data["site_binding"] = binding
    data["project"]["site"].update(width_m=binding["width_m"], length_m=binding["length_m"])
    data["entry_center"] = dict(zip(("x", "y"), entry, strict=True))
    data["layout_strategy"] = policy
    if policy == "POLYGON_RESPLAN_SEARCH":
        from shapely.geometry import MultiPolygon, box

        from building_ai.design import resplan_reference

        synthetic = {"inner": box(0, 0, 10, 8), "living": box(0, 0, 4, 4),
                     "bedroom": MultiPolygon([box(0, 4.2, 4, 8), box(4.2, 4.2, 8, 8)]),
                     "kitchen": box(4.2, 0, 7, 4), "bathroom": box(7.2, 0, 10, 3)}
        index = tmp_path / "references.json"
        index.write_text(json.dumps(resplan_reference.summarize([synthetic])), encoding="utf-8")
        monkeypatch.setattr(resplan_reference, "INDEX", index)
    brief = validate(data)
    # Allowed footprints can reach past the prior fixed interior rectangle.
    assert any(cap*Decimal(".1")+brief.entry_center.y > Decimal(10)
               for _, _, cap in footprint_rows(brief))
    folder = tmp_path / "run"
    result = run_job(brief, folder)
    publication = check_plan_publication(folder, result, brief)
    assert publication["accepted_count"] >= 1
    if policy == "POLYGON_RESPLAN_SEARCH":
        assert result["strategy"]["reference"]["indexed_cases"] == 1
        assert result["strategy"]["generated_candidate_count"] == 240
        assert all("reference_proximity_penalty" in proposal for proposal in result["strategy"]["selected_graphs"])
    from shapely.geometry import Polygon

    expected = Polygon(binding["parcel_vertices_m"])
    for record in result["options"]:
        if not record["accepted"]:
            continue
        model = BuildingPlan.model_validate_json((folder / f"option-{record['option']}/model.json").read_bytes())
        assert shape(model.site_boundary).equals(expected)
        assert expected.covers(shape(model.floor.boundary))
        raw = render_source_frame_dxf(model, brief.site_binding, 6, parcel_vertices_raw=ring)
        cad = ezdxf.read(StringIO(raw.decode()))
        assert not cad.audit().errors
        (parcel,) = cad.modelspace().query('LWPOLYLINE[layer=="SITE"]')
        assert Polygon(parcel.get_points("xy")).equals(Polygon(ring))
        for room in cad.modelspace().query('LWPOLYLINE[layer=="ROOMS"]'):
            assert Polygon(ring).covers(Polygon(room.get_points("xy")))
