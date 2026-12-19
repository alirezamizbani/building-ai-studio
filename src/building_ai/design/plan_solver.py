"""Small CP-SAT adapter for three explicit orthogonal topology families.

No third-party floor-planning source is copied. Dimensions are solver outputs,
not fitted coordinates; all resulting polygons require independent acceptance.
"""

import hashlib
import json
import math
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal
from fractions import Fraction

from building_ai.building_model.brief import PlanBrief
from building_ai.building_model.plan import (
    Access,
    Adjacency,
    Boundary,
    BuildingPlan,
    DesignVersion,
    Floor,
    Space,
    rectangle,
    stable_id,
)
from building_ai.contracts.elements import ElementRecord, RelationRecord
from building_ai.contracts.geometry import Point2D, Polygon2D

from .topology import decode_family

FAMILIES = ("horizontal_services_north", "vertical_spine", "horizontal_kitchen_north")
EXPLORATION_FAMILY = "horizontal_split_bedrooms"
SUPPORTED_FAMILIES = (*FAMILIES, EXPLORATION_FAMILY)


def _area_objective_terms(grid_m, targets, domains):
    """Exact integer coefficients for sum of absolute physical area deviations."""
    ratios = [Fraction(target) / Fraction(grid_m) ** 2 for target in targets]
    common = math.lcm(*(ratio.denominator for ratio in ratios))
    # Conservative backend integer-range guard, not a design tolerance.
    limit = (1 << 60) - 1
    terms = []
    total_bound = 0
    for ratio, (low, high) in zip(ratios, domains, strict=True):
        numerator, denominator = ratio.numerator, ratio.denominator
        weight = common // denominator
        activity = abs(numerator) + denominator * max(abs(low), abs(high))
        bound = max(
            abs(denominator * low - numerator),
            abs(denominator * high - numerator),
        )
        total_bound += weight * bound
        if max(activity, weight, total_bound) > limit:
            raise ValueError("Exact area objective exceeds supported integer range")
        terms.append((numerator, denominator, weight, bound))
    return terms


def solve(brief: PlanBrief, family: str, *, parent_version_id: str | None = None):
    from ortools.sat.python import cp_model

    generated_groups = decode_family(family)
    if family not in SUPPORTED_FAMILIES and generated_groups is None:
        raise ValueError("Unknown topology family")
    q = brief.grid_m
    o, t, c = (
        int(v / q)
        for v in (
            brief.exterior_wall_m,
            brief.partition_m,
            brief.corridor_clear_width_m,
        )
    )
    width, height = brief.project.site.width_m, brief.project.site.length_m
    max_w, max_h = int(width / q) - 2 * o, int((height - brief.entry_center.y) / q) - 2 * o
    w, h = max_w, max_h
    if w <= 0 or h <= 0:
        return {
            "status": "INFEASIBLE",
            "family": family,
            "scope": "Explicit envelope cannot contain exterior walls",
        }, None
    q2 = Fraction(q) ** 2
    domains = [
        (math.ceil(Fraction(rule.min_area_m2) / q2),
         min(math.floor(Fraction(rule.max_area_m2) / q2), w * h))
        for rule in brief.spaces
    ]
    if any(low > high for low, high in domains):
        return {"status": "INFEASIBLE", "family": family,
                "scope": "No representable area in this finite grid/envelope"}, None
    try:
        terms = _area_objective_terms(q, [rule.target_area_m2 for rule in brief.spaces], domains)
    except ValueError as error:
        return {"status": "MODEL_INVALID", "family": family, "scope": str(error)}, None
    m = cp_model.CpModel()
    polygon = brief.layout_strategy == "POLYGON_SEARCH"
    compact = brief.layout_strategy in {"COMPACT_SEARCH", "POLYGON_SEARCH"}
    x_offset = 0
    if compact:
        # Footprint size is a decision, not a forced fill of the entire site.
        w = m.NewIntVar(1, max_w, "footprint_width_clear")
        h = m.NewIntVar(1, max_h, "footprint_length_clear")
    if polygon:
        from .parcel_search import footprint_rows

        rows_allowed = footprint_rows(brief)
        if not rows_allowed:
            return {"status": "INFEASIBLE", "family": family,
                    "scope": "No south-accessible footprint on parcel grid"}, None
        x_offset = m.NewIntVar(0, max_w, "footprint_x")
        right_edge = m.NewIntVar(1, max_w + 2 * o, "footprint_right")
        cap = m.NewIntVar(1, max_h + 2 * o, "parcel_height_cap")
        m.Add(right_edge == x_offset + w + 2 * o)
        m.AddAllowedAssignments([x_offset, right_edge, cap], rows_allowed)
        m.Add(h + 2 * o <= cap)
    variables, areas, penalties = {}, {}, []
    rows = []
    vertical = family == "vertical_spine"
    if vertical:
        lo, hi = m.NewIntVar(0, max_w, "left"), m.NewIntVar(0, max_w, "right")
        m.Add(lo + hi + c + 2 * t == w)
        groups = (("living", "kitchen"), ("bedroom_a", "bedroom_b", "bathroom"))
        for group, band_width, xx in (
            (groups[0], lo, x_offset + o),
            (groups[1], hi, x_offset + o + lo + 2 * t + c),
        ):
            heights = [m.NewIntVar(1, max_h, role + "_height") for role in group]
            m.Add(sum(heights) + (len(group) - 1) * t == h)
            yy = o
            for role, rh in zip(group, heights, strict=True):
                variables[role] = (xx, yy, band_width, rh)
                yy = yy + rh + t
            rows.append((group, heights, xx, band_width))
        variables["circulation"] = (x_offset + o + lo + t, o, c, h)
        entry_role = "circulation"
    else:
        south, north = m.NewIntVar(1, max_h, "south"), m.NewIntVar(1, max_h, "north")
        m.Add(south + north + c + 2 * t == h)
        groups = (
            (("living", "kitchen"), ("bedroom_a", "bedroom_b", "bathroom"))
            if family == FAMILIES[0]
            else (("living", "bathroom"), ("bedroom_a", "bedroom_b", "kitchen"))
        )
        if family == EXPLORATION_FAMILY:
            groups = (("living", "kitchen"), ("bedroom_a", "bathroom", "bedroom_b"))
        if generated_groups is not None:
            groups = generated_groups
        for group, band_height, yy in (
            (groups[0], south, o),
            (groups[1], north, o + south + c + 2 * t),
        ):
            widths = [m.NewIntVar(1, max_w, role + "_width") for role in group]
            m.Add(sum(widths) + (len(group) - 1) * t == w)
            xx = x_offset + o
            for role, rw in zip(group, widths, strict=True):
                variables[role] = (xx, yy, rw, band_height)
                xx = xx + rw + t
            rows.append((group, widths, yy, band_height))
        variables["circulation"] = (x_offset + o, o + south + t, w, c)
        entry_role = "living"
    for rule, (low, high), (numerator, denominator, weight, bound) in zip(
        brief.spaces, domains, terms, strict=True
    ):
        _, _, rw, rh = variables[rule.role]
        minimum = math.ceil(rule.min_side_m / q)
        m.Add(rw >= minimum)
        m.Add(rh >= minimum)
        if rule.role != "circulation":
            m.Add((rh if vertical else rw) >= math.ceil(brief.door_clear_width_m / q))
        aspect = Fraction(rule.max_aspect)
        m.Add(rw * aspect.denominator <= rh * aspect.numerator)
        m.Add(rh * aspect.denominator <= rw * aspect.numerator)
        area = m.NewIntVar(low, high, rule.role + "_area")
        m.AddMultiplicationEquality(area, [rw, rh])
        areas[rule.role] = area
        deviation = m.NewIntVar(0, bound, rule.role + "_target_deviation")
        m.AddAbsEquality(deviation, denominator * area - numerator)
        penalties.append(weight * deviation)
    ex, ey, ew, _ = variables[entry_role]
    left = (brief.entry_center.x - brief.entry_clear_width_m / 2) / q
    right = (brief.entry_center.x + brief.entry_clear_width_m / 2) / q
    m.Add(ex <= int(left.to_integral_value(rounding=ROUND_FLOOR)))
    m.Add(ex + ew >= int(right.to_integral_value(rounding=ROUND_CEILING)))
    m.Add(ey == o)
    m.Minimize(sum(penalties))
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = 0
    solver.parameters.max_time_in_seconds = brief.solve_seconds_per_family
    status = solver.Solve(m)
    result = {
        "family": family,
        "status": solver.StatusName(status),
        "scope": "This topology family, exact input constraints and finite grid only",
        "wall_time_seconds": solver.WallTime(),
        "branches": solver.NumBranches(),
        "conflicts": solver.NumConflicts(),
        "workers": 1,
    }
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return result, None
    if compact:
        width = Decimal(solver.Value(w) + 2 * o) * q
        height = Decimal(solver.Value(h) + 2 * o) * q
    base_x = Decimal(solver.Value(x_offset)) * q
    end_x = base_x + width
    rects = {}
    for role, (x, y, rw, rh) in variables.items():
        values = [Decimal(solver.Value(v)) * q for v in (x, y, rw, rh)]
        xx, yy, ww, hh = values
        rects[role] = (xx, yy, xx + ww, yy + hh)
    walls = [
        ("exterior_w", (base_x, Decimal(0), base_x + brief.exterior_wall_m, height)),
        ("exterior_e", (end_x - brief.exterior_wall_m, Decimal(0), end_x, height)),
        (
            "exterior_s",
            (
                base_x + brief.exterior_wall_m,
                Decimal(0),
                end_x - brief.exterior_wall_m,
                brief.exterior_wall_m,
            ),
        ),
        (
            "exterior_n",
            (
                base_x + brief.exterior_wall_m,
                height - brief.exterior_wall_m,
                end_x - brief.exterior_wall_m,
                height,
            ),
        ),
    ]
    circ = rects["circulation"]
    if vertical:
        walls.extend(
            [
                (
                    "spine_w",
                    (
                        circ[0] - brief.partition_m,
                        brief.exterior_wall_m,
                        circ[0],
                        height - brief.exterior_wall_m,
                    ),
                ),
                (
                    "spine_e",
                    (
                        circ[2],
                        brief.exterior_wall_m,
                        circ[2] + brief.partition_m,
                        height - brief.exterior_wall_m,
                    ),
                ),
            ]
        )
    else:
        walls.extend(
            [
                (
                    "spine_s",
                    (
                        base_x + brief.exterior_wall_m,
                        circ[1] - brief.partition_m,
                        end_x - brief.exterior_wall_m,
                        circ[1],
                    ),
                ),
                (
                    "spine_n",
                    (
                        base_x + brief.exterior_wall_m,
                        circ[3],
                        end_x - brief.exterior_wall_m,
                        circ[3] + brief.partition_m,
                    ),
                ),
            ]
        )
    for group in groups:
        for role in group[:-1]:
            x0, y0, x1, y1 = rects[role]
            gap = (
                (x0, y1, x1, y1 + brief.partition_m)
                if vertical
                else (x1, y0, x1 + brief.partition_m, y1)
            )
            walls.append(("divider_after_" + role, gap))
    ybase = brief.entry_center.y
    if ybase:
        rects = {role: (a, b+ybase, c, d+ybase) for role, (a, b, c, d) in rects.items()}
        walls = [(role, (a, b+ybase, c, d+ybase)) for role, (a, b, c, d) in walls]
    model = _assemble(brief, family, rects, walls, entry_role, parent_version_id, footprint=(width, height), footprint_x=base_x)
    result["objective_area_deviation_m2"] = str(sum(
        abs(Decimal(solver.Value(areas[rule.role])) * q * q - rule.target_area_m2)
        for rule in brief.spaces
    ))
    return result, model


def _assemble(brief, family, rects, walls, entry_role, parent, *, footprint=None, footprint_x=Decimal(0)):
    pid = brief.project.project_id

    def element(kind, key, geometry_ref=None):
        return ElementRecord(
            element_id=stable_id(pid, kind, key),
            element_kind=kind,
            geometry_ref=geometry_ref,
        )

    def boundary(key, rect):
        return Boundary(
            element=element("building.boundary", key), polygon=rectangle(*rect)
        )

    spaces = []
    for rule in brief.spaces:
        b = boundary("space:" + rule.role, rects[rule.role])
        spaces.append(
            Space(
                element=element("building.space", rule.role, b.element.element_id),
                role=rule.role,
                label=rule.label,
                boundary=b,
            )
        )
    ids = {s.role: s.element.element_id for s in spaces}
    accesses, adjacencies = [], []
    cx0, cy0, cx1, cy1 = rects["circulation"]
    for rule in brief.spaces:
        if rule.role == "circulation":
            continue
        x0, y0, x1, y1 = rects[rule.role]
        half = brief.door_clear_width_m / 2
        if family == "vertical_spine":
            mid = (y0 + y1) / 2
            wall = (x1, y0, cx0, y1) if x1 <= cx0 else (cx1, y0, x0, y1)
            opening = (wall[0], mid - half, wall[2], mid + half)
        else:
            mid = (x0 + x1) / 2
            wall = (x0, y1, x1, cy0) if y1 <= cy0 else (x0, cy1, x1, y0)
            opening = (mid - half, wall[1], mid + half, wall[3])
        relation = {
            "source_element_id": ids[rule.role],
            "target_element_id": ids["circulation"],
        }
        adjacencies.append(
            Adjacency(
                relation=RelationRecord(
                    relation_id=stable_id(pid, "adjacency", rule.role),
                    relation_kind="building.adjacency",
                    **relation,
                ),
                interface=boundary("interface:" + rule.role, wall),
            )
        )
        accesses.append(
            Access(
                relation=RelationRecord(
                    relation_id=stable_id(pid, "access", rule.role),
                    relation_kind="building.access",
                    **relation,
                ),
                opening=boundary("opening:" + rule.role, opening),
                clear_width_m=brief.door_clear_width_m,
            )
        )
    half = brief.entry_clear_width_m / 2
    entry = (
        brief.entry_center.x - half,
        brief.entry_center.y,
        brief.entry_center.x + half,
        brief.entry_center.y + brief.exterior_wall_m,
    )
    accesses.append(
        Access(
            relation=RelationRecord(
                relation_id=stable_id(pid, "access", "entry"),
                relation_kind="building.access",
                source_element_id=brief.project.site.site_id,
                target_element_id=ids[entry_role],
            ),
            opening=boundary("opening:entry", entry),
            clear_width_m=brief.entry_clear_width_m,
            exterior=True,
        )
    )
    whole = (
        Decimal(0),
        Decimal(0),
        brief.project.site.width_m,
        brief.project.site.length_m,
    )
    brief_hash = hashlib.sha256(brief.model_dump_json().encode()).hexdigest()
    signature = json.dumps(
        {k: [str(v) for v in values] for k, values in sorted(rects.items())},
        sort_keys=True,
    )
    version = stable_id(
        pid, "design_version", family + brief_hash + signature + str(parent)
    )
    site = boundary("site", whole)
    if brief.site_binding and brief.site_binding.parcel_vertices_m is not None:
        site = Boundary(element=site.element, polygon=Polygon2D(vertices=tuple(
            Point2D(x=x, y=y) for x, y in brief.site_binding.parcel_vertices_m)))
    return BuildingPlan(
        project=brief.project,
        site_boundary=site,
        floor=Floor(
            element=element("building.floor", "ground"),
            elevation_m=brief.floor_elevation_m,
            boundary=boundary("floor", (footprint_x, brief.entry_center.y, footprint_x + footprint[0], brief.entry_center.y + footprint[1]) if footprint else whole),
            spaces=tuple(spaces),
            walls=tuple(boundary(name, coordinates) for name, coordinates in walls),
            adjacencies=tuple(adjacencies),
            accesses=tuple(accesses),
        ),
        design_version=DesignVersion(
            version_id=version, parent_version_id=parent, label=family
        ),
        family=family,
        brief_sha256=brief_hash,
    )

