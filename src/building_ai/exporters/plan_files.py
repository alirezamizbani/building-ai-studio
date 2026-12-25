"""SVG and true-size DXF from the canonical model; no SVG-to-model conversion."""

from html import escape
from io import StringIO
from math import isfinite, ulp
from pathlib import Path


def shape(boundary):
    from shapely.geometry import Polygon

    return Polygon([(float(p.x), float(p.y)) for p in boundary.polygon.vertices])


APPID = "BUILDING_AI_PLAN"


def wall_material(plan):
    from shapely.ops import unary_union

    return unary_union([shape(w) for w in plan.floor.walls]).difference(
        unary_union([shape(a.opening) for a in plan.floor.accesses])
    )


def components(geometry):
    return list(geometry.geoms) if hasattr(geometry, "geoms") else [geometry]


def _svg_path(polygon):
    return " ".join(
        "M " + " L ".join(f"{x:.6f},{y:.6f}" for x, y in ring.coords) + " Z"
        for ring in [polygon.exterior, *polygon.interiors]
    )


def _render_svg(plan, *, share: bool = False) -> str:
    w, h = float(plan.project.site.width_m), float(plan.project.site.length_m)
    colours = {
        "living": "#e9b85c",
        "bedroom_a": "#8bb9d5",
        "bedroom_b": "#abd1e6",
        "kitchen": "#91c8a0",
        "bathroom": "#c8b4dd",
        "circulation": "#e0e3e8",
    }
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-0.7 -0.8 {w + 1.4} {h + 2.1}" role="img">',
        "<title>Validated concept geometry; not regulatory approval</title>",
        '<rect x="-1" y="-1" width="100%" height="100%" fill="white"/>',
        f'<g transform="translate(0 {h}) scale(1 -1)">',
    ]
    if len(plan.site_boundary.polygon.vertices) != 4:
        parts.append(f'<path d="{_svg_path(shape(plan.site_boundary))}" fill="none" stroke="#547178" stroke-width="0.04"/>')
    for space in plan.floor.spaces:
        p = shape(space.boundary)
        parts.append(
            f'<path d="{_svg_path(p)}" fill="{colours[space.role]}" stroke="none"/>'
        )
    for p in components(wall_material(plan)):
        parts.append(f'<path d="{_svg_path(p)}" fill="#26323b" fill-rule="evenodd"/>')
    for access in plan.floor.accesses:
        p = shape(access.opening)
        parts.append(
            f'<path d="{_svg_path(p)}" fill="white" stroke="#547178" stroke-width="0.02" stroke-dasharray="0.08 0.08"/>'
        )
    parts.append("</g>")
    for space in plan.floor.spaces:
        p = shape(space.boundary).centroid
        parts.append(
            f'<text x="{p.x}" y="{h - p.y - 0.12}" text-anchor="middle" font-family="sans-serif" font-size="0.28">{escape(space.label)}</text>'
        )
        parts.append(
            f'<text x="{p.x}" y="{h - p.y + 0.18}" text-anchor="middle" font-family="sans-serif" font-size="0.24">{space.area_m2():.2f} m²</text>'
        )
    parts.append(
        f'<text x="{w / 2}" y="-0.35" text-anchor="middle" font-family="sans-serif" font-size="0.24">{w:g} m × {h:g} m · concept only</text>'
    )
    parts.append(
        f'<text x="{float(next(a for a in plan.floor.accesses if a.exterior).opening.polygon.vertices[0].x)}" y="{h + 0.45}" font-family="sans-serif" font-size="0.22">↑ ENTRY · {next(a for a in plan.floor.accesses if a.exterior).clear_width_m:g} m clear</text>'
    )
    if share:
        parts.append(f'<text x="{w / 2}" y="-0.62" text-anchor="middle" font-family="sans-serif" font-size="0.20">↑ Local +Y · Geographic north unverified</text>')
        parts.append(f'<text x="{w / 2}" y="{h + 0.82}" text-anchor="middle" font-family="sans-serif" font-size="0.24">Local −Y ↓</text>')
    else:
        parts.append(f'<text x="{w / 2}" y="-0.62" text-anchor="middle" font-family="sans-serif" font-size="0.24">↑ N · +Y</text>')
        parts.append(f'<text x="{w / 2}" y="{h + 0.82}" text-anchor="middle" font-family="sans-serif" font-size="0.24">S · −Y</text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def write_svg(plan, destination: Path):
    destination.write_text(_render_svg(plan), encoding="utf-8")


def render_share_svg(plan) -> bytes:
    """Standalone local-axis SVG; the canonical archive format is unchanged."""
    return _render_svg(plan, share=True).encode("utf-8")


def _draft_symbols(doc, plan):
    """Presentation only: measured dimensions and door-swing symbols, not approved hardware."""
    from math import atan2, degrees

    from ezdxf.enums import TextEntityAlignment
    from shapely.geometry import LineString, Point

    msp = doc.modelspace()
    z = float(plan.floor.elevation_m)
    floor = shape(plan.floor.boundary)
    x0, y0, x1, y1 = floor.bounds
    for layer, colour, weight in (("DIMENSIONS", 8, 13), ("DOOR_SYMBOLS", 7, 18)):
        doc.layers.new(layer, dxfattribs={"color": colour, "lineweight": weight})

    def line(a, b, layer):
        msp.add_line((*a, z), (*b, z), dxfattribs={"layer": layer})

    def dimension(a, b, aa, bb, label, angle=0):
        for start, end in ((a, aa), (b, bb), (aa, bb)):
            line(start, end, "DIMENSIONS")
        for x, y in (aa, bb):
            line((x-.06, y-.06), (x+.06, y+.06), "DIMENSIONS")
        msp.add_text(label, dxfattribs={"height": .16, "rotation": angle, "layer": "DIMENSIONS"}).set_placement(
            ((aa[0]+bb[0])/2, (aa[1]+bb[1])/2+.08, z), align=TextEntityAlignment.BOTTOM_CENTER)

    dimension((x0, y0), (x1, y0), (x0, y0-.55), (x1, y0-.55), f"{x1-x0:.2f} m")
    dimension((x0, y0), (x0, y1), (x0-.55, y0), (x0-.55, y1), f"{y1-y0:.2f} m", 90)
    by_id = {s.element.element_id: s for s in plan.floor.spaces}
    for access in plan.floor.accesses:
        opening = shape(access.opening)
        x0, y0, x1, y1 = opening.bounds
        horizontal = x1-x0 > y1-y0
        width = float(access.clear_width_m)
        candidates = [by_id[n] for n in (access.relation.source_element_id, access.relation.target_element_id) if n in by_id]
        for room in sorted(candidates, key=lambda s: s.role == "circulation"):
            p = shape(room.boundary)
            if horizontal:
                sign = 1 if p.centroid.y > opening.centroid.y else -1
                a, b = (x0, y1 if sign > 0 else y0), (x1, y1 if sign > 0 else y0)
                normal = (0, sign)
            else:
                sign = 1 if p.centroid.x > opening.centroid.x else -1
                a, b = (x1 if sign > 0 else x0, y0), (x1 if sign > 0 else x0, y1)
                normal = (sign, 0)
            if p.boundary.intersection(LineString([a,b])).length < width-1e-8:
                continue
            end = (a[0]+normal[0]*width, a[1]+normal[1]*width)
            # Skip unverified swings that leave the clear room.
            if not p.buffer(1e-8).covers(Point(end)):
                continue
            line(a, end, "DOOR_SYMBOLS")
            start_angle = degrees(atan2(b[1]-a[1], b[0]-a[0])) % 360
            end_angle = degrees(atan2(normal[1], normal[0])) % 360
            if (end_angle-start_angle)%360 > 180:
                start_angle, end_angle = end_angle, start_angle
            msp.add_arc((*a,z), width, start_angle, end_angle, dxfattribs={"layer": "DOOR_SYMBOLS"})
            break


def _dxf_document(plan):
    import ezdxf

    doc = ezdxf.new("R2018")
    doc.units = 6
    doc.header["$MEASUREMENT"] = 1
    doc.appids.new(APPID)
    for layer, colour in (
        ("SITE", 3),
        ("ROOMS", 4),
        ("WALLS", 7),
        ("OPENINGS", 1),
        ("LABELS", 7),
    ):
        doc.layers.new(layer, dxfattribs={"color": colour})
    msp = doc.modelspace()

    def polyline(coordinates, layer, identifier):
        entity = msp.add_lwpolyline(
            list(coordinates),
            close=True,
            dxfattribs={
                "layer": layer,
                "elevation": 0 if layer == "SITE" else float(plan.floor.elevation_m),
            },
        )
        entity.set_xdata(APPID, [(1000, identifier)])

    polyline(
        [(float(p.x), float(p.y)) for p in plan.site_boundary.polygon.vertices],
        "SITE",
        plan.site_boundary.element.element_id,
    )
    for space in plan.floor.spaces:
        p = shape(space.boundary)
        polyline(list(p.exterior.coords)[:-1], "ROOMS", space.element.element_id)
        msp.add_text(
            f"{space.label} {space.area_m2():.2f} m2",
            dxfattribs={
                "height": 0.18,
                "insert": (
                    p.centroid.x - 0.5,
                    p.centroid.y,
                    float(plan.floor.elevation_m),
                ),
                "layer": "LABELS",
            },
        )
    for i, p in enumerate(components(wall_material(plan))):
        polyline(list(p.exterior.coords)[:-1], "WALLS", f"{i}:outer")
        hatch = msp.add_hatch(color=8, dxfattribs={"layer": "WALLS"})
        hatch.dxf.elevation = (0, 0, float(plan.floor.elevation_m))
        hatch.set_xdata(APPID, [(1000, f"{i}:material")])
        hatch.paths.add_polyline_path(
            list(p.exterior.coords)[:-1], is_closed=True, flags=1
        )
        for j, ring in enumerate(p.interiors):
            polyline(list(ring.coords)[:-1], "WALLS", f"{i}:hole:{j}")
            hatch.paths.add_polyline_path(
                list(ring.coords)[:-1], is_closed=True, flags=0
            )
    for access in plan.floor.accesses:
        polyline(
            [(float(p.x), float(p.y)) for p in access.opening.polygon.vertices],
            "OPENINGS",
            access.opening.element.element_id,
        )
    _draft_symbols(doc, plan)
    return doc


def write_dxf(plan, destination: Path):
    _dxf_document(plan).saveas(destination)


def render_source_frame_dxf(plan, binding, units: int, *, parcel_vertices_raw=None) -> bytes:
    """Copy the generated geometry to the verified drawing XY and effective units."""
    from ezdxf.math import Matrix44
    from ezdxf.transform import inplace

    scale = float(binding.scale_to_m)
    if {1: 0.0254, 2: 0.3048, 4: 0.001, 5: 0.01, 6: 1.0}.get(units) != scale:
        raise ValueError("Source DXF units and site binding disagree")
    x, y = map(float, binding.origin_raw)
    extent = max(abs(x) + float(binding.width_m) / scale,
                 abs(y) + float(binding.length_m) / scale)
    if not isfinite(extent) or ulp(extent) * scale > 1e-8:
        raise ValueError("Source DXF origin exceeds supported coordinate precision")

    doc = _dxf_document(plan)
    matrix = Matrix44.chain(
        Matrix44.scale(1 / scale),
        Matrix44.translate(x, y, 0),
    )
    if inplace(doc.modelspace(), matrix):
        raise ValueError("Unable to transform every generated CAD entity")
    doc.units = units
    if parcel_vertices_raw is not None:
        from shapely.geometry import Polygon
        ring = [(float(a), float(b)) for a, b in parcel_vertices_raw]
        parcel = Polygon(ring)
        floor = Polygon([(float(p.x)/scale+x, float(p.y)/scale+y) for p in plan.floor.boundary.polygon.vertices])
        if not parcel.is_valid or not parcel.covers(floor):
            raise ValueError("Exported footprint leaves the original source parcel")
        doc.layers.new("PARCEL_SOURCE", dxfattribs={"color": 3, "lineweight": 35})
        msp = doc.modelspace()
        msp.add_lwpolyline(ring, close=True, dxfattribs={"layer": "PARCEL_SOURCE"})
    output = StringIO()
    doc.write(output)
    return output.getvalue().encode(doc.output_encoding)

