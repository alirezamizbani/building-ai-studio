"""04 bounded format adapters: evidence, not inferred building semantics."""

import csv
import io
import json
import re
from hashlib import sha256
from pathlib import PurePath
from unicodedata import category
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

from .cad_display import supplementary_preview
from .site_candidates import site_candidates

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


def catalog():
    return {
        "max_bytes": MAX_BYTES,
        "formats": [
            {"extension": ext, "adapter": name, "status": status}
            for mapping, status in ((SUPPORTED, "AVAILABLE"), (PENDING, "ADAPTER_REQUIRED"))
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


def _reject_constant(value):
    raise ValueError(f"Nonfinite JSON constant: {value}")


def inspect_input(data, filename, *, dxf_reader, brief_validator):
    report = {"source": metadata(data, filename), "status": "EXTRACTED", "evidence": {},
              "brief": None, "site_candidate": None, "site_candidates": [], "dxf_outputs": None, "cad_preview": None}
    ext = report["source"]["extension"]
    if ext not in SUPPORTED:
        report["status"] = "ADAPTER_REQUIRED" if ext in PENDING else "UNSUPPORTED"
        report["adapter"] = PENDING.get(ext)
        return report
    report["adapter"] = SUPPORTED[ext]
    try:
        if ext == ".dxf":
            outputs = dxf_reader(data, filename)
            report["dxf_outputs"] = {name: value.decode("utf-8") for name, value in outputs.items()}
            analysis = json.loads(outputs["dxf-analysis.json"])["analysis"]
            report["evidence"] = {"modelspace_entity_count": analysis["modelspace_entity_count"],
                                  "drawing_units": analysis["drawing_units"]}
            report["site_candidates"] = site_candidates(analysis)
            if len(report["site_candidates"]) == 1:
                report["site_candidate"] = report["site_candidates"][0]
            report["cad_preview"] = supplementary_preview(data)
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
