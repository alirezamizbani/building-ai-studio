"""View only real proposal geometry; labels escaped, no scripts or external assets."""

from html import escape
from pathlib import Path

from building_ai.building_model.proposal import ArchitecturalProposal


def proposal_svg(proposal: ArchitecturalProposal) -> str:
    points = [p for s in proposal.spaces for p in s.boundary.polygon.vertices]
    lo_x, hi_x = min(float(p.x) for p in points), max(float(p.x) for p in points)
    lo_y, hi_y = min(float(p.y) for p in points), max(float(p.y) for p in points)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{lo_x - 0.5} {-hi_y - 0.5} {hi_x - lo_x + 1} {hi_y - lo_y + 1}">',
        "<title>Research proposal — not an approved BuildingPlan</title>",
    ]
    for s in proposal.spaces:
        pts = s.boundary.polygon.vertices
        value = " ".join(f"{p.x},{-p.y}" for p in pts)
        out.append(
            f'<polygon points="{value}" fill="#d9eaf2" stroke="#354c59" stroke-width="0.02"/>'
        )
        x = sum(float(p.x) for p in pts) / len(pts)
        y = -sum(float(p.y) for p in pts) / len(pts)
        out.append(
            f'<text x="{x}" y="{y}" font-size="0.22" text-anchor="middle">{escape(s.role)}</text>'
        )
    for wall in proposal.walls:
        a, b = wall.line.start, wall.line.end
        out.append(
            f'<line x1="{a.x}" y1="{-a.y}" x2="{b.x}" y2="{-b.y}" stroke="#354c59" stroke-width="{wall.thickness_m}"/>'
        )
    for o in proposal.openings:
        a, b = o.line.start, o.line.end
        color = "#1f70bc" if o.kind == "window" else "#cc5d24"
        out.append(
            f'<line x1="{a.x}" y1="{-a.y}" x2="{b.x}" y2="{-b.y}" stroke="{color}" stroke-width="0.08"/>'
        )
    return "\n".join([*out, "</svg>"])


def write_proposal_svg(proposal: ArchitecturalProposal, path: Path) -> None:
    path.write_text(proposal_svg(proposal), encoding="utf-8")
