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

from .topology_search import decode_family

FAMILIES = ("horizontal_services_north", "vertical_spine", "horizontal_kitchen_north")
EXPLORATION_FAMILY = "horizontal_split_bedrooms"
SUPPORTED_FAMILIES = (*FAMILIES, EXPLORATION_FAMILY)


def solve(brief: PlanBrief, family: str, *, parent_version_id: str | None = None):
    from ortools.sat.python import cp_model

    generated = family.startswith("search-") and brief.layout_strategy == "EXPLORE"
    if generated:
        vertical, proposed_groups, direct = decode_family(family)
    elif family in SUPPORTED_FAMILIES:
        vertical, proposed_groups, direct = family == "vertical_spine", None, False
    else:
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
    w, h = int(width / q) - 2 * o, int(height / q) - 2 * o
    if w <= 0 or h <= 0:
        return {
            "status": "INFEASIBLE",
            "family": family,
            "scope": "Explicit envelope cannot contain exterior walls",
        }, None
    m = cp_model.CpModel()
    variables, areas, penalties = {}, {}, []
    rows = []
    compactness, area_bounds = [], []
    if vertical:
        lo, hi = m.NewIntVar(0, w, "left"), m.NewIntVar(0, w, "right")
        m.Add(lo + hi + c + 2 * t == w)
        groups = proposed_groups or (("living", "kitchen"), ("bedroom_a", "bedroom_b", "bathroom"))
        for group, band_width, xx in (
            (groups[0], lo, o),
            (groups[1], hi, o + lo + 2 * t + c),
        ):
            heights = [m.NewIntVar(1, h, role + "_height") for role in group]
            m.Add(sum(heights) + (len(group) - 1) * t == h)
            yy = o
            for role, rh in zip(group, heights, strict=True):
                variables[role] = (xx, yy, band_width, rh)
                yy = yy + rh + t
            rows.append((group, heights, xx, band_width))
        variables["circulation"] = (o + lo + t, o, c, h)
        entry_role = "circulation"
    else:
        south, north = m.NewIntVar(1, h, "south"), m.NewIntVar(1, h, "north")
        m.Add(south + north + c + 2 * t == h)
        groups = (
            (("living", "kitchen"), ("bedroom_a", "bedroom_b", "bathroom"))
            if family == FAMILIES[0]
            else (("living", "bathroom"), ("bedroom_a", "bedroom_b", "kitchen"))
        )
        if family == EXPLORATION_FAMILY:
            groups = (("living", "kitchen"), ("bedroom_a", "bathroom", "bedroom_b"))
        if proposed_groups is not None:
            groups = proposed_groups
        for group, band_height, yy in (
            (groups[0], south, o),
            (groups[1], north, o + south + c + 2 * t),
        ):
            widths = [m.NewIntVar(1, w, role + "_width") for role in group]
            m.Add(sum(widths) + (len(group) - 1) * t == w)
            xx = o
            for role, rw in zip(group, widths, strict=True):
                variables[role] = (xx, yy, rw, band_height)
                xx = xx + rw + t
            rows.append((group, widths, yy, band_height))
        variables["circulation"] = (o, o + south + t, w, c)
        entry_role = "living"
    for rule in brief.spaces:
        _, _, rw, rh = variables[rule.role]
        minimum = math.ceil(rule.min_side_m / q)
        m.Add(rw >= minimum)
        m.Add(rh >= minimum)
        if rule.role != "circulation":
            m.Add((rh if vertical else rw) >= math.ceil(brief.door_clear_width_m / q))
        aspect = Fraction(rule.max_aspect)
        m.Add(rw * aspect.denominator <= rh * aspect.numerator)
        m.Add(rh * aspect.denominator <= rw * aspect.numerator)
        low = math.ceil(rule.min_area_m2 / (q * q))
        high = math.floor(rule.max_area_m2 / (q * q))
        area = m.NewIntVar(low, high, rule.role + "_area")
        m.AddMultiplicationEquality(area, [rw, rh])
        areas[rule.role] = area
        deviation = m.NewIntVar(0, max(high, low), rule.role + "_target_deviation")
        m.AddAbsEquality(deviation, area - int(rule.target_area_m2 / (q * q)))
        penalties.append(deviation)
        area_bounds.append(max(high, low))
        if generated and rule.role != "circulation":
            imbalance = m.NewIntVar(0, max(w, h), rule.role + "_side_imbalance")
            m.AddAbsEquality(imbalance, rw - rh)
            compactness.append(imbalance)
        if direct and rule.role in {"living", "kitchen"}:
            m.Add((rw if vertical else rh) >= math.ceil(brief.door_clear_width_m / q))
    ex, ey, ew, _ = variables[entry_role]
    left = (brief.entry_center.x - brief.entry_clear_width_m / 2) / q
    right = (brief.entry_center.x + brief.entry_clear_width_m / 2) / q
    m.Add(ex <= int(left.to_integral_value(rounding=ROUND_FLOOR)))
    m.Add(ex + ew >= int(right.to_integral_value(rounding=ROUND_CEILING)))
    m.Add(ey == o)
    # Integer lexicographic objective: no arbitrary unit mixing. For new
    # hypotheses compactness dominates area target deviation, both subject to
    # the original hard dimensional/program constraints. Baseline unchanged.
    if generated:
        m.Minimize((sum(area_bounds) + 1) * sum(compactness) + sum(penalties))
    else:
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
    rects = {}
    for role, (x, y, rw, rh) in variables.items():
        values = [Decimal(solver.Value(v)) * q for v in (x, y, rw, rh)]
        xx, yy, ww, hh = values
        rects[role] = (xx, yy, xx + ww, yy + hh)
    walls = [
        ("exterior_w", (Decimal(0), Decimal(0), brief.exterior_wall_m, height)),
        ("exterior_e", (width - brief.exterior_wall_m, Decimal(0), width, height)),
        (
            "exterior_s",
            (
                brief.exterior_wall_m,
                Decimal(0),
                width - brief.exterior_wall_m,
                brief.exterior_wall_m,
            ),
        ),
        (
            "exterior_n",
            (
                brief.exterior_wall_m,
                height - brief.exterior_wall_m,
                width - brief.exterior_wall_m,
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
                        brief.exterior_wall_m,
                        circ[1] - brief.partition_m,
                        width - brief.exterior_wall_m,
                        circ[1],
                    ),
                ),
                (
                    "spine_n",
                    (
                        brief.exterior_wall_m,
                        circ[3],
                        width - brief.exterior_wall_m,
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
    model = _assemble(brief, family, rects, walls, entry_role, parent_version_id, vertical=vertical, direct=direct)
    result["objective_area_deviation_m2"] = str(sum(
        abs((r[2] - r[0]) * (r[3] - r[1]) - brief.rule(role).target_area_m2)
        for role, r in rects.items()
    )) if generated else str(Decimal(round(solver.ObjectiveValue())) * q * q)
    result["objective_policy"] = "COMPACTNESS_THEN_AREA" if generated else "BASELINE_AREA"
    if generated:
        result["side_imbalance_m"] = str(sum(Decimal(solver.Value(v)) * q for v in compactness))
    return result, model


def _assemble(brief, family, rects, walls, entry_role, parent, *, vertical=False, direct=False):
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
        if vertical:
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
        if not (direct and rule.role == "kitchen"):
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
    if direct:
        a, b = sorted((rects["living"], rects["kitchen"]), key=lambda r: r[1] if vertical else r[0])
        half = brief.door_clear_width_m / 2
        if vertical:
            middle = (a[0] + a[2]) / 2
            interface = (a[0], a[3], a[2], b[1])
            opening = (middle - half, a[3], middle + half, b[1])
        else:
            middle = (a[1] + a[3]) / 2
            interface = (a[2], a[1], b[0], a[3])
            opening = (a[2], middle - half, b[0], middle + half)
        relation = {"source_element_id": ids["living"], "target_element_id": ids["kitchen"]}
        adjacencies.append(Adjacency(
            relation=RelationRecord(relation_id=stable_id(pid, "adjacency", "living-kitchen"),
                                    relation_kind="building.adjacency", **relation),
            interface=boundary("interface:living-kitchen", interface),
        ))
        accesses.append(Access(
            relation=RelationRecord(relation_id=stable_id(pid, "access", "living-kitchen"),
                                    relation_kind="building.access", **relation),
            opening=boundary("opening:living-kitchen", opening),
            clear_width_m=brief.door_clear_width_m,
        ))
    half = brief.entry_clear_width_m / 2
    entry = (
        brief.entry_center.x - half,
        Decimal(0),
        brief.entry_center.x + half,
        brief.exterior_wall_m,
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
    return BuildingPlan(
        project=brief.project,
        site_boundary=boundary("site", whole),
        floor=Floor(
            element=element("building.floor", "ground"),
            elevation_m=brief.floor_elevation_m,
            boundary=boundary("floor", whole),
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
