"""Resolve CAD reference points in their owning layout."""

from math import isfinite

from ezdxf.math import OCS, Matrix44, Vec3


def _valid_vector(vector):
    return all(map(isfinite, vector))


def insert_matrix(entity, parameters):
    """Return the block-to-owner matrix or reject a degenerate transform."""
    if not all(parameters["scale"]) or not any(parameters["extrusion"]):
        raise ValueError("degenerate_insert_transform")
    matrix = entity.matrix44()
    if not _valid_vector(matrix):
        raise ValueError("nonfinite_insert_matrix")
    return matrix


def locate_reference(entity, record, chain, matrices, *, blocked=None):
    """Convert one reference point and retain its untransformed text anchors."""
    kind = record["entity_type"]
    dxf = entity.dxf
    source = {"insert": record["position"], "coordinate_system": record["coordinate_system"]}
    record.update(
        source_position=source,
        layout_wcs_position=None,
        position_status="UNSUPPORTED",
        transform_chain=list(chain),
        transform_method=None,
        transform_limitations=[],
    )
    point = Vec3(dxf.insert)
    if kind in {"TEXT", "ATTRIB", "ATTDEF"}:
        horizontal, vertical = dxf.halign, dxf.valign
        alignment = dxf.get("align_point")
        if alignment is not None and not _valid_vector(alignment):
            raise ValueError("Nonfinite DXF alignment point")
        source.update(
            horizontal_alignment=horizontal,
            vertical_alignment=vertical,
            alignment_point=list(alignment) if alignment is not None else None,
        )
        if kind == "ATTRIB":
            source["coordinate_system"] = "BLOCK_OCS" if record["definition_block"] else "OCS"
        if horizontal or vertical:
            if horizontal in {3, 5} or alignment is None:
                record["position_status"] = "NEEDS_REVIEW"
                record["transform_limitations"] = ["ambiguous_text_alignment"]
                return
            point = Vec3(alignment)
    if blocked:
        record["transform_limitations"] = [blocked]
        return

    method = "owner_wcs"
    if kind != "MTEXT":
        if not any(record["extrusion"]):
            record["transform_limitations"] = ["degenerate_ocs"]
            return
        point = OCS(dxf.extrusion).to_wcs(point)
        method = "ocs_to_owner_wcs"

    # Matrix44.chain applies matrices in argument order: inner to outer here.
    if matrices:
        matrix = Matrix44.chain(*reversed(matrices))
        point = matrix.transform(point)
        method += "+insert_matrix_chain"
    if not _valid_vector(point):
        record["transform_limitations"] = ["nonfinite_transformed_point"]
        return
    record.update(
        layout_wcs_position=list(point),
        position_status="TRANSFORMED",
        transform_method=method,
    )
