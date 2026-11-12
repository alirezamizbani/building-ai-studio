"""Inspect LINE geometry in a text DXF drawing's modelspace."""

from collections import Counter
from io import StringIO
from math import dist, fsum, isfinite
from typing import Any

import ezdxf
from ezdxf.lldxf.const import DXFError
from ezdxf.lldxf.loader import load_dxf_structure
from ezdxf.lldxf.tagger import ascii_tags_loader
from ezdxf.math import Vec3

__all__ = ["inspect_dxf_bytes"]


def _coordinates(vector: Vec3) -> tuple[float, float, float]:
    coordinates = vector.x, vector.y, vector.z
    if not all(map(isfinite, coordinates)):
        raise ValueError("LINE coordinates must be finite")
    return coordinates


def inspect_dxf_bytes(data: bytes) -> dict[str, Any]:
    """Read LINE geometry without repairing the DXF or converting drawing units."""
    if not isinstance(data, bytes):
        raise TypeError("DXF input must be bytes")
    try:
        text = data.decode("utf-8-sig")
        if "\x00" in text:
            raise ValueError("Binary or NUL-containing DXF is unsupported")
        closing_tags = [line.strip() for line in text.rstrip().rsplit("\n", 2)[-2:]]
        if closing_tags != ["0", "EOF"]:
            raise ValueError("Missing final DXF EOF tag")
        sections = load_dxf_structure(ascii_tags_loader(StringIO(text, newline=None)))
        # ezdxf may assign an internal handle to a record that had no source handle.
        source_handles = {
            tag.value.upper()
            for group in sections.get("ENTITIES", [])
            if group.dxftype() == "LINE"
            for tag in group
            if tag.code == 5
        }
        drawing = ezdxf.read(StringIO(text, newline=None))
    except (DXFError, ValueError, OverflowError, IndexError) as error:
        raise ValueError(f"Invalid or unsupported text DXF: {error}") from error

    modelspace = drawing.modelspace()
    layers: Counter[str] = Counter()
    unsupported: Counter[str] = Counter()
    lines = []
    bounding_box = None
    for entity in modelspace:
        if entity.dxftype() != "LINE":
            unsupported[entity.dxftype()] += 1
            continue
        if not entity.dxf.hasattr("start") or not entity.dxf.hasattr("end"):
            raise ValueError("LINE requires start and end coordinates")
        start = _coordinates(entity.dxf.start)
        end = _coordinates(entity.dxf.end)
        length = dist(start, end)
        if not isfinite(length):
            raise ValueError("LINE length must be finite")
        layer = entity.dxf.layer
        handle = entity.dxf.handle
        layers[layer] += 1
        lines.append({
            "handle": handle if handle and handle.upper() in source_handles else None,
            "layer": layer,
            "start": list(start),
            "end": list(end),
            "length": length,
        })
        minimum = [min(a, b) for a, b in zip(start, end, strict=True)]
        maximum = [max(a, b) for a, b in zip(start, end, strict=True)]
        if bounding_box is not None:
            minimum = [
                min(a, b) for a, b in zip(bounding_box["min"], minimum, strict=True)
            ]
            maximum = [
                max(a, b) for a, b in zip(bounding_box["max"], maximum, strict=True)
            ]
        bounding_box = {"min": minimum, "max": maximum}

    try:
        total_length = fsum(line["length"] for line in lines)
    except OverflowError as error:
        raise ValueError("Total LINE length exceeds float range") from error

    units = drawing.header.get("$INSUNITS", 0)
    if not 0 <= units <= 24:
        raise ValueError("Unsupported DXF drawing unit code")
    return {
        "modelspace_entity_count": len(modelspace),
        "line_count": len(lines),
        "lines_by_layer": dict(sorted(layers.items())),
        "lines": lines,
        "total_line_length": total_length,
        "bounding_box": bounding_box,
        "unsupported_entity_counts": dict(sorted(unsupported.items())),
        "drawing_units": {
            "status": "DECLARED" if units else "UNKNOWN",
            "insunits_code": units or None,
            "length_basis": "RAW_DRAWING_UNITS",
        },
        "numeric_precision": "binary64_float",
    }
