"""Read-only drawing tools and deterministic Persian answers."""

import base64
import json
import os
from hashlib import sha256
from io import StringIO
from types import MappingProxyType
from urllib.request import Request, urlopen
from uuid import NAMESPACE_URL, uuid5

from building_ai.drawing.column_crosscheck import _read, compare_column_boundaries
from building_ai.drawing.crosscheck_dimensions import crosscheck_dimension_lines_bytes
from building_ai.drawing.extract_dimensions import extract_dxf_dimensions_bytes
from building_ai.drawing.extract_evidence import (
    _read_document,
    extract_dxf_evidence_bytes,
)
from building_ai.drawing.inspect_dxf import inspect_dxf_bytes

from .dxf_file_job import MAX_INPUT_BYTES, _validate_filename

TOOLS = MappingProxyType({
    "geometry": inspect_dxf_bytes,
    "evidence": extract_dxf_evidence_bytes,
    "dimensions": extract_dxf_dimensions_bytes,
    "dimension_lines": crosscheck_dimension_lines_bytes,
    "columns": compare_column_boundaries,
})
_ROLES = ("architecture", "structure")


def _drawings(payload):
    if not isinstance(payload, dict) or not 1 <= len(payload) <= 2:
        raise ValueError("Expected one or two drawings")
    result = {}
    for role, item in payload.items():
        if role not in _ROLES or not isinstance(item, dict):
            raise ValueError("Invalid drawing")
        _validate_filename(item["name"])
        if len(item["data"]) > 4 * ((MAX_INPUT_BYTES + 2) // 3):
            raise ValueError("Encoded drawing exceeds size limit")
        data = base64.b64decode(item["data"], validate=True)
        digest = sha256(data).hexdigest()
        if len(data) > MAX_INPUT_BYTES or digest != item["sha256"]:
            raise ValueError("Drawing size or hash mismatch")
        result[role] = data, digest
    if not result:
        raise ValueError("Choose a drawing")
    return result


def _ref(role, entity, kind="polyline"):
    index = entity.get("polyline_index", entity.get("index"))
    reference = {
        "role": role, "kind": kind, "index": index, "layer": entity["layer"],
        "handle": entity.get("handle", entity.get("source_handle")),
    }
    if kind == "dimension" and entity["layout_type"] == "MODELSPACE":
        points = entity["definition_points"]
        anchors = [points.get(name, {}).get("xyz") for name in ("defpoint2", "defpoint3")]
        if all(point is not None for point in anchors):
            reference["anchors"] = anchors
    return reference


def _route(question):
    if any(word in question for word in ("زلزله", "ایمن", "باربری", "آیین")):
        return "safety"
    if "طول" in question and "خط" in question:
        return "length"
    if "متن دستی" in question or "اندازه‌گذاری" in question:
        return "manual"
    if "مساحت" in question or "محیط" in question:
        return "area"
    if "بزرگ" in question and "جابه" in question:
        return "maximum"
    if "موقعیت" in question:
        return "position"
    if "ابعاد" in question and "متفاوت" in question:
        return "size"
    if "handle" in question.lower() or "کدام فایل" in question:
        return "source"
    if "چند" in question and "ستون" in question:
        return "count"
    if "همان" in question and "نشان" in question:
        return "focus"
    if "بلوک" in question or "نقطه مرجع" in question:
        return "evidence"
    return None


def _gemini_route(question):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        return None
    model = os.environ.get("DRAWING_GEMINI_MODEL", "gemini-3.1-flash-lite")
    if not model.isascii() or not model.replace("-", "").replace(".", "").isalnum():
        return None
    prompt = (
        "Classify the Persian drawing question. Return exactly one label: "
        "safety, manual, area, maximum, position, size, source, count, focus, evidence, length, unknown. "
        "Never answer the question. Question: " + question
    )
    request = Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        data=json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"maxOutputTokens": 32, "temperature": 0},
        }).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
    )
    try:
        with urlopen(request, timeout=8) as response:
            body = json.loads(response.read(32_768))
        return body["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        return None


def _comparison(drawings, settings):
    if set(drawings) != set(_ROLES):
        raise ValueError("Comparison requires two drawings")
    return TOOLS["columns"](*(drawings[role][0] for role in _ROLES), settings)


def execute(payload):
    drawings = _drawings(payload["drawings"])
    action = payload["action"]
    role = payload.get("role")
    if role not in drawings:
        raise ValueError("Drawing role unavailable")
    data, digest = drawings[role]
    hashes = {name: value[1] for name, value in drawings.items()}
    ids = {name: str(uuid5(NAMESPACE_URL, value)) for name, value in hashes.items()}
    if action == "view":
        return {"sha256": digest, "geometry": TOOLS["geometry"](data)}
    if action == "cad":
        drawing, _ = _read_document(data, handle_types=())
        for entity in drawing.modelspace():
            layer = entity.dxf.layer
            if not drawing.layers.has_entry(layer):
                drawing.layers.new(layer)
        stream = StringIO()
        drawing.write(stream)
        encoded = stream.getvalue().encode(drawing.output_encoding, errors="dxfreplace")
        if len(encoded) > 4 * MAX_INPUT_BYTES:
            raise ValueError("CAD display copy exceeds size limit")
        return {"sha256": digest, "data": base64.b64encode(encoded).decode("ascii")}
    if action == "compare":
        report = _comparison(drawings, payload["settings"])
        encoded = (json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()
        return {
            "report": encoded.decode(),
            "manifest": {
                "size_bytes": len(encoded), "sha256_hex": sha256(encoded).hexdigest(),
                "sources": report["sources"],
            },
        }
    if action != "ask":
        raise ValueError("Unknown action")
    question = payload["question"].strip()
    if not 1 <= len(question) <= 500:
        raise ValueError("Invalid question")
    route = _route(question)
    ai = "AI_UNAVAILABLE"
    if route is None and payload.get("model_consent") is True:
        route = _gemini_route(question)
        ai = "CONNECTED" if route is not None else ai
    answer = {
        "status": "NOT_EVALUATED", "answer_fa": "این پرسش در پوشش ابزارهای موجود نیست.",
        "drawing_ids": ids, "source_sha256": hashes, "element_references": [],
        "tool_calls": [], "calculation_method": None, "units": None,
        "assumptions": [], "limitations": ["نتیجه برای بازبینی مهندس است."], "ai_status": ai,
    }

    def respond(message, method, tool, refs=(), units=None, assumptions=()):
        answer.update(
            status="ANSWERED", answer_fa=message, tool_calls=[tool],
            calculation_method=method, element_references=list(refs), units=units,
            assumptions=list(assumptions),
        )

    selection = payload.get("selection") or {}
    if selection and selection.get("sha256") != digest:
        return answer | {"answer_fa": "انتخاب مربوط به نسخهٔ فعلی نقشه نیست."}
    if route in {"maximum", "position", "size", "source"} and len(drawings) != 2:
        return answer | {"answer_fa": "برای این مقایسه هر دو نقشه را وارد کنید."}
    if route == "safety":
        answer["answer_fa"] = (
            "ایمنی ارزیابی نشد. مشخصات سازه، بارگذاری، سیستم باربر، تحلیل و بررسی مهندس لازم است."
        )
    elif route == "count":
        names = payload["settings"]["layers"][role]
        if not names or not all(isinstance(name, str) and name.strip() for name in names):
            return answer | {"answer_fa": "لایه‌های محدودهٔ ستون را مشخص کنید."}
        _, boundaries = _read(data, {name.casefold() for name in names})
        refs = [_ref(role, row) for row in boundaries if row["reason"] is None]
        respond(f"{len(refs)} محدوده به‌عنوان ستون معرفی شده‌اند.", "شمارش محدوده‌های معتبر", "columns",
                refs, assumptions=["نگاشت صریح لایه‌ها"])
    elif route in {"maximum", "position", "size", "source"}:
        report = _comparison(drawings, payload["settings"])
        rows = report["findings"]
        assumptions = ["نگاشت صریح لایه‌ها", "تلرانس آزمایشی"]
        if report["comparison_limitation"]:
            return answer | {"answer_fa": "واحد یا دستگاه مشترک تأیید نشده یا مقایسه خارج از بودجه است."}
        wanted = "SIZE_DISCREPANCY" if route == "size" else "POSITION_DISCREPANCY"
        pairs = [(row["architecture_boundary"], row["candidates"][0]) for row in rows
                 if row["status"] == wanted]
        if route == "source" and selection.get("kind") == "polyline":
            index = selection.get("index")
            pairs = [(row["architecture_boundary"], row["candidates"][0]) for row in rows
                     if len(row["candidates"]) == 1 and row["status"] != "MULTIPLE_CANDIDATES"
                     and (row["architecture_boundary"] if role == "architecture"
                          else row["candidates"][0]["boundary"])["polyline_index"] == index]
        if route == "maximum":
            pairs = sorted(pairs, key=lambda pair: pair[1]["center_distance"], reverse=True)[:1]
        refs, messages = [], []
        for left, item in pairs:
            right = item["boundary"]
            refs.extend((_ref("architecture", left), _ref("structure", right)))
            if route == "size":
                messages.append(f'معماری {left["width"]:g} × {left["length"]:g}، '
                                f'سازه {right["width"]:g} × {right["length"]:g}')
            elif route == "source":
                messages.append(f'معماری {payload["drawings"]["architecture"]["name"]} / {left["layer"]}/{left["handle"]}، '
                                f'سازه {payload["drawings"]["structure"]["name"]} / {right["layer"]}/{right["handle"]}')
            else:
                x, y = item["center_offset_xy"]
                messages.append(f'فاصلهٔ مرکز {item["center_distance"]:g}، X={x:g}، Y={y:g}')
        respond("؛ ".join(messages) or "مورد یکتایی یافت نشد.", "مقایسهٔ ۰۴.۸", "columns",
                refs, "واحد خام ترسیم", assumptions)
    elif route in {"area", "focus", "length"}:
        kind, index = selection.get("kind"), selection.get("index")
        if kind in {"polyline", "line"} and type(index) is int and index >= 0:
            geometry = TOOLS["geometry"](data)
            shapes = geometry["polylines" if kind == "polyline" else "lines"]
            if index < len(shapes):
                shape = shapes[index]
                ref = _ref(role, shape | {"index": index}, kind)
                if route == "focus":
                    respond("شاهد انتخاب‌شده را در نقشه باز کنید.", "ارجاع به عنصر", "geometry", [ref])
                elif route == "length" and kind == "line":
                    respond(f'{shape["length"]:g} واحد خام', "طول سه‌بعدی خط", "geometry", [ref], "واحد خام")
                elif route == "area" and shape.get("area") is not None:
                    metric = "perimeter" if "محیط" in question else "area"
                    units = "واحد خام مربع" if metric == "area" else "واحد خام"
                    respond(f"{shape[metric]:g} {units}", "اندازه‌گیری پلی‌لاین", "geometry", [ref], units)
    elif route == "manual":
        dims = TOOLS["dimensions"](data)["dimensions"]
        findings = TOOLS["dimension_lines"](data, association_tolerance=0, measurement_tolerance=0)
        refs, messages = [], []
        for index, row in enumerate(dims):
            if row["dimension_text_mode"] == "MANUAL_OVERRIDE":
                refs.append(_ref(role, row | {"index": index}, "dimension"))
                messages.append(f'متن دستی «{row["raw_dimension_text"]}»، هندسه {row["geometry_measurement"]}')
        respond("؛ ".join(messages) or "متن دستی ثبت نشده است.", "بررسی متن و نقاط تعریف",
                "dimensions", refs, "واحد خام")
        answer["tool_calls"].append("dimension_lines")
        answer["limitations"].append(
            f'{len(findings["findings"])} اندازه‌گذاری بررسی شد. عدد نمایشی نیازمند بازبینی است.'
        )
    elif route == "evidence":
        rows = TOOLS["evidence"](data)["observations"]
        refs = [_ref(role, row | {"index": i}, "evidence") for i, row in enumerate(rows[:20])]
        respond(f"{len(rows)} مشاهدهٔ متن یا بلوک استخراج شد.", "استخراج شواهد CAD", "evidence", refs)
    return answer
