"""Rigid placement of a learned nonrectangular vector plan on confirmed parcel."""
from math import ceil, floor


def place_learned(parcel, proposal, entry):
    from shapely.affinity import rotate, translate
    from shapely.geometry import LineString, Point
    from shapely.prepared import prep

    px, py, ex, ey = parcel.bounds
    prepared = prep(parcel)
    prepared_approach = prep(parcel.buffer(1e-7))
    if not prepared_approach.covers(Point(entry)):
        raise ValueError("Selected entrance lies outside the confirmed polygon")
    owner, front_line, thickness = proposal["front"]
    best = None
    q = .25
    # Four rotations. No distortion, resizing, trimming, phantom room or fallback.
    for angle in (0, 90, 180, 270):
        shape = rotate(proposal["footprint"], angle, origin=(0, 0))
        front = rotate(front_line, angle, origin=(0, 0))
        if abs(front.coords[1][1]-front.coords[0][1]) > .002:
            continue
        midpoint = front.centroid
        south = Point(midpoint.x, midpoint.y-thickness/2-.025)
        north = Point(midpoint.x, midpoint.y+thickness/2+.025)
        if shape.covers(south) or not shape.covers(north):
            continue
        x0, y0, x1, y1 = shape.bounds
        shifts = [(ix*q, iy*q) for ix in range(ceil((px-x0)/q), floor((ex-x1)/q)+1)
                  for iy in range(ceil((py-y0)/q), floor((ey-y1)/q)+1)]
        shifts.sort(key=lambda t: ((midpoint.x+t[0]-entry[0])**2+(midpoint.y+t[1]-entry[1])**2, t))
        for dx, dy in shifts:
            cost = (midpoint.x+dx-entry[0])**2+(midpoint.y+dy-entry[1])**2
            if best is not None and cost >= best[0]:
                break
            candidate = translate(shape, dx, dy)
            if not prepared.covers(candidate):
                continue
            # A door near the requested entrance is not enough: a direct
            # exterior approach must stay in the actual (possibly concave)
            # parcel and must not cross any portion of the building.
            path = LineString([(south.x+dx, south.y+dy), entry])
            if not prepared_approach.covers(path) or path.intersects(candidate):
                continue
            best = cost, angle, dx, dy
            break
    if best is None:
        raise ValueError("No undistorted south-accessible placement in the confirmed polygon")
    cost, angle, dx, dy = best

    def transform(g):
        return translate(rotate(g, angle, origin=(0, 0)), dx, dy)

    return {**proposal, "rooms": {n: (role, transform(p)) for n, (role, p) in proposal["rooms"].items()},
            "footprint": transform(proposal["footprint"]), "walls": transform(proposal["walls"]),
            "openings": [(transform(l), k, t, a, b) for l, k, t, a, b in proposal["openings"]],
            "railings": [transform(l) for l in proposal["railings"]],
            "front": (owner, transform(front_line), thickness),
            "placement": {"rotation_deg": angle, "offset_m": [dx, dy], "entry_shift_m": cost**.5, "requested_entry_m": list(entry)}}
