"""PRODUCT-REVIEW-01: read-only spatial desk review; no solver/test verdict imports."""

import argparse
import hashlib
import json
import os
import shutil
from collections import deque
from decimal import Decimal
from html import escape
from pathlib import Path
from xml.etree import ElementTree as ET

DATA = Path(__file__).resolve().parents[1] / "docs/product-review"
NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)


def read(path):
    return json.loads(path.read_text())


def hashes(root):
    return {
        str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def bounds(boundary):
    pts = [(Decimal(p["x"]), Decimal(p["y"])) for p in boundary["polygon"]["vertices"]]
    return (
        min(x for x, y in pts),
        min(y for x, y in pts),
        max(x for x, y in pts),
        max(y for x, y in pts),
    )


def area(boundary):
    pts = [(Decimal(p["x"]), Decimal(p["y"])) for p in boundary["polygon"]["vertices"]]
    return (
        abs(
            sum(
                a * d - c * b
                for (a, b), (c, d) in zip(pts, pts[1:] + pts[:1], strict=True)
            )
        )
        / 2
    )


def measure(model, brief):
    # Recompute from raw coordinates, not accepted-area or prior test reports.
    o = Decimal(brief["exterior_wall_m"])
    w = Decimal(model["project"]["site"]["width_m"])
    h = Decimal(model["project"]["site"]["length_m"])
    spaces = model["floor"]["spaces"]
    by_id = {s["element"]["element_id"]: s["role"] for s in spaces}
    graph, doors, widths = {}, {}, []
    for a in model["floor"]["accesses"]:
        r = a["relation"]
        first = by_id.get(r["source_element_id"], "exterior")
        second = by_id.get(r["target_element_id"], "exterior")
        graph.setdefault(first, set()).add(second)
        graph.setdefault(second, set()).add(first)
        ab = bounds(a["opening"])
        widths.append(str(max(ab[2] - ab[0], ab[3] - ab[1])))
        if not a["exterior"]:
            doors[first if first != "circulation" else second] = bounds(a["opening"])
    hops, queue = {"exterior": 0}, deque(["exterior"])
    while queue:
        node = queue.popleft()
        for other in sorted(graph.get(node, ())):
            if other not in hops:
                hops[other] = hops[node] + 1
                queue.append(other)
    rooms = []
    for s in spaces:
        x0, y0, x1, y1 = b = bounds(s["boundary"])
        dx, dy = x1 - x0, y1 - y0
        measured = area(s["boundary"])
        assert measured == dx * dy, "This desk-review metric assumes rectangular rooms"
        contact = {}
        for key, equal, length in (
            ("-X", x0 == o, dy),
            ("+X", x1 == w - o, dy),
            ("-Y", y0 == o, dx),
            ("+Y", y1 == h - o, dx),
        ):
            if equal:
                contact[key] = str(length)
        rooms.append(
            {
                "role": s["role"],
                "label": s["label"],
                "element_id": s["element"]["element_id"],
                "bounds_m": list(map(str, b)),
                "dx_m": str(dx),
                "dy_m": str(dy),
                "area_m2": str(measured),
                "long_short_ratio": f"{max(dx, dy) / min(dx, dy):.2f}",
                "potential_envelope_contact_m": contact,
                "apertures_from_entry": hops.get(s["role"]),
                "daylight_status": "UNVERIFIED",
                "furniture_status": "UNVERIFIED",
            }
        )
    corridor = next(r for r in rooms if r["role"] == "circulation")
    cb = list(map(Decimal, corridor["bounds_m"]))
    horizontal = cb[2] - cb[0] > cb[3] - cb[1]
    axis = 0 if horizontal else 1
    kitchen, bath = doors["kitchen"], doors["bathroom"]
    low, high = max(kitchen[axis], bath[axis]), min(kitchen[axis + 2], bath[axis + 2])
    overlap = max(Decimal(0), high - low)
    mid = (low + high) / 2
    line = ((mid, cb[1]), (mid, cb[3])) if horizontal else ((cb[0], mid), (cb[2], mid))
    return {
        "status": "OBSERVED",
        "rooms": rooms,
        "site_area_m2": str(w * h),
        "net_spaces_area_m2": str(sum(Decimal(r["area_m2"]) for r in rooms)),
        "circulation_share_of_site_percent": f"{100 * Decimal(corridor['area_m2']) / (w * h):.2f}",
        "entry_target": next(n for n in graph["exterior"]),
        "observed_aperture_widths_m": widths,
        "kitchen_bath_aperture_projection_overlap_m": str(overlap),
        "alignment_line_m": [list(map(str, p)) for p in line],
        "interpretation_limit": "Projection overlap suggests a privacy risk for open apertures; actual sight, doors, smell and ventilation are UNVERIFIED.",
    }


def annotate(source, destination, option, metrics, brief):
    root = ET.parse(source).getroot()
    root.set("viewBox", "-0.7 -1.7 11.4 11")
    root.insert(
        0,
        ET.Element(
            f"{{{NS}}}rect",
            {
                "x": "-0.7",
                "y": "-1.7",
                "width": "11.4",
                "height": "11",
                "fill": "white",
            },
        ),
    )
    height = Decimal(brief["project"]["site"]["length_m"])

    def item(tag, attrs, text=None):
        node = ET.SubElement(
            root, f"{{{NS}}}{tag}", {k: str(v) for k, v in attrs.items()}
        )
        node.text = text
        return node

    for y, text in (
        ("-1.15", f"OPTION {option['option']} - PRODUCT-REVIEW-01"),
        ("-0.78", "LOCAL XY: +Y is up; geographic NORTH is UNVERIFIED"),
    ):
        item(
            "text",
            {
                "x": 5,
                "y": y,
                "text-anchor": "middle",
                "font-family": "sans-serif",
                "font-size": "0.22",
                "fill": "#183447",
            },
            text,
        )
    rooms = {r["role"]: r for r in metrics["rooms"]}
    line = metrics["alignment_line_m"]
    item(
        "line",
        {
            "x1": line[0][0],
            "y1": height - Decimal(line[0][1]),
            "x2": line[1][0],
            "y2": height - Decimal(line[1][1]),
            "stroke": "#b82a39",
            "stroke-width": "0.04",
            "stroke-dasharray": "0.09 0.06",
        },
    )
    for call in option["callouts"]:
        anchor = call["anchor"]
        if anchor == "entry":
            x, y = Decimal(brief["entry_center"]["x"]), Decimal("0.55")
        elif anchor == "opposition":
            x, y = ((Decimal(line[0][k]) + Decimal(line[1][k])) / 2 for k in (0, 1))
        else:
            x0, y0, x1, y1 = map(Decimal, rooms[anchor]["bounds_m"])
            if anchor == "circulation" and x1 - x0 < y1 - y0:
                x, y = (x0 + x1) / 2, y0 + (y1 - y0) * Decimal("0.65")
            elif anchor == "circulation":
                x, y = x0 + Decimal("0.45"), (y0 + y1) / 2
            else:
                x, y = x0 + Decimal("0.45"), y0 + Decimal("0.45")
        color = "#15624d" if call["status"] == "STRENGTH" else "#a02c39"
        item(
            "circle",
            {
                "cx": x,
                "cy": height - y,
                "r": "0.18",
                "fill": color,
                "stroke": "white",
                "stroke-width": "0.025",
            },
        )
        item(
            "text",
            {
                "x": x,
                "y": height - y + Decimal("0.065"),
                "text-anchor": "middle",
                "font-family": "sans-serif",
                "font-size": "0.20",
                "font-weight": "bold",
                "fill": "white",
            },
            str(call["number"]),
        )
    ET.ElementTree(root).write(destination, encoding="utf-8", xml_declaration=True)


def render(report, output):
    fa = {
        "living": "پذیرایی",
        "bedroom_a": "خواب A",
        "bedroom_b": "خواب B",
        "kitchen": "آشپزخانه",
        "bathroom": "سرویس",
        "circulation": "گردش",
    }
    intro = "بازبینی فضایی مستقل از PASS آزمون‌های نرم‌افزار؛ هیچ گزینه تأیید کیفیت معماری ندارد. نشانگرهای سبز مزیت نسبی و قرمز موضوع نیازمند بررسی‌اند؛ خط‌چین قرمز فقط هم‌راستایی دهانه‌هاست، نه مسیر یا تغییر طرح. بالا در تصویر +Y محلی است، نه شمال."
    sections, md = [], ["# PRODUCT-REVIEW-01 — بازبینی فضایی سه گزینه", intro]
    for opt in report["options"]:
        i, m = opt["option"], opt["metrics"]
        rows = "".join(
            f"<tr><td>{fa[r['role']]}</td><td dir=ltr>{r['dx_m']} × {r['dy_m']}</td><td>{r['area_m2']}</td><td>{r['long_short_ratio']}</td><td dir=ltr>{escape(', '.join(k + ': ' + v for k, v in r['potential_envelope_contact_m'].items()) or 'none')}</td><td>{r['apertures_from_entry']}</td></tr>"
            for r in m["rooms"]
        )
        calls = "".join(
            f"<li><b>{c['number']} — {escape(c['title'])}</b> <code>{c['status']}</code><p>{escape(c['text'])}</p></li>"
            for c in opt["callouts"]
        )
        sections.append(
            f"<section><h2>گزینه {i} — {opt['verdict']}</h2><p>{escape(opt['summary'])}</p><figure><a href='option-{i}-review.svg'><img alt='گزینه {i} با نشانگرهای بازبینی فضایی' src='option-{i}-review.svg'></a><figcaption>تصویر مشتق از SVG واقعی؛ شکل اتاق‌ها تغییر نکرده است. شماره‌ها به موارد زیر اشاره می‌کنند.</figcaption></figure><ol>{calls}</ol><h3>اندازه‌گیری مستقل از مختصات</h3><table><tr><th>فضا</th><th>ابعاد خالص متر (X×Y)</th><th>مساحت m²</th><th>طول/عرض کوتاه</th><th>تماس بالقوه با پوسته، متر</th><th>تعداد گذر از ورودی</th></tr>{rows}</table><p>گردش: {m['circulation_share_of_site_percent']}٪ زمین؛ مقصد اولیه ورود: {fa[m['entry_target']]}. عرض‌های اندازه‌گیری‌شده دهانه‌ها (متر): {', '.join(sorted(set(m['observed_aperture_widths_m'])))}. تعداد گذر از گراف دهانه‌های مدل است؛ ارزیابی مسیر با در/مبلمان نیست.</p><h3>کاربردپذیری</h3><p>{escape(opt['usability_concern'])}</p><h3>نورگیری احتمالی — UNVERIFIED</h3><p>{escape(opt['daylight_note'])}</p><p>تماس با پوسته، پنجره یا جبهه آزاد قابل نورگیری را ثابت نمی‌کند. +X شرق و +Y شمال فرض نشده‌اند.</p><h3>داده و تصمیم بعدی</h3><p>{escape(opt['next_inputs'])}</p><p><a href='sources/option-{i}/plan.svg'>SVG اصلی</a> · <a href='sources/option-{i}/model.json'>مدل اصلی</a> · <a href='sources/option-{i}/plan.dxf'>DXF اصلی</a></p></section>"
        )
        md += [
            f"\n## گزینه {i} — {opt['verdict']}",
            f"![گزینه {i}](option-{i}-review.svg)",
            opt["summary"],
        ]
        md += [
            f"- **{c['number']} / {c['status']} — {c['title']}:** {c['text']}"
            for c in opt["callouts"]
        ]
        md += [
            opt["usability_concern"],
            "**نورگیری: UNVERIFIED.** " + opt["daylight_note"],
            opt["next_inputs"],
        ]
    unknown = "".join(
        f"<li><b>{escape(u['topic'])} — UNVERIFIED</b>: {escape(u['reason'])}</li>"
        for u in report["unverified"]
    )
    page = f"<!doctype html><html lang='fa' dir='rtl'><meta charset='utf-8'><meta name='viewport' content='width=device-width'><title>PRODUCT-REVIEW-01 — سه گزینه</title><style>body{{font:17px/1.9 Tahoma,Arial,sans-serif;max-width:1150px;margin:2rem auto;padding:1rem;color:#173040;background:#f1f4f5}}section,header,aside{{background:white;padding:1.5rem;margin:1rem 0;border-radius:10px}}img{{width:100%;max-height:850px;object-fit:contain}}table{{border-collapse:collapse;width:100%;font-size:.9rem}}td,th{{border:1px solid #ccd3d7;padding:.35rem}}code{{color:#a02c39}}a{{color:#065c88}}@media print{{body{{background:white;padding:0;font-size:11pt}}section{{break-before:page}}figure{{break-inside:avoid}}img{{max-height:180mm}}}}</style><header><h1>بازبینی فضایی معماری — سه گزینه واقعی</h1><p>PRODUCT-REVIEW-01 · PR #29 · NEEDS_DESIGN_REVIEW</p><p>{intro}</p><p>نقد توسط دستیار AI پس از مشاهده هر سه تصویر و خواندن مدل خام؛ اندازه‌گیری با ابزار بدون فراخوانی موتور یا خواندن نتایج آزمون قبلی انجام شده است. این گزارش تأیید معمار مسئول نیست.</p><p><a href='review.json'>داده و مشاهدات JSON</a> · <a href='REPORT.md'>گزارش Markdown</a> · <a href='source-integrity.json'>منشأ و حفظ فایل‌ها</a></p></header><aside><h2>حدود دانسته‌ها</h2><ul>{unknown}</ul></aside>{''.join(sections)}<aside><h2>جمع‌بندی مشروط</h2><p>{escape(report['recommendation'])}</p><p>نشانگر تصویری یا تحلیل کیفی، طرح اصلاح‌شده نیست؛ هیچ پنجره، مبلمان یا هندسه فرضی افزوده نشده است.</p></aside></html>"
    (output / "index.html").write_text(page, encoding="utf-8")
    md += (
        ["\n## اطلاعات نامشخص"]
        + [
            f"- **{u['topic']}: UNVERIFIED** — {u['reason']}"
            for u in report["unverified"]
        ]
        + ["\n## نتیجه", report["recommendation"]]
    )
    (output / "REPORT.md").write_text("\n\n".join(md) + "\n", encoding="utf-8")


def build_current(product, output):
    """Fresh coordinate-based observations, never reuse historical callouts."""
    if output.resolve().is_relative_to(product.resolve()):
        raise ValueError("Review output must be separate from accepted source plans")
    from plan_acceptance import check_product

    check_product(product)
    before = hashes(product)
    brief = read(product / "brief.json")
    pin = read(DATA / "reference.json")
    options = []
    output.mkdir(parents=True, exist_ok=False)
    for index in range(1, 4):
        source = product / f"option-{index}"
        destination = output / "sources" / source.name
        destination.mkdir(parents=True)
        for name in ("model.json", "plan.svg", "plan.dxf"):
            shutil.copyfile(source / name, destination / name)
            assert hashlib.sha256((destination / name).read_bytes()).hexdigest() == before[f"{source.name}/{name}"]
        options.append({"option": index, "metrics": measure(read(source / "model.json"), brief)})
    after = hashes(product)
    assert before == after, "Review must never modify accepted input files"
    report = {
        "status": "NEEDS_DESIGN_REVIEW",
        "scope": "Fresh measured geometry only; no architectural or regulatory approval",
        "historical_reference_matches": all(before.get(k) == v for k, v in pin["reference_hashes"].items()),
        "historical_callouts_reused": False,
        "options": options,
        "source_files_unchanged": True,
        "source_hashes": before,
    }
    (output / "review.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output / "index.html").write_text(
        "<!doctype html><html><meta charset=utf-8><title>Current spatial measurements</title>"
        "<h1>NEEDS_DESIGN_REVIEW</h1><p>Measured geometry only. Daylight, furniture, privacy and professional approval remain unverified.</p>"
        "<p><a href=review.json>Measured observations and provenance</a></p>"
        + "".join(f"<h2>Option {i}</h2><img width=500 alt=\"Plan {i}\" src=\"sources/option-{i}/plan.svg\">" for i in range(1, 4))
        + "</html>", encoding="utf-8",
    )
    print(json.dumps({"status": report["status"], "options": len(options)}))


def build(product, output):
    if output.resolve().is_relative_to(product.resolve()):
        raise ValueError("Review output must be separate from accepted source plans")
    before, pin, report = (
        hashes(product),
        read(DATA / "reference.json"),
        read(DATA / "findings.json"),
    )
    for name, sha in pin["reference_hashes"].items():
        if before.get(name) != sha:
            raise ValueError(
                f"Changed reviewed source requires fresh architectural review: {name}"
            )
    assert all(u["status"] == "UNVERIFIED" for u in report["unverified"])
    assert all(
        c["status"] in {"STRENGTH", "CONCERN", "UNVERIFIED"}
        for o in report["options"]
        for c in o["callouts"]
    )
    output.mkdir(parents=True, exist_ok=False)
    brief = read(product / "brief.json")
    copied = {}
    for option in report["options"]:
        i = option["option"]
        source = product / f"option-{i}"
        option["metrics"] = measure(read(source / "model.json"), brief)
        destination = output / "sources" / f"option-{i}"
        destination.mkdir(parents=True)
        for name in ("model.json", "plan.svg", "plan.dxf"):
            shutil.copyfile(source / name, destination / name)
            key = str((source / name).relative_to(product))
            copied[key] = hashlib.sha256((destination / name).read_bytes()).hexdigest()
            assert copied[key] == before[key]
        annotate(
            source / "plan.svg",
            output / f"option-{i}-review.svg",
            option,
            option["metrics"],
            brief,
        )
    report["reference"] = pin
    report["report_run_id"] = os.environ.get("GITHUB_RUN_ID")
    render(report, output)
    (output / "review.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    after = hashes(product)
    assert before == after, "Review must never modify accepted input files"
    integrity = {
        "mission": "PRODUCT-REVIEW-01",
        "reviewed_reference": pin,
        "source_files_unchanged": True,
        "all_source_file_hashes_before": before,
        "all_source_file_hashes_after": after,
        "copied_source_hashes": copied,
        "scope": "Review overlays only; no source plan/model/CAD was edited",
        "report_file_hashes": hashes(output),
    }
    (output / "source-integrity.json").write_text(
        json.dumps(integrity, indent=2) + "\n"
    )
    print(
        json.dumps(
            {
                "mission": report["mission"],
                "review_status": report["overall"],
                "options": 3,
                "source_files_unchanged": True,
                "unknowns": "UNVERIFIED",
            }
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--product", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--current", action="store_true", help="Measure current accepted plans without historical callouts")
    args = parser.parse_args()
    if args.current:
        build_current(args.product, args.output)
    else:
        build(args.product, args.output)
