"""Read-only engine evidence in the existing Studio, never model execution over HTTP."""

import stat
from html import escape
from pathlib import Path

from building_ai.building_model.proposal import ArchitecturalProposal
from building_ai.design.engines import catalog
from building_ai.verification.proposal_check import verify_proposal


def preview_snapshot(directory: Path | None):
    if directory is None:
        return None
    # Explicit startup directory, fixed filenames, no URL paths or directory traversal.
    directory = directory.absolute()
    for p in (
        *directory.parents,
        directory,
        directory / "proposal.json",
        directory / "preview.svg",
    ):
        s = p.lstat()
        if stat.S_ISLNK(s.st_mode) or getattr(s, "st_file_attributes", 0) & 0x400:
            raise ValueError(
                "Links/reparse points are not allowed in engine preview paths"
            )
    proposal_file = directory / "proposal.json"
    if proposal_file.stat().st_size > 4 * 1024**2:
        raise ValueError("Proposal too large")
    proposal = ArchitecturalProposal.model_validate_json(proposal_file.read_bytes())
    checked = verify_proposal(proposal)
    if checked["status"] != "PROPOSAL_GEOMETRY_PASS":
        raise ValueError("Rejected proposal cannot be published")
    # Rebuild in memory: no supplied SVG is trusted and no startup file is written.
    from building_ai.exporters.proposal_svg import proposal_svg

    svg = proposal_svg(proposal).encode("utf-8")
    return {
        "proposal": proposal.model_dump(mode="json"),
        "validation": checked,
        "svg": svg,
    }


def engine_page(snapshot):
    rows = "".join(
        f"<tr><td>{escape(e['id'])}</td><td>{escape(e['state'])}</td><td>{escape(', '.join(e['tasks']))}</td></tr>"
        for e in catalog()
    )
    result = "<p>پیشنهاد پژوهشی واردشده‌ای برای این نشست انتخاب نشده است.</p>"
    if snapshot:
        gaps = "".join(f"<li>{escape(g)}</li>" for g in snapshot["validation"]["gaps"])
        result = f'<h2>پیشنهاد واقعی Text2Floorplan</h2><p>کنترل هندسی پیشنهاد موفق؛ BuildingPlan پذیرفته‌شده نیست و خروجی AutoCAD مجاز نیست.</p><img src="/plan/engines/preview.svg" alt="هندسه واقعی پیشنهاد مدل"><ul>{gaps}</ul><a href="/plan/engines/proposal.json">مدل پیشنهاد</a> · <a href="/plan/engines/validation.json">کنترل مستقل</a>'
    return f'<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><title>موتورهای معماری</title><link rel="stylesheet" href="/plan/style.css"><main><a href="/plan/">بازگشت به Studio</a><h1>موتورهای معماری — وضعیت پژوهشی</h1><section><h2>اتصال واقعی</h2><p>hello اجرای مدل نیست. نمونه فقط با کلیک اجرا می‌شود.</p><div id="engine-list"></div><pre id="engine-exchange" role="status"></pre></section><script src="/plan/engines.js" defer></script><p>ثبت در فهرست به معنی نصب، اجرای موفق یا مجوز استفاده تجاری نیست.</p>{result}<table><tr><th>موتور</th><th>وضعیت ثبت‌شده</th><th>کاربرد</th></tr>{rows}</table><a href="/plan/engines/catalog.json">فهرست کامل و مجوزها</a></main></html>'.encode()
