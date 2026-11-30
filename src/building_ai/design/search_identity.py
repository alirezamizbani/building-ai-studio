"""F06: distinguish immutable snapshot integrity from semantic search identity."""
import hashlib
import json
from fractions import Fraction

PROFILE = "orthogonal_rectangle_mvp_1"
METHOD = "canonical_geometry_relations_v1"


def _sha(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")).encode()).hexdigest()


def _ring(boundary):
    points = tuple((str(Fraction(p.x)), str(Fraction(p.y))) for p in boundary.polygon.vertices)
    # Polygon start and winding are nonsemantic for this simple ring profile.
    return min(tuple(r[n:] + r[:n]) for r in (points, points[::-1]) for n in range(len(r)))


def _boundary(boundary):
    return {"element": boundary.element.model_dump(mode="json"), "ring": _ring(boundary)}


def search_signature(model, problem_hash):
    """Same P, frame, physical elements and relations; ignore lineage and strategy label."""
    floor = model.floor
    spaces = sorted(floor.spaces, key=lambda s: s.element.element_id)
    accesses = sorted(floor.accesses, key=lambda a: a.relation.relation_id)
    adjacencies = sorted(floor.adjacencies, key=lambda a: a.relation.relation_id)
    walls = sorted(floor.walls, key=lambda w: w.element.element_id)
    return _sha({
        "profile": PROFILE, "method": METHOD, "problem_hash": problem_hash,
        "candidate_problem_hash": model.brief_sha256, "units": model.units,
        "frame": model.coordinate_convention, "project": model.project.model_dump(mode="json"),
        "site": _boundary(model.site_boundary), "floor": _boundary(floor.boundary),
        "floor_element": floor.element.model_dump(mode="json"),
        "elevation_m": str(Fraction(floor.elevation_m)),
        "spaces": [{"element": s.element.model_dump(mode="json"), "role": s.role,
                    "boundary": _boundary(s.boundary)} for s in spaces],
        "walls": [_boundary(w) for w in walls],
        "accesses": [{"relation": a.relation.model_dump(mode="json"),
                      "opening": _boundary(a.opening), "exterior": a.exterior,
                      "clear_width_m": str(Fraction(a.clear_width_m))} for a in accesses],
        "adjacencies": [{"relation": a.relation.model_dump(mode="json"),
                         "interface": _boundary(a.interface)} for a in adjacencies],
    })


def attempt_signature(problem_hash, family, seconds, action="solve", parent=None):
    return _sha({"problem_hash": problem_hash, "profile": PROFILE, "method": METHOD,
                 "family": family, "seconds": seconds, "action": action, "parent": parent})
