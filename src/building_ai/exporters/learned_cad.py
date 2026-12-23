"""Editable DXF from accepted learned concept geometry, in source CAD coordinates."""
from collections import Counter
from io import StringIO
from math import atan2, cos, degrees, radians, sin

from .cad_preview import draw_screen

NAMES = {"living": "Living", "bedroom": "Bedroom", "kitchen": "Kitchen", "bathroom": "Bath",
         "balcony": "Balcony", "corridor": "Corridor", "circulation": "Circulation",
         "dining": "Dining", "storage": "Storage", "study": "Study", "entrance": "Entry"}


def _labels(plan):
    counts = Counter(role for role, _ in plan["rooms"].values())
    seen = Counter()
    for role, region in plan["rooms"].values():
        seen[role] += 1
        suffix = f" {seen[role]}" if counts[role] > 1 else ""
        yield NAMES[role] + suffix, region


def _door_swing(plan, line, thick, owner, target):
    """Derive a drafting symbol only if its entire swing fits a clear room.

    The learned vector does not prescribe hinge hardware; this is a geometric
    drafting inference, not a furnishing/door specification or code check.
    """
    from shapely.geometry import Polygon

    candidates = [plan["rooms"][n][1] for n in (owner, target) if n in plan["rooms"]]
    endpoints = list(line.coords)
    width = line.length
    for a, b in (endpoints, endpoints[::-1]):
        ux, uy = (b[0]-a[0])/width, (b[1]-a[1])/width
        nx, ny = -uy, ux
        for sign in (-1, 1):
            hinge = (a[0]+nx*thick/2*sign, a[1]+ny*thick/2*sign)
            end = (hinge[0]+nx*width*sign, hinge[1]+ny*width*sign)
            start, stop = degrees(atan2(uy, ux))%360, degrees(atan2(ny*sign,nx*sign))%360
            if (stop-start)%360 > 180:
                start, stop = stop, start
            sweep = [(hinge[0]+width*cos(radians(start+(stop-start)%360*i/24)),
                      hinge[1]+width*sin(radians(start+(stop-start)%360*i/24))) for i in range(25)]
            if any(p.buffer(.004).covers(Polygon([hinge, *sweep])) for p in candidates):
                return hinge, end, width, start, stop
    return None


def learned_svg(parcel, plan, width, height):
    swings = [swing for line, kind, thick, owner, target in plan["openings"]
              if kind != "window" and (swing := _door_swing(plan, line, thick, owner, target))]
    return draw_screen(parcel, plan["walls"], list(_labels(plan)),
                       [(line, kind) for line, kind, *_ in plan["openings"]],
                       width, height, railings=plan["railings"], swings=swings,
                       furniture=plan.get("furniture", ()))


def export_learned_dxf(parcel, plan, binding, units):
    import ezdxf
    from shapely.geometry import Polygon

    doc = ezdxf.new("R2018")
    doc.units = units
    x0, y0 = map(float, binding["origin_raw"])
    scale = float(binding["scale_to_m"])

    def native(p):
        return p[0]/scale+x0, p[1]/scale+y0

    layers = {"SITE": (3, 25), "A-WALL": (7, 35), "A-WALL-HOLE": (7, 25),
              "A-ROOM": (8, 9), "A-DOOR": (7, 18), "A-GLAZ": (4, 18),
              "A-OPEN": (2, 9), "A-RAIL": (7, 18), "A-TEXT": (7, 18), "A-DIM": (8, 13),
              "A-FURN": (4, 13)}
    for layer, (colour, weight) in layers.items():
        doc.layers.new(layer, dxfattribs={"color": colour, "lineweight": weight,
                                        "plot": 0 if layer in {"A-ROOM", "A-OPEN"} else 1})
    msp = doc.modelspace()
    expected = []

    def ring(poly, layer):
        points = list(poly.exterior.coords)[:-1]
        msp.add_lwpolyline([native(p) for p in points], close=True, dxfattribs={"layer": layer})
        expected.append((layer, Polygon(points)))

    def segment(a, b, layer):
        msp.add_line(native(a), native(b), dxfattribs={"layer": layer})

    def label(value, p, layer, height=.18):
        from ezdxf.enums import TextEntityAlignment

        msp.add_text(value, dxfattribs={"height": height/scale, "layer": layer}).set_placement(
            native(p), align=TextEntityAlignment.MIDDLE_CENTER)

    ring(parcel, "SITE")
    for name, space in _labels(plan):
        ring(space, "A-ROOM")
        p = space.representative_point()
        label(f"{name} {space.area:.1f} m2", (p.x, p.y), "A-TEXT")
    walls = list(plan["walls"].geoms) if hasattr(plan["walls"], "geoms") else [plan["walls"]]
    for wall in walls:
        if wall.geom_type != "Polygon":
            continue
        ring(wall, "A-WALL")
        for hole in wall.interiors:
            ring(Polygon(hole), "A-WALL-HOLE")
    for line, kind, thick, owner, target in plan["openings"]:
        a, b = list(line.coords)
        segment(a, b, "A-OPEN")
        width = line.length
        ux, uy = (b[0]-a[0])/width, (b[1]-a[1])/width
        nx, ny = -uy, ux
        if kind == "window":
            for shift in (-thick*.35, 0, thick*.35):
                segment((a[0]+nx*shift, a[1]+ny*shift), (b[0]+nx*shift, b[1]+ny*shift), "A-GLAZ")
        else:
            swing = _door_swing(plan, line, thick, owner, target)
            if swing:
                hinge, end, width, start, stop = swing
                segment(hinge, end, "A-DOOR")
                msp.add_arc(native(hinge), width/scale, start, stop, dxfattribs={"layer":"A-DOOR"})
            else:
                segment(a, b, "A-DOOR")
    for line in plan["railings"]:
        segment(*list(line.coords), "A-RAIL")
    for item in plan.get("furniture", ()):
        ring(item["geometry"], "A-FURN")
        center = item["geometry"].centroid
        label(item["kind"], (center.x, center.y), "A-FURN", .12)
    xmin, ymin, xmax, ymax = plan["footprint"].bounds
    for a, b, c, d, length in [
        ((xmin,ymin),(xmax,ymin),(xmin,ymin-.55),(xmax,ymin-.55),xmax-xmin),
        ((xmin,ymin),(xmin,ymax),(xmin-.55,ymin),(xmin-.55,ymax),ymax-ymin),
    ]:
        segment(a,c,"A-DIM")
        segment(b,d,"A-DIM")
        segment(c,d,"A-DIM")
        label(f"{length:.2f} m", ((c[0]+d[0])/2,(c[1]+d[1])/2), "A-DIM", .14)
    out = StringIO()
    doc.write(out)
    # Independent CAD readback: matching layers, closure, metric polygons and source units.
    read = ezdxf.read(StringIO(out.getvalue()))
    if read.units != units or read.audit().errors:
        raise ValueError("DXF audit or unit readback failed")
    actual = list(read.modelspace().query("LWPOLYLINE"))
    if len(actual) != len(expected):
        raise ValueError("DXF lost geometry")
    for entity, (layer, poly) in zip(actual, expected, strict=True):
        if not entity.closed or entity.dxf.layer != layer:
            raise ValueError("DXF layer or closure mismatch")
        restored = Polygon([((x-x0)*scale,(y-y0)*scale) for x,y in entity.get_points("xy")])
        if not restored.equals_exact(poly, tolerance=1e-7):
            raise ValueError("DXF coordinate readback mismatch")
        if layer != "SITE" and not parcel.buffer(1e-7).covers(restored):
            raise ValueError("DXF geometry leaves source site")
    return out.getvalue().encode(doc.output_encoding)
