"""Noncanonical screen drawing: only accepted metric vectors, no color-filled rooms."""
from html import escape
from math import cos, radians, sin

from .plan_files import _svg_path, components, shape, wall_material


def draw_screen(parcel, walls, rooms, openings, width, height, *, railings=(), swings=(), furniture=()):
    """Transparent metric SVG; matching world frame for every layer."""
    w, h = float(width), float(height)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-0.7 -0.8 {w+1.4} {h+2.1}">',
        '<title>Concept plan · local XY metres</title>',
        f'<g transform="translate(0 {h}) scale(1 -1)">',
        f'<path d="{_svg_path(parcel)}" fill="none" stroke="#78c9bc" stroke-width=".045"/>',
    ]
    for wall in components(walls):
        if wall.geom_type == "Polygon":
            parts.append(f'<path d="{_svg_path(wall)}" fill="#c6d3db" stroke="#eef4f7" stroke-width=".015" fill-rule="evenodd"/>')
    for line, kind in openings:
        coords = list(line.coords)
        a, b = coords[0], coords[-1]
        if kind == "window":
            parts.append(f'<path d="M {a[0]},{a[1]} L {b[0]},{b[1]}" stroke="#83cee1" stroke-width=".075" fill="none"/>')
        else:
            parts.append(f'<path d="M {a[0]},{a[1]} L {b[0]},{b[1]}" stroke="#e1c89b" stroke-width=".035" fill="none"/>')
    for hinge, end, radius, start, stop in swings:
        a, b = [(hinge[0]+radius*cos(radians(deg)), hinge[1]+radius*sin(radians(deg)))
                for deg in (start, stop)]
        parts.append(f'<path d="M {hinge[0]},{hinge[1]} L {end[0]},{end[1]} M {a[0]},{a[1]} A {radius},{radius} 0 0 1 {b[0]},{b[1]}" stroke="#e1c89b" stroke-width=".025" fill="none"/>')
    for line in railings:
        coords = " ".join(f"{x},{y}" for x, y in line.coords)
        parts.append(f'<polyline points="{coords}" fill="none" stroke="#c6d3db" stroke-width=".035" stroke-dasharray=".1 .08"/>')
    for item in furniture:
        parts.append(f'<path d="{_svg_path(item["geometry"])}" fill="#6ba2b512" stroke="#91b8c5" stroke-width=".035"/>')
    parts.append("</g>")
    for item in furniture:
        p = item["geometry"].centroid
        parts.append(f'<text x="{p.x}" y="{h-p.y+.07}" fill="#91b8c5" text-anchor="middle" font-family="sans-serif" font-size=".18">{escape(item["kind"])}</text>')
    for label, polygon in rooms:
        p = polygon.representative_point()
        parts.append(f'<text x="{p.x}" y="{h-p.y-.12}" fill="#f3f5f8" text-anchor="middle" font-family="sans-serif" font-size=".32" paint-order="stroke" stroke="#16232d" stroke-width=".065">{escape(label)}</text>')
        parts.append(f'<text x="{p.x}" y="{h-p.y+.23}" fill="#d0dce3" text-anchor="middle" font-family="sans-serif" font-size=".25" paint-order="stroke" stroke="#16232d" stroke-width=".055">{polygon.area:.1f} m²</text>')
    parts.append("</svg>")
    return ("\n".join(parts)+"\n").encode()


def render_cad_preview(plan):
    from shapely.geometry import LineString

    openings = []
    for access in plan.floor.accesses:
        x0, y0, x1, y1 = shape(access.opening).bounds
        if x1-x0 >= y1-y0:
            line = LineString([(x0, (y0+y1)/2), (x1, (y0+y1)/2)])
        else:
            line = LineString([((x0+x1)/2, y0), ((x0+x1)/2, y1)])
        openings.append((line, "door"))
    return draw_screen(shape(plan.site_boundary), wall_material(plan),
                       [(s.label, shape(s.boundary)) for s in plan.floor.spaces],
                       openings, plan.project.site.width_m, plan.project.site.length_m)
