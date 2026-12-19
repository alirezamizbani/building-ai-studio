"""04 bounded format adapters: evidence, not inferred building semantics."""

import csv
import io
import json
import re
from decimal import Decimal
from hashlib import sha256
from pathlib import PurePath
from unicodedata import category
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

from .site_scale_witness import UNIT_SCALES, inspect_scale_witness

MAX_BYTES = 2_000_000
SUPPORTED = {
    ".dxf": "DXF geometry",
    ".json": "JSON / validated PlanBrief",
    ".csv": "CSV table",
    ".txt": "UTF-8 text",
    ".docx": "Word main document text",
    ".svg": "SVG element inventory",
}
PENDING = {
    ".dwg": "AutoCAD adapter",
    ".rvt": "Revit adapter",
    ".rfa": "Revit adapter",
    ".ifc": "IfcOpenShell adapter",
    ".ifczip": "IFC archive adapter",
    ".pdf": "PDF vector/text/OCR adapter",
    ".png": "Image / vision adapter",
    ".jpg": "Image / vision adapter",
    ".jpeg": "Image / vision adapter",
    ".tif": "Image / vision adapter",
    ".tiff": "Image / vision adapter",
    ".webp": "Image / vision adapter",
    ".skp": "SketchUp adapter",
    ".step": "STEP geometry adapter",
    ".stp": "STEP geometry adapter",
    ".iges": "IGES geometry adapter",
    ".igs": "IGES geometry adapter",
    ".obj": "Mesh adapter",
    ".stl": "Mesh adapter",
    ".glb": "Mesh adapter",
    ".xlsx": "Spreadsheet adapter",
    ".shp": "GIS adapter",
    ".geojson": "GIS adapter",
}


def catalog(*, dwg_available=False):
    supported = {**SUPPORTED, **({".dwg": "Local LibreDWG reader"} if dwg_available else {})}
    pending = {ext: name for ext, name in PENDING.items() if ext not in supported}
    return {
        "max_bytes": MAX_BYTES,
        "formats": [
            {"extension": ext, "adapter": name, "status": status}
            for mapping, status in ((supported, "AVAILABLE"), (pending, "ADAPTER_REQUIRED"))
            for ext, name in mapping.items()
        ],
    }


def metadata(data, filename):
    if (
        not isinstance(filename, str)
        or not 1 <= len(filename) <= 255
        or filename in {".", ".."}
        or any(c in '/\\:<>|" ?*'.replace(" ", "") or category(c).startswith("C") for c in filename)
        or not data
        or len(data) > MAX_BYTES
    ):
        raise ValueError("Invalid input name or size")
    return {
        "filename": filename,
        "extension": PurePath(filename).suffix.lower(),
        "size_bytes": len(data),
        "sha256": sha256(data).hexdigest(),
    }


def _xml(data):
    # Only UTF-8 XML; reject declarations capable of entity expansion.
    text = data.decode("utf-8-sig")
    if "\x00" in text or re.search(r"<!\s*(DOCTYPE|ENTITY)", text, re.IGNORECASE):
        raise ValueError("XML DTD/entities are unsupported")
    return ElementTree.fromstring(text)


def _docx(data):
    with ZipFile(io.BytesIO(data)) as archive:
        members = archive.infolist()
        if len(members) > 512:
            raise ValueError("Archive member limit")
        matches = [m for m in members if m.filename == "word/document.xml"]
        if len(matches) != 1 or matches[0].file_size > MAX_BYTES:
            raise ValueError("Invalid Word document")
        with archive.open(matches[0]) as stream:
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("Expanded XML limit")
        root = _xml(raw)
        ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        if root.tag != ns + "document":
            raise ValueError("Invalid Word XML")
        lines = ["".join(t.text or "" for t in p.iter(ns + "t")) for p in root.iter(ns + "p")]
        return {"paragraph_count": len(lines), "text_preview": "\n".join(lines)[:8000]}


def _csv(data):
    rows = []
    count = 0
    for row in csv.reader(io.StringIO(data.decode("utf-8-sig")), strict=True):
        count += 1
        if count > 20000 or len(row) > 256:
            raise ValueError("CSV row or column limit")
        if len(rows) < 20:
            rows.append([cell[:500] for cell in row[:20]])
    return {"row_count": count, "rows_preview": rows}


def _rectangle(analysis):
    """Recognize only a closed rectangular polyline or four exact connected lines."""
    shapes = analysis.get("polylines", [])
    if len(shapes) == 1:
        shape = shapes[0]
        if not shape.get("closed") or not shape.get("previewable") or shape.get("area") is None:
            return None
        points = [(Decimal(str(x)), Decimal(str(y))) for x, y in shape.get("vertices", [])]
        if len(points) != 4:
            return None
        layer = shape["layer"]
    elif not shapes and analysis.get("modelspace_entity_count") == analysis.get("line_count") == 4:
        lines = analysis["lines"]
        layers = {line["layer"] for line in lines}
        if len(layers) != 1 or any(p[2] != 0 for line in lines for p in (line["start"], line["end"])):
            return None
        edges = [tuple(tuple(Decimal(str(v)) for v in p[:2]) for p in (line["start"], line["end"])) for line in lines]
        corners = {point for edge in edges for point in edge}
        if len(corners) != 4:
            return None
        x0, x1 = min(p[0] for p in corners), max(p[0] for p in corners)
        y0, y1 = min(p[1] for p in corners), max(p[1] for p in corners)
        points = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        if {frozenset(edge) for edge in edges} != {
            frozenset((a, b)) for a, b in zip(points, points[1:] + points[:1], strict=True)
        }:
            return None
        layer = layers.pop()
    else:
        return None
    xs, ys = {x for x, _ in points}, {y for _, y in points}
    if len(xs) != 2 or len(ys) != 2 or len(set(points)) != 4:
        return None
    for a, b in zip(points, points[1:] + points[:1], strict=True):
        if (a[0] == b[0]) == (a[1] == b[1]):
            return None
    return (min(xs), min(ys)), (max(xs) - min(xs), max(ys) - min(ys)), layer


def _proposal(rectangle, unit):
    if rectangle is None or unit not in UNIT_SCALES:
        return None
    origin, extent, layer = rectangle
    scale = UNIT_SCALES[unit]
    width, length = (value * scale for value in extent)
    return {"width_m": str(width), "length_m": str(length), "status": "NEEDS_CONFIRMATION",
            "origin_raw": list(map(str, origin)), "scale_to_m": str(scale),
            "layer": layer, "orientation": "NORTH_POSITIVE_Y"}


def _solver_eligible(candidate):
    return candidate is not None and all(
        4 <= Decimal(candidate[k]) <= 200 and Decimal(candidate[k]) % Decimal("0.1") == 0
        for k in ("width_m", "length_m")
    )


def _site_candidate(analysis, unit_override=None):
    unit = unit_override if unit_override is not None else analysis.get("drawing_units", {}).get("insunits_code")
    proposal = _proposal(_rectangle(analysis), unit)
    return proposal if _solver_eligible(proposal) else None


def _reject_constant(value):
    raise ValueError(f"Nonfinite JSON constant: {value}")


def inspect_input(data, filename, *, dxf_reader, brief_validator, dwg_reader=None, unit_override=None):
    report = {"source": metadata(data, filename), "status": "EXTRACTED", "evidence": {},
              "brief": None, "site_candidate": None, "dxf_outputs": None}
    ext = report["source"]["extension"]
    if unit_override is not None and (type(unit_override) is not int or unit_override not in UNIT_SCALES or ext not in {".dxf", ".dwg"}):
        raise ValueError("Invalid user drawing unit")
    supported = {**SUPPORTED, **({".dwg": "Local LibreDWG reader"} if dwg_reader else {})}
    if ext not in supported:
        report["status"] = "ADAPTER_REQUIRED" if ext in PENDING else "UNSUPPORTED"
        report["adapter"] = PENDING.get(ext)
        return report
    report["adapter"] = supported[ext]
    try:
        if ext in {".dxf", ".dwg"}:
            decoded = dwg_reader(data) if ext == ".dwg" else data
            decoded_name = "decoded.dxf" if ext == ".dwg" else filename
            outputs = dxf_reader(decoded, decoded_name)
            report["dxf_outputs"] = {name: value.decode("utf-8") for name, value in outputs.items()}
            analysis = json.loads(outputs["dxf-analysis.json"])["analysis"]
            report["evidence"] = {"modelspace_entity_count": analysis["modelspace_entity_count"],
                                  "drawing_units": analysis["drawing_units"]}
            rectangle = _rectangle(analysis)
            # Let the user resolve incorrect/missing CAD metadata without touching
            # coordinates. Each displayed option is independently read from raw tags.
            options = []
            if rectangle is not None:
                for unit in UNIT_SCALES:
                    proposal = _proposal(rectangle, unit)
                    check = inspect_scale_witness(decoded, proposal, unit_override=unit)
                    if check["status"] == "PASS":
                        options.append({"unit": unit, "width_m": proposal["width_m"],
                                        "length_m": proposal["length_m"],
                                        "eligible": _solver_eligible(proposal)})
                if options:
                    report["evidence"]["site_unit_options"] = options
            candidate = _site_candidate(analysis, unit_override)
            witness = inspect_scale_witness(decoded, candidate, unit_override=unit_override)
            if ext == ".dwg":
                # The raw-tag witness measures the decoded DXF, NOT original
                # binary DWG. Preserve both identities; never relabel the hash.
                witness["conversion"] = {
                    "engine": "LibreDWG", "original_format": "DWG",
                    "original_sha256": report["source"]["sha256"],
                    "decoded_sha256": sha256(decoded).hexdigest(),
                    "scope": "DECODED_GEOMETRY_NOT_INDEPENDENT_DWG_READBACK",
                }
                report["evidence"]["conversion"] = witness["conversion"]
            report["evidence"]["site_scale_witness"] = witness
            report["site_candidate"] = candidate if witness["status"] == "PASS" else None
        elif ext == ".json":
            value = json.loads(data, parse_constant=_reject_constant)
            report["evidence"] = {"json_type": type(value).__name__,
                                  "keys": list(value)[:50] if isinstance(value, dict) else []}
            if isinstance(value, dict) and {"project", "spaces", "entry_center"} <= value.keys():
                report["brief"] = brief_validator(value).model_dump(mode="json")
                report["status"] = "BRIEF_READY"
        elif ext == ".csv":
            report["evidence"] = _csv(data)
        elif ext == ".txt":
            text = data.decode("utf-8-sig")
            if "\x00" in text:
                raise ValueError("Binary text")
            report["evidence"] = {"character_count": len(text), "text_preview": text[:8000]}
        elif ext == ".docx":
            report["evidence"] = _docx(data)
        elif ext == ".svg":
            root = _xml(data)
            if root.tag not in ("svg", "{http://www.w3.org/2000/svg}svg"):
                raise ValueError("Not SVG")
            counts = {}
            for node in root.iter():
                tag = node.tag.split("}")[-1]
                counts[tag] = counts.get(tag, 0) + 1
            report["evidence"] = {"viewBox": root.get("viewBox"), "element_counts": counts}
    except (BadZipFile, ElementTree.ParseError, csv.Error, UnicodeError, RecursionError, OSError, RuntimeError, NotImplementedError) as error:
        raise ValueError("Invalid or unsupported file content") from error
    return report


def witness_matches_source(witness, original_sha256):
    """Match direct raw DXF or the explicitly recorded DWG→DXF chain."""
    if not isinstance(witness, dict) or witness.get("status") != "PASS":
        return False
    conversion = witness.get("conversion")
    if conversion is None:
        return witness.get("source_sha256") == original_sha256
    return (
        isinstance(conversion, dict)
        and conversion.get("engine") == "LibreDWG"
        and conversion.get("original_format") == "DWG"
        and conversion.get("scope") == "DECODED_GEOMETRY_NOT_INDEPENDENT_DWG_READBACK"
        and conversion.get("original_sha256") == original_sha256
        and conversion.get("decoded_sha256") == witness.get("source_sha256")
        and bool(re.fullmatch(r"[a-f0-9]{64}", str(witness.get("source_sha256"))))
    )
