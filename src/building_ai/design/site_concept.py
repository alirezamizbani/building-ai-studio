"""Site-first apartment concept search, separate from text-conditioned inference.

The parcel is the input geometry, not a post-generation placement target.
Searches clipped parcel envelopes, circulation axes, room allocation and
service-core carving. No regulatory setback or floor-area ratio is assumed.
"""
from collections import Counter
from dataclasses import replace
from itertools import combinations
from math import hypot

from building_ai.verification.learned_plan import check_learned_vector, verify_placement
from building_ai.verification.learned_review import review_learned

WALL_CLEARANCE_M = 0.35  # Numerical construction reserve, NOT legal setback.
SPINE_M = 1.45
MAX_LAYOUTS = 192
MAX_CHECKED = 32
MIN_AREAS = {"living": 14, "bedroom": 8, "kitchen": 6, "bathroom": 2.6, "balcony": 2}
MIN_SIDES = {"living": 2.8, "bedroom": 2.25, "kitchen": 1.75, "bathroom": 1.25, "balcony": .95}


def effective_brief(parcel, brief):
    """Derive a clearly disclosed concept target when user leaves it empty."""
    if brief.target_clear_m2 is not None:
        return brief, "USER"
    fraction = {"small": .40, "medium": .55, "large": .68}[brief.size]
    minimum_program = (18 + 11 * brief.bedrooms + 8 + 4.5 * brief.bathrooms
                       + 4 * brief.balconies + 8)
    target = min(parcel.area * .76, max(minimum_program, parcel.area * fraction))
    return replace(brief, target_clear_m2=round(target, 1)), "CONCEPT_ASSUMPTION"


def _polygon(g):
    from shapely import set_precision

    p = set_precision(g, .001)
    if p.geom_type != "Polygon" or not p.is_valid or p.is_empty or p.area < .1 or p.interiors:
        raise ValueError("Non-contiguous or holed concept region")
    return p


def _envelopes(parcel, entry, target):
    from shapely.geometry import box

    inner = _polygon(parcel.buffer(-WALL_CLEARANCE_M, join_style="mitre"))
    x0, y0, x1, y1 = inner.bounds
    width = x1 - x0
    if width < 5 or y1 - y0 < 5:
        return
    gross = target * 1.12
    seen = set()
    # Width and front yard are search variables. Clip the *actual* inner
    # parcel rather than replace it with its bounding rectangle.
    for fraction in (.60, .75, .90, 1.0):
        span = width * fraction
        if span < 5:
            continue
        for center in (entry[0], (x0 + x1) / 2, inner.centroid.x):
            left = max(x0, min(x1-span, center-span/2))
            right = left + span
            for front_offset in (.6, 1.5):
                front = max(y0, entry[1] + front_offset)
                if y1-front < 4:
                    continue
                available = inner.intersection(box(left, front, right, y1))
                if available.area < gross * .62:
                    continue
                lo, hi = front, y1
                for _ in range(18):
                    mid = (lo+hi)/2
                    if inner.intersection(box(left, front, right, mid)).area < gross:
                        lo = mid
                    else:
                        hi = mid
                try:
                    footprint = _polygon(inner.intersection(box(left, front, right, hi)).simplify(.01))
                except ValueError:
                    continue
                key = footprint.wkb
                if key not in seen:
                    seen.add(key)
                    yield footprint


def _targets(brief, area):
    """Room weights are transparent concept assumptions, not code minima."""
    roles = ["living", "kitchen", *["bedroom"]*brief.bedrooms,
             *["bathroom"]*brief.bathrooms, *["balcony"]*brief.balconies]
    base = {"living": 20, "bedroom": max(10, brief.min_bedroom_m2 or 0),
            "kitchen": max(8, brief.min_kitchen_m2 or 0), "bathroom": 4.7, "balcony": 4.3}
    weights = {"living": 2.0, "bedroom": 1.1, "kitchen": .8, "bathroom": .05, "balcony": .1}
    extra = max(0, area - sum(base[r] for r in roles))
    total_weight = sum(weights[r] for r in roles)
    return [(role, base[role] + extra*weights[role]/total_weight) for role in roles]


def _assignments(items, ratio):
    """Explore side memberships; collapse permutations of identical bedrooms."""
    ranked, seen = [], set()
    for n in range(1, len(items)):
        for group in combinations(range(len(items)), n):
            group = set(group)
            a = [item for i, item in enumerate(items) if i in group]
            b = [item for i, item in enumerate(items) if i not in group]
            key = tuple(sorted(role for role, _ in a))
            if key in seen:
                continue
            seen.add(key)
            if any(not any(r not in {"bathroom", "balcony"} for r, _ in side)
                   or sum(r == "bathroom" for r, _ in side) > sum(r not in {"bathroom", "balcony"} for r, _ in side)
                   or sum(r == "balcony" for r, _ in side) > 1 for side in (a, b)):
                continue
            share = sum(v for _, v in a) / sum(v for _, v in items)
            # Keep public functions together where possible, not a fixed family.
            separated = int(("living" in key) != ("kitchen" in key))
            ranked.append((abs(share-ratio)+.025*separated, key, a, b))
    return [(a, b) for _, _, a, b in sorted(ranked, key=lambda x: (x[0], x[1]))[:4]]


def _cut_y(region, bottom, top, amount):
    from shapely.geometry import box

    x0, _, x1, _ = region.bounds
    lo, hi = bottom, top
    for _ in range(18):
        mid = (lo+hi)/2
        if region.intersection(box(x0-1, bottom, x1+1, mid)).area < amount:
            lo = mid
        else:
            hi = mid
    return round(hi, 3)


def _carve_bath(region, edge, side, target):
    from shapely.geometry import box

    _, y0, _, y1 = region.bounds
    for width in (2.1, 1.8, 2.4):
        depth = max(1.7, min(2.8, target/width))
        xa, xb = (edge-width, edge) if side == "left" else (edge, edge+width)
        for start in (y0, y1-depth):
            bath = _polygon(box(xa, start, xb, start+depth))
            if not region.covers(bath):
                continue
            try:
                rest = _polygon(region.difference(bath))
            except ValueError:
                continue
            if rest.area >= 8 and rest.boundary.intersection(
                    box(edge-.001, y0-1, edge+.001, y1+1)).length >= 1.2:
                return rest, bath
    raise ValueError("Bathroom service bay cannot be carved beside circulation")


def _carve_balcony(region, side, target):
    """Reserve a usable facade bay instead of a thin end-of-spine strip."""
    from shapely.geometry import box

    x0, y0, x1, y1 = region.bounds
    for depth in (1.5, 1.8, 2.0):
        length = max(2.0, min(3.2, target/depth))
        xa, xb = (x0-1, x0+depth) if side == "left" else (x1-depth, x1+1)
        for start in (y1-length, y0, (y0+y1-length)/2):
            try:
                balcony = _polygon(region.intersection(box(xa, start, xb, start+length)))
                rest = _polygon(region.difference(balcony))
            except ValueError:
                continue
            a, b, c, d = balcony.bounds
            if (balcony.area >= 2.8 and min(c-a, d-b) >= 1.25 and rest.area >= 10
                    and rest.boundary.intersection(balcony.boundary).length >= 1.3):
                return rest, balcony
    raise ValueError("Balcony facade bay cannot be carved")


def _divide_side(region, items, edge, side, alternate=False):
    from shapely.geometry import box

    # Public functions near the entrance, bedrooms toward the private end.
    priority = {"living": 0, "kitchen": 1, "bedroom": 2, "balcony": 3}
    primary = sorted([(role, value) for role, value in items if role not in {"bathroom", "balcony"}],
                     key=lambda item: priority[item[0]])
    if alternate:
        primary.sort(key=lambda item: {"kitchen": 0, "living": 1, "bedroom": 2, "balcony": 3}[item[0]])
    baths = [value for role, value in items if role == "bathroom"]
    hosts = sorted([i for i, (role, _) in enumerate(primary) if role != "balcony"],
                   key=lambda i: (primary[i][0] != "bedroom", primary[i][0] != "kitchen", i))
    cores = dict(zip(hosts, baths))
    balconies = [value for role, value in items if role == "balcony"]
    facade_hosts = sorted(range(len(primary)), key=lambda i: (
        primary[i][0] != "living", i in cores, -primary[i][1]))
    facade_bays = dict(zip(facade_hosts, balconies))
    weights = [value + cores.get(i, 0) + facade_bays.get(i, 0) for i, (_, value) in enumerate(primary)]
    x0, y0, x1, y1 = region.bounds
    current = y0
    result = []
    for i, ((role, _), weight) in enumerate(zip(primary, weights, strict=True)):
        top = y1 if i == len(primary)-1 else _cut_y(
            region, current, y1, region.area * weight / sum(weights))
        if top-current < .5:
            raise ValueError("Room band too shallow")
        room = _polygon(region.intersection(box(x0-1, current, x1+1, top)))
        if i in cores:
            room, bath = _carve_bath(room, edge, side, cores[i])
            result.append(("bathroom", bath))
        if i in facade_bays:
            room, balcony = _carve_balcony(room, side, facade_bays[i])
            result.append(("balcony", balcony))
        result.append((role, room))
        current = top
    return result


def _screen(rooms, brief):
    """Cheap geometric screening before constructing CAD hosts."""
    score = 0.
    bedroom_areas = []
    for role, room in rooms:
        if role == "circulation":
            continue
        x0, y0, x1, y1 = room.bounds
        minor, major = sorted((x1-x0, y1-y0))
        requested = {"bedroom": brief.min_bedroom_m2, "kitchen": brief.min_kitchen_m2}.get(role)
        if room.area < max(MIN_AREAS[role], requested or 0) or minor < MIN_SIDES[role]:
            raise ValueError("Room cannot accommodate concept area/width")
        score += max(0, major/minor-2.2) + (1-room.area/((x1-x0)*(y1-y0)))
        if role == "bedroom":
            bedroom_areas.append(room.area)
    if len(bedroom_areas) > 1:
        score += .5*(max(bedroom_areas)-min(bedroom_areas))/max(bedroom_areas)
    return score


def _raw_vector(rooms, entry):
    """Build wall hosts from shared polygon edges, then doors and windows.

    Format is the existing vector adapter's neutral transport. The provider
    field identifies a native search, not an upstream model.
    """
    from itertools import pairwise

    from shapely import set_precision
    from shapely.geometry import LineString
    from shapely.ops import unary_union

    def pixels(coords):
        return [[float(x)*20, -float(y)*20] for x, y in coords]

    vectors = [{"room_id": i, "type": role, "polygon": pixels(p.exterior.coords[:-1])}
               for i, (role, p) in enumerate(rooms)]
    walls, railings, openings = [], [], []
    host_lines = []
    # Drop the fixed millimetre precision model before narrow boundary
    # buffers: on a fixed grid sub-grid buffers collapse to empty geometry.
    boundaries = [set_precision(p.boundary, 0) for _, p in rooms]
    bounds = unary_union(boundaries)
    owner_zones = [b.buffer(.0015) for b in boundaries]
    lines = list(bounds.geoms) if hasattr(bounds, "geoms") else [bounds]
    for line in lines:
        for a, b in pairwise(line.coords):
            part = LineString([a, b])
            if part.length < .03:
                raise ValueError("Sub-centimetric wall fragment")
            owners = [n for n, zone in enumerate(owner_zones) if zone.covers(part)]
            if not 1 <= len(owners) <= 2:
                raise ValueError("Invalid generated shared wall")
            if len(owners) == 1 and rooms[owners[0]][0] == "balcony":
                railings.append({"reference_line": pixels(part.coords)})
                continue
            host = "shared_wall" if len(owners) == 2 else "exterior_wall"
            wall = {"wall_id": f"w{len(walls)}", "reference_line": pixels(part.coords),
                    "owner_room_ids": owners, "thickness_m": .12 if len(owners) == 2 else .20, "host": host}
            walls.append(wall)
            host_lines.append((wall, part))

    def choose(owner, target, external=False, horizontal=False):
        candidates = []
        wanted = {owner} if external else {owner, target}
        for wall, line in host_lines:
            if set(wall["owner_room_ids"]) != wanted:
                continue
            if horizontal and abs(line.coords[0][1]-line.coords[-1][1]) > .001:
                continue
            candidates.append((wall, line))
        if horizontal:
            return sorted(candidates, key=lambda row: (row[1].centroid.y, abs(row[1].centroid.x-entry[0])))
        return sorted(candidates, key=lambda row: -row[1].length)

    def opening(rows, kind, owner, target, desired, minimum):
        for wall, line in rows:
            span = min(desired, line.length-.24)
            if span < minimum:
                continue
            mid = line.length/2
            segment = LineString([line.interpolate(mid-span/2), line.interpolate(mid+span/2)])
            openings.append({"type": kind, "owner_room_id": owner, "target_room_id": target,
                             "wall_id": wall["wall_id"], "host": wall["host"],
                             "reference_line": pixels(segment.coords), "width_m": segment.length})
            return True
        return False

    corridor = next(i for i, (role, _) in enumerate(rooms) if role == "circulation")
    if not opening(choose(corridor, None, external=True, horizontal=True),
                   "front_door", corridor, None, 1.0, .8):
        raise ValueError("No direct south front-door host")
    for i, (role, _) in enumerate(rooms):
        if i == corridor:
            continue
        if role == "balcony":
            attached = False
            neighbors = sorted((n for n, (r, _) in enumerate(rooms) if r not in {"balcony", "circulation", "bathroom"}),
                               key=lambda n: {"living": 0, "bedroom": 1, "kitchen": 2}[rooms[n][0]])
            for n in neighbors:
                if opening(choose(i, n), "door", i, n, .9, .7):
                    attached = True
                    break
            if not attached:
                raise ValueError("Balcony lacks a usable adjacent room")
        elif not opening(choose(i, corridor), "door", i, corridor, .9, .7):
            raise ValueError("Room lacks independent circulation access")
        if role != "balcony":
            opening(choose(i, None, external=True), "window", i, None,
                    .75 if role == "bathroom" else 1.8, .45 if role == "bathroom" else .85)
    return {"schema_version": "1.0", "coordinate_system": "raw_canvas_px",
            "pixel_to_meter": .05, "rooms": vectors, "walls": walls,
            "openings": openings, "railings": railings, "provider": "SITE_NATIVE"}


def generate_site_concepts(parcel, entry, requested):
    """Return up to three independently checked and materially distinct options."""
    from shapely.geometry import Point, box

    if not parcel.is_valid or not parcel.buffer(1e-7).covers(Point(entry)):
        raise ValueError("Entry must be within confirmed parcel")
    brief, target_basis = effective_brief(parcel, requested)
    proposals = []
    rejected = Counter()
    layouts = 0
    envelopes = list(_envelopes(parcel, entry, brief.target_clear_m2))
    # Visit a spread of aspect ratios before spending the full search budget.
    envelopes.sort(key=lambda p: (p.bounds[2]-p.bounds[0])/(p.bounds[3]-p.bounds[1]))
    if len(envelopes) > 12:
        envelopes = [envelopes[round(i*(len(envelopes)-1)/11)] for i in range(12)]
    for footprint in envelopes:
        start_layout = layouts
        x0, y0, x1, y1 = footprint.bounds
        for center in (entry[0], (x0+x1)/2, x0+.38*(x1-x0), x0+.62*(x1-x0)):
            edge_l, edge_r = round(center-SPINE_M/2, 3), round(center+SPINE_M/2, 3)
            if edge_l-x0 < 1.95 or x1-edge_r < 1.95:
                continue
            try:
                left = _polygon(footprint.intersection(box(x0-1, y0-1, edge_l, y1+1)))
                right = _polygon(footprint.intersection(box(edge_r, y0-1, x1+1, y1+1)))
                spine = _polygon(footprint.intersection(box(edge_l, y0-1, edge_r, y1+1)))
            except ValueError:
                continue
            items = _targets(brief, (left.area+right.area)*.93)
            for a, b in _assignments(items, left.area/(left.area+right.area))[:2]:
                for alternate in (False, True):
                    layouts += 1
                    try:
                        rooms = [("circulation", spine), *_divide_side(left, a, edge_l, "left", alternate),
                                 *_divide_side(right, b, edge_r, "right", alternate)]
                        score = _screen(rooms, brief)
                        error = abs(footprint.area*.90 - brief.target_clear_m2)/brief.target_clear_m2
                        score += 12*error + 2*spine.area/footprint.area
                        proposals.append((score, rooms, footprint))
                    except ValueError as exc:
                        rejected[str(exc)] += 1
                    if layouts >= MAX_LAYOUTS or layouts-start_layout >= 16:
                        break
                if layouts >= MAX_LAYOUTS or layouts-start_layout >= 16:
                    break
            if layouts >= MAX_LAYOUTS or layouts-start_layout >= 16:
                break
        if layouts >= MAX_LAYOUTS:
            break
    accepted = []
    for _, rooms, footprint in sorted(proposals, key=lambda item: item[0])[:MAX_CHECKED]:
        try:
            raw = _raw_vector(rooms, entry)
            plan = check_learned_vector(raw, bedrooms=brief.bedrooms, bathrooms=brief.bathrooms, balconies=brief.balconies)
            front = plan["front"][1].centroid
            plan["placement"] = {"rotation_deg": 0, "offset_m": [0, 0],
                                 "requested_entry_m": list(entry), "entry_shift_m": hypot(front.x-entry[0], front.y-entry[1])}
            gate = verify_placement(parcel, plan)
            review = review_learned(plan, parcel, brief)
            clear_score = _screen(list(plan["rooms"].values()), brief)
            if review["rooms_requiring_bedroom_transit"]:
                raise ValueError("Private bedroom transit is not allowed in site-first design")
            ratio = sum(p.area for role, p in plan["rooms"].values() if role == "circulation")/gate["clear_area_m2"]
            if ratio > .28:
                raise ValueError("Excessive circulation in site-first concept")
            measured = {}
            for role, p in plan["rooms"].values():
                measured.setdefault(role, []).append(p)
            targets = {}
            for role, area in _targets(brief, gate["clear_area_m2"]*(1-ratio)):
                targets.setdefault(role, []).append(area)
            balance = []
            for role, values in targets.items():
                actual = sorted(p.area for p in measured[role])
                for expected, area in zip(sorted(values), actual, strict=True):
                    balance.append({"role": role, "target_m2": expected, "actual_m2": area})
            balance_error = sum(abs(p["target_m2"]-p["actual_m2"]) for p in balance)/gate["clear_area_m2"]
            public_separation = measured["living"][0].distance(measured["kitchen"][0])
            private_depth = sum(p.centroid.y for p in measured["bedroom"])/len(measured["bedroom"])
            privacy_penalty = max(0., measured["living"][0].centroid.y-private_depth)
            nonrectangular = any(p.area < (p.bounds[2]-p.bounds[0])*(p.bounds[3]-p.bounds[1])-.02
                                 for role, p in rooms if role != "bathroom")
            quality = (len(review["rooms_without_direct_exterior_window"]), round(
                review["target_absolute_error_m2"]/brief.target_clear_m2*12 + clear_score + ratio*2
                + balance_error*6 + public_separation*.15 + privacy_penalty*.2, 5),
                plan["placement"]["entry_shift_m"])
            accepted.append((quality, raw, plan, gate, review, {
                "target_basis": target_basis, "effective_target_clear_m2": brief.target_clear_m2,
                "construction_reserve_m": WALL_CLEARANCE_M, "circulation_ratio": ratio,
                "nonrectangular_room_regions": nonrectangular,
                "envelope_centerline_area_m2": footprint.area,
                "room_shape_penalty": clear_score, "room_area_balance_error": balance_error,
                "room_area_balance": balance, "living_kitchen_separation_m": public_separation,
                "bedroom_depth_proxy_m": private_depth, "parcel_geometry_used_before_room_generation": True}))
        except (ValueError, KeyError, TypeError, ArithmeticError) as exc:
            rejected[str(exc)] += 1
    # Multiple near-identical offsets do not count as diverse proposals.
    from building_ai.verification.learned_review import candidate_identity

    options, identities, structures = [], set(), set()
    for _, raw, plan, gate, review, design in sorted(accepted, key=lambda item: item[0]):
        identity = candidate_identity(plan)
        shape_key = tuple(sorted((role, round(p.area, 0), round(p.bounds[2]-p.bounds[0], 1),
                                  round(p.bounds[3]-p.bounds[1], 1)) for role, p in plan["rooms"].values()))
        if identity in identities or shape_key in structures:
            continue
        identities.add(identity)
        structures.add(shape_key)
        options.append((raw, plan, gate, review, design))
        if len(options) == 3:
            break
    return options, {"layouts_considered": layouts, "prechecked_layouts": len(proposals),
                     "independently_checked": min(len(proposals), MAX_CHECKED),
                     "valid_layouts": len(accepted), "rejections": dict(rejected),
                     "target_basis": target_basis, "effective_target_clear_m2": brief.target_clear_m2}
