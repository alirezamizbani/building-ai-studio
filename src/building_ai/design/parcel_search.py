"""Exact-grid south-anchored rectangular footprint search in a parcel polygon."""
from decimal import ROUND_CEILING, ROUND_FLOOR

from shapely.geometry import Polygon, box


def footprint_rows(brief):
    q = brief.grid_m
    polygon = Polygon(brief.site_binding.parcel_vertices_m)
    if not polygon.is_valid:
        return []
    nx, ny = (int(v/q) for v in (brief.project.site.width_m, brief.project.site.length_m))
    half = brief.entry_clear_width_m/2 + brief.exterior_wall_m
    entry_left = int(((brief.entry_center.x-half)/q).to_integral_value(rounding=ROUND_FLOOR))
    entry_right = int(((brief.entry_center.x+half)/q).to_integral_value(rounding=ROUND_CEILING))
    y = brief.entry_center.y
    ny -= int(y/q)
    heights = []
    for x in range(nx):
        lo, hi = 0, ny+1
        while hi-lo > 1:
            mid = (lo+hi)//2
            if polygon.covers(box(float(x*q), float(y), float((x+1)*q), float(y+mid*q))):
                lo = mid
            else:
                hi = mid
        heights.append(lo)
    minimum = int(2*brief.exterior_wall_m/q)+1
    rows = []
    for left in range(min(nx, entry_left+1)):
        cap = ny
        for right in range(left+1, nx+1):
            cap = min(cap, heights[right-1])
            if cap < minimum:
                break
            if right >= entry_right and right-left >= minimum:
                rows.append((left, right, cap))
    return rows
