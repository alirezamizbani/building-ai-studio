"""Independent raw ASCII DXF witness for the one-rectangle site profile.

No normalized analysis coordinates or inferred units are used to measure the source.
"""
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from itertools import pairwise


def inspect_scale_witness(data, candidate):
    digest = sha256(data).hexdigest()
    result = {"source_sha256": digest, "method": "raw_ascii_group_tags_v1",
              "status": "BLOCKED"}
    if candidate is None:
        return {**result, "reason": "No eligible normalized site proposal"}
    try:
        lines = data.decode("utf-8-sig").splitlines()
        if len(lines) % 2:
            raise ValueError("Unpaired group tags")
        tags = [(int(lines[n].strip()), lines[n + 1].strip()) for n in range(0, len(lines), 2)]
        section, active = None, None
        units, records = [], []
        for n, (code, value) in enumerate(tags):
            if code == 0:
                if active is not None:
                    records.append(active)
                    active = None
                if value == "SECTION" and n + 1 < len(tags) and tags[n + 1][0] == 2:
                    section = tags[n + 1][1]
                elif value == "ENDSEC":
                    section = None
                elif section == "ENTITIES" and value == "LWPOLYLINE":
                    active = []
            elif active is not None:
                active.append((code, value))
            elif section == "HEADER" and code == 9 and value == "$INSUNITS":
                if n + 1 < len(tags) and tags[n + 1][0] == 70:
                    units.append(int(tags[n + 1][1]))
        if len(units) != 1 or units[0] not in (4, 5, 6) or len(records) != 1:
            raise ValueError("Source units or boundary are not unambiguous")
        poly = records[0]

        def one(code, default):
            values = [v for k, v in poly if k == code]
            if len(values) > 1:
                raise ValueError("Duplicate boundary property")
            return values[0] if values else default

        if (int(one(70, "0")) & 1 == 0 or int(one(90, "0")) != 4
                or int(one(67, "0")) != 0 or one(410, "Model").lower() != "model"
                or Decimal(one(38, "0")) != 0
                or tuple(Decimal(one(k, v)) for k, v in ((210, "0"), (220, "0"), (230, "1"))) != (0, 0, 1)
                or any(Decimal(v) != 0 for k, v in poly if k in (40, 41, 42, 43))):
            raise ValueError("Source boundary outside straight planar modelspace rectangle profile")
        xy = [(k, Decimal(v)) for k, v in poly if k in (10, 20)]
        if [k for k, _ in xy] != [10, 20] * 4 or not all(v.is_finite() for _, v in xy):
            raise ValueError("Invalid raw boundary vertices")
        points = [(xy[n][1], xy[n + 1][1]) for n in range(0, 8, 2)]
        xs, ys = {x for x, _ in points}, {y for _, y in points}
        if len(xs) != 2 or len(ys) != 2 or len(set(points)) != 4:
            raise ValueError("Source rectangle geometry invalid")
        if any((a[0] == b[0]) == (a[1] == b[1]) for a, b in pairwise(points + points[:1])):
            raise ValueError("Source edges are not axis aligned")
        scale = {4: Decimal("0.001"), 5: Decimal("0.01"), 6: Decimal("1")}[units[0]]
        origin = min(xs), min(ys)
        width, length = (max(xs) - origin[0]) * scale, (max(ys) - origin[1]) * scale
        report = {**result, "insunits": units[0], "origin_raw": list(map(str, origin)),
                  "scale_to_m": str(scale), "width_m": str(width), "length_m": str(length),
                  "layer": one(8, "0")}
        if (scale != Decimal(candidate["scale_to_m"])
                or origin != tuple(Decimal(v) for v in candidate["origin_raw"])
                or width != Decimal(candidate["width_m"])
                or length != Decimal(candidate["length_m"])
                or report["layer"] != candidate["layer"]):
            return {**report, "status": "FAIL", "reason": "Normalized proposal differs from original source units or coordinates"}
        return {**report, "status": "PASS"}
    except (ValueError, InvalidOperation, OverflowError, KeyError, TypeError) as error:
        return {**result, "reason": str(error)}
