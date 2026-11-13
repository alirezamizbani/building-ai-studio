"""Extract raw text and block evidence without resolving external references."""

import json
from collections import Counter
from hashlib import sha256
from io import StringIO
from math import isfinite

import ezdxf
from ezdxf.filemanagement import dxf_stream_info
from ezdxf.lldxf.const import DXFError
from ezdxf.lldxf.loader import load_dxf_structure
from ezdxf.lldxf.tagger import ascii_tags_loader
from ezdxf.tools.text import plain_mtext, plain_text

from building_ai.foundation.identifiers import derive_uuid

from .cad_transforms import insert_matrix, locate_reference

_MAX_DEPTH = 8
_MAX_OBSERVATIONS = 10_000
_NAMESPACE = "a7f1b1d7-c24d-4ef5-8934-412e755d9121"
_TYPES = {"TEXT", "MTEXT", "INSERT", "ATTRIB", "ATTDEF"}


def _vector(value):
    result = list(value)
    if not all(map(isfinite, result)):
        raise ValueError("Nonfinite DXF coordinates")
    return result


def _read_document(data, *, handle_types=_TYPES):
    if not isinstance(data, bytes):
        raise TypeError("DXF input must be bytes")
    try:
        encoding = dxf_stream_info(StringIO(data.decode("latin-1"), newline=None)).encoding
        text = data.decode("utf-8-sig" if data.startswith(b"\xef\xbb\xbf") else encoding)
        if "\x00" in text or [part.strip() for part in text.rstrip().rsplit("\n", 2)[-2:]] != [
            "0", "EOF",
        ]:
            raise ValueError("Expected text DXF with a final EOF tag")
        sections = load_dxf_structure(ascii_tags_loader(StringIO(text, newline=None)))
        if "ENTITIES" not in sections:
            raise ValueError("Missing ENTITIES section")
        handles = {
            (group.dxftype(), tag.value.upper())
            for section in ("ENTITIES", "BLOCKS")
            for group in sections.get(section, ())
            for tag in group
            if tag.code == 5 and group.dxftype() in handle_types
        }
        return ezdxf.read(StringIO(text, newline=None)), handles
    except (DXFError, ValueError, OverflowError, IndexError, LookupError) as error:
        raise ValueError("Invalid or unsupported text DXF") from error


class _Extraction:
    def __init__(self, document, handles, digest):
        self.document = document
        self.handles = handles
        self.digest = digest
        self.artifact_id = derive_uuid(_NAMESPACE, "dxf_content", digest)
        self.observations = []
        self.limitations = Counter()
        self.unsupported = Counter()
        self.visited = 0

    def visit(self, entity, layout, path, chain=(), blocks=(), owner=None, matrices=(), blocked=None):
        if self.visited >= _MAX_OBSERVATIONS:
            self.limitations["observation_budget"] += 1
            return False
        self.visited += 1
        kind = entity.dxftype()
        if kind not in _TYPES:
            self.unsupported[kind] += 1
            return True
        dxf = entity.dxf
        handle = dxf.handle
        occurrence = derive_uuid(self.artifact_id, "cad_occurrence", json.dumps(path))
        record = {
            "artifact_id": self.artifact_id,
            "sha256_hex": self.digest,
            "layout": layout.name,
            "layout_type": "MODELSPACE" if layout.is_modelspace else "PAPERSPACE",
            "layer": dxf.layer,
            "entity_type": kind,
            "source_handle": handle if handle and (kind, handle.upper()) in self.handles else None,
            "definition_block": blocks[-1] if blocks else None,
            "insert_chain": list(chain),
            "occurrence_id": occurrence,
            "owner_insert_id": owner,
            "position": _vector(dxf.insert),
            "coordinate_system": "WCS" if kind == "MTEXT" else "OCS",
            "transform_status": "SOURCE_ONLY",
            "limitation": "no_coordinate_transform",
            "observation_type": "RAW_CAD",
        }
        if blocks:
            record["coordinate_system"] = "BLOCK_" + record["coordinate_system"]
        if kind == "ATTRIB" and owner:
            record["coordinate_system"] = "INSERT_PARENT_OCS"
        if kind != "MTEXT":
            record["extrusion"] = _vector(dxf.extrusion)
        self.observations.append(record)
        if kind == "INSERT":
            return self.insert(entity, layout, path, chain, blocks, record, matrices, blocked)
        locate_reference(entity, record, chain, matrices, blocked=blocked)
        if record["transform_limitations"]:
            self.limitations.update(record["transform_limitations"])
        if kind == "MTEXT":
            record.update(raw_text=entity.text, readable_text=plain_mtext(ezdxf.decode_dxf_unicode(entity.text)))
        else:
            record.update(raw_text=dxf.text, readable_text=plain_text(ezdxf.decode_dxf_unicode(dxf.text)))
        if kind in {"ATTRIB", "ATTDEF"}:
            record["tag"] = dxf.tag
            record["observation_type"] = (
                "ATTRIBUTE_DEFINITION" if kind == "ATTDEF" else "ATTRIBUTE_VALUE"
            )
            if kind == "ATTDEF":
                record["constant"] = bool(dxf.flags & 2)
        return True

    def insert(self, entity, layout, path, chain, blocks, record, matrices, blocked):
        dxf = entity.dxf
        block = self.document.blocks.get(dxf.name)
        numeric = [dxf.xscale, dxf.yscale, dxf.zscale, dxf.rotation,
                   dxf.row_spacing, dxf.column_spacing]
        if not all(map(isfinite, numeric)):
            raise ValueError("Nonfinite INSERT transform")
        transform = {
            "insert_id": record["occurrence_id"],
            "block": dxf.name,
            "position": record["position"],
            "extrusion": record["extrusion"],
            "scale": numeric[:3],
            "rotation_degrees": dxf.rotation,
            "rows": dxf.row_count,
            "columns": dxf.column_count,
            "row_spacing": dxf.row_spacing,
            "column_spacing": dxf.column_spacing,
            "block_base_point": _vector(block.block.dxf.base_point) if block is not None else None,
        }
        record.update(block_name=dxf.name, transform=transform)
        next_chain = (*chain, transform)
        external = block is not None and bool(block.block.dxf.flags & 12)
        if external:
            record.update(
                observation_type="XREF",
                reference_status="UNRESOLVED_EXTERNAL",
                limitation="external_reference_not_loaded",
            )
            self.limitations["external_reference_not_loaded"] += 1
        elif block is None:
            record["limitation"] = "missing_block_definition"
            self.limitations["missing_block_definition"] += 1
        elif dxf.name.casefold() in {name.casefold() for name in blocks}:
            record["limitation"] = "block_cycle"
            self.limitations["block_cycle"] += 1
        elif len(next_chain) >= _MAX_DEPTH:
            record["limitation"] = "depth_limit"
            self.limitations["depth_limit"] += 1
        elif dxf.row_count > 1 or dxf.column_count > 1:
            record["limitation"] = "array_not_expanded"
            self.limitations["array_not_expanded"] += 1

        reason = blocked if record["limitation"] == "no_coordinate_transform" else record["limitation"]
        child_matrices = matrices
        if reason is None:
            try:
                matrix = insert_matrix(entity, transform)
                transform["matrix44"] = list(matrix)
                child_matrices = (*matrices, matrix)
            except (ValueError, ArithmeticError) as error:
                reason = str(error)
                transform["matrix_error"] = reason
                self.limitations[reason] += 1
        locate_reference(entity, record, next_chain, matrices, blocked=reason)

        for index, attribute in enumerate(entity.attribs):
            if not self.visit(
                attribute, layout, (*path, "attribute", index), next_chain, blocks,
                owner=record["occurrence_id"], matrices=matrices, blocked=reason,
            ):
                return False
        if record["limitation"] != "no_coordinate_transform":
            return True
        return all(
            self.visit(
                child, layout, (*path, "block", index), next_chain, (*blocks, dxf.name),
                matrices=child_matrices, blocked=reason,
            )
            for index, child in enumerate(block)
        )


def extract_dxf_evidence_bytes(data: bytes) -> dict:
    """Return raw observations keyed by file digest and deterministic occurrence path."""
    document, handles = _read_document(data)
    state = _Extraction(document, handles, sha256(data).hexdigest())
    for layout in document.layouts:
        if not all(
            state.visit(entity, layout, (layout.name, index))
            for index, entity in enumerate(layout)
        ):
            break
    units = document.header.get("$INSUNITS", 0)
    return {
        "artifact_id": state.artifact_id,
        "drawing_units": {
            "status": "DECLARED" if 1 <= units <= 24 else "UNKNOWN",
            "insunits_code": units if 1 <= units <= 24 else None,
        },
        "sha256_hex": state.digest,
        "dxf_version": document.dxfversion,
        "observations": state.observations,
        "counts": dict(sorted(Counter(x["entity_type"] for x in state.observations).items())),
        "unsupported_entity_counts": dict(sorted(state.unsupported.items())),
        "limitations": dict(sorted(state.limitations.items())),
        "complete": not state.limitations and not state.unsupported,
        "max_depth": _MAX_DEPTH,
        "max_observations": _MAX_OBSERVATIONS,
    }
