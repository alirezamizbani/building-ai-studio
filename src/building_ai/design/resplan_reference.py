"""Experimental ResPlan case retrieval, not a neural generator.

Only the offline installer reads a pinned upstream pickle. Runtime reads
bounded JSON summaries, never deserializes a pickle or accesses the network.
"""
import argparse
import hashlib
import io
import json
import math
import pickle
import urllib.request
import zipfile
from pathlib import Path

SOURCE = "https://github.com/m-agour/ResPlan"
REVISION = "e2b78fe069aee1ab1e1828a612743f308e3c32a7"
BLOB = "24d12b8739bdb55e0accc60ddd4cb460bcc9886c"
SIZE = 100106537
INDEX = Path(__file__).resolve().parents[3] / ".resplan-index.json"
ROLES = ("living", "bedroom_a", "bedroom_b", "kitchen", "bathroom")
MAX_INDEX_BYTES = 16 * 1024**2


def _parts(geom):
    if geom is None or geom.is_empty:
        return []
    if geom.geom_type == "Polygon":
        return [geom] if geom.is_valid and geom.area > 0 else []
    return [p for child in getattr(geom, "geoms", ()) for p in _parts(child)]


def summarize(plans):
    """Project real polygon cases onto the current two-bedroom profile."""
    from itertools import combinations

    from shapely.ops import unary_union

    cases = []
    for position, plan in enumerate(plans):
        if not isinstance(plan, dict):
            continue
        bedrooms = sorted(_parts(plan.get("bedroom")),
                          key=lambda p: (-p.area, p.centroid.x, p.centroid.y))
        kitchen = _parts(plan.get("kitchen"))
        bathroom = _parts(plan.get("bathroom"))
        living = _parts(plan.get("living"))
        inner = plan.get("inner")
        if len(bedrooms) != 2 or len(kitchen) != 1 or len(bathroom) != 1 or not living or inner is None or inner.is_empty:
            continue
        geometries = dict(zip(ROLES, (unary_union(living), *bedrooms, kitchen[0], bathroom[0])))
        x0, y0, x1, y1 = inner.bounds
        width, height = x1 - x0, y1 - y0
        if not all(math.isfinite(x) and x > 0 for x in (width, height, inner.area)):
            continue
        areas = {r: round(g.area, 4) for r, g in geometries.items()}
        if not all(math.isfinite(x) and x > 0 for x in areas.values()):
            continue
        # Proximity across typical wall thickness, not a verified door/access edge.
        near = [sorted((a, b)) for a, b in combinations(ROLES, 2)
                if geometries[a].distance(geometries[b]) <= 0.35]
        cases.append({"id": position, "area": round(inner.area, 4),
                      "aspect": round(max(width, height) / min(width, height), 4),
                      "areas": areas, "near": sorted(near)})
    return {"schema": 1, "source": SOURCE, "revision": REVISION,
            "archive_git_blob": BLOB, "license": "CC-BY-4.0", "cases": cases}


def load_index(path=None):
    path = INDEX if path is None else Path(path)
    try:
        with path.open("rb") as stream:
            raw = stream.read(MAX_INDEX_BYTES + 1)
        if len(raw) > MAX_INDEX_BYTES:
            raise ValueError("ResPlan index exceeds size limit")
        data = json.loads(raw)
        if (data["schema"] != 1 or data["source"] != SOURCE
                or data["revision"] != REVISION or data["archive_git_blob"] != BLOB
                or data["license"] != "CC-BY-4.0"):
            raise ValueError("ResPlan index provenance mismatch")
        cases = data["cases"]
        if not isinstance(cases, list) or not 1 <= len(cases) <= 17000:
            raise ValueError("ResPlan index is empty or oversized")
        ids = set()
        for case in cases:
            if type(case["id"]) is not int or case["id"] < 0 or case["id"] in ids:
                raise ValueError("Invalid ResPlan case identity")
            ids.add(case["id"])
            if set(case["areas"]) != set(ROLES):
                raise ValueError("Invalid room profile")
            for n in (case["area"], case["aspect"], *case["areas"].values()):
                if type(n) not in (int, float) or not math.isfinite(n) or n <= 0:
                    raise ValueError("Invalid ResPlan metric")
            for pair in case["near"]:
                if len(pair) != 2 or pair[0] not in ROLES or pair[1] not in ROLES or pair[0] >= pair[1]:
                    raise ValueError("Invalid proximity relation")
        return cases, hashlib.sha256(raw).hexdigest()
    except (OSError, KeyError, TypeError, ValueError, OverflowError) as error:
        raise ValueError("ResPlan index missing or invalid; run the explicit installer") from error


def retrieve(brief, path=None):
    cases, digest = load_index(path)
    site = brief.project.site
    width, length = float(site.width_m), float(site.length_m)
    target = {r: float(brief.rule(r).target_area_m2) for r in ROLES}
    def distance(case):
        shape = abs(math.log(case["aspect"] / (max(width, length) / min(width, length))))
        area = abs(math.log(case["area"] / (width * length)))
        rooms = sum(abs(math.log(case["areas"][r] / target[r])) for r in ROLES) / len(ROLES)
        return shape + area + rooms
    nearest = sorted(cases, key=lambda c: (distance(c), c["id"]))[:8]
    return {"source": SOURCE, "revision": REVISION, "license": "CC-BY-4.0",
            "index_sha256": digest, "indexed_cases": len(cases),
            "retrieved_cases": [{"id": c["id"], "distance": round(distance(c), 6),
                                 "near": c["near"]} for c in nearest],
            "scope": "Room proximity prior only; no model inference, orientation or regulatory claim."}


def proximity_score(edges, reference):
    candidate = {tuple(sorted(pair)) for pair in edges}
    cases = reference["retrieved_cases"]
    return sum(len(candidate.symmetric_difference({tuple(p) for p in c["near"]}))
               for c in cases)


def install():
    if INDEX.exists():
        cases, digest = load_index()
        print(f"Existing ResPlan index: {len(cases)} cases, {digest}")
        return
    url = f"https://raw.githubusercontent.com/m-agour/ResPlan/{REVISION}/ResPlan.zip"
    with urllib.request.urlopen(url, timeout=120) as response:
        raw = response.read(SIZE + 1)
    actual = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    if len(raw) != SIZE or actual != BLOB:
        raise ValueError("Pinned ResPlan archive failed Git object verification")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        members = [m for m in archive.infolist() if Path(m.filename).name == "ResPlan.pkl"]
        if len(members) != 1 or members[0].file_size > 1024**3:
            raise ValueError("Unexpected ResPlan archive layout")
        # This is explicitly trusted, version-pinned upstream executable serialization.
        with archive.open(members[0]) as stream:
            plans = pickle.load(stream)
    data = summarize(plans)
    if not data["cases"]:
        raise ValueError("No compatible cases in the upstream dataset")
    temporary = INDEX.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, sort_keys=True, separators=(",", ":")), encoding="utf-8")
    load_index(temporary)
    temporary.replace(INDEX)
    print(f"Installed {len(data['cases'])} ResPlan cases: {INDEX}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trust-pinned-upstream-pickle", action="store_true",
                        help="Explicitly trust executable serialization from the pinned ResPlan release")
    args = parser.parse_args()
    if not args.trust_pinned_upstream_pickle:
        parser.error("Explicit trust acknowledgement required; see docs/resplan-integration.md")
    install()


if __name__ == "__main__":
    main()
