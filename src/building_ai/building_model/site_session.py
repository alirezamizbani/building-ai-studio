"""Private bounded session adapter to the canonical PlanBrief, not a second model."""

from decimal import Decimal, DecimalException
from uuid import NAMESPACE_URL, uuid5

from building_ai.building_model.brief import PlanBrief

REQUIRED_ANSWERS = {"occupancy": "residential", "storeys": 1, "units": 1, "bedrooms": 2}


def dimension(value):
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise ValueError("Dimensions require decimal strings or integers")  # noqa: TRY004
    try:
        number = Decimal(value)
        if not number.is_finite() or not 4 <= number <= 20 or number % Decimal("0.1"):
            raise ValueError("Dimensions must be 4–20 metres on the 0.1 metre grid")
    except DecimalException as error:
        raise ValueError("Invalid decimal dimension") from error
    return str(number)


def prepare_brief(template, session_id, source, answers, spaces=None, *, footprint_policy="FULL_SITE"):
    """Validate the single canonical Brief using measured site dimensions."""
    data = template
    data["footprint_policy"] = footprint_policy
    site = data["project"]["site"]
    identity = (
        session_id
        + ":"
        + source.get("sha256", source.get("source", {}).get("sha256", ""))
    )
    data["project"]["project_id"] = str(uuid5(NAMESPACE_URL, identity + ":project"))
    for key in ("site_id", "frame_id"):
        site[key] = str(uuid5(NAMESPACE_URL, identity + ":" + key))
    site.update(
        width_m=dimension(source["width_m"]), length_m=dimension(source["length_m"])
    )
    data["project"]["name"] = "Confirmed rectangular site experimental Brief"
    data["project"]["occupancy_description"] = "residential"
    data["entry_center"] = {
        "x": answers.get("entry_x", str(Decimal(site["width_m"]) / 2)),
        "y": "0",
    }
    if spaces is not None:
        data["spaces"] = spaces
    data["assumptions"] = [
        "Dimensions are supplied or extracted and require explicit site confirmation.",
        "One floor, one residential unit and two bedrooms require explicit answers.",
        "Experimental clear-space targets and access dimensions are not regulatory approval.",
        "Setbacks, structure, services, daylight, furniture and architectural quality remain unverified.",
        "Three predefined topology families are searched on a 0.1m grid.",
    ]
    return PlanBrief.model_validate(data)
