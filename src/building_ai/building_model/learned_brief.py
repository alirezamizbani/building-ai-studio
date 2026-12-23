"""Private, bounded apartment request for the pinned learned provider.

Not an expansion of the public v1 schema or of the deterministic PlanBrief.
The provider's prompt supports only four conditions. Measured area preferences
are evaluated against output geometry, not passed off as model conditioning.
"""
from dataclasses import asdict, dataclass
from math import isfinite


@dataclass(frozen=True)
class LearnedBrief:
    bedrooms: int = 2
    bathrooms: int = 1
    balconies: int = 1
    size: str = "medium"
    target_clear_m2: float | None = None
    min_kitchen_m2: float | None = None
    min_bedroom_m2: float | None = None

    @classmethod
    def parse(cls, raw):
        if not isinstance(raw, dict) or set(raw) - set(cls.__dataclass_fields__):
            raise ValueError("Invalid learned apartment fields")
        values = {}
        # Bounded initial scope from the pinned provider's documented prompts.
        for key, lo, hi in (("bedrooms", 1, 4), ("bathrooms", 1, 2), ("balconies", 0, 2)):
            value = raw.get(key, getattr(cls(), key))
            if type(value) is not int or not lo <= value <= hi:
                raise ValueError(f"{key}: expected integer {lo}–{hi}")
            values[key] = value
        size = raw.get("size", "medium")
        if size not in ("small", "medium", "large"):
            raise ValueError("Invalid apartment size")
        values["size"] = size
        for key in ("target_clear_m2", "min_kitchen_m2", "min_bedroom_m2"):
            value = raw.get(key)
            if value is not None:
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    raise ValueError(f"{key}: expected numeric square metres")
                if not isfinite(value) or not 0 < value <= 900:
                    raise ValueError(f"{key}: invalid area")
                value = float(value)
            values[key] = value
        return cls(**values)

    def prompt(self):
        size = "" if self.size == "medium" else self.size + " "
        bath = "bathroom" if self.bathrooms == 1 else "bathrooms"
        balcony = "balcony" if self.balconies == 1 else "balconies"
        return (f"A {size}{self.bedrooms}-bedroom apartment with "
                f"{self.bathrooms} {bath} and {self.balconies} {balcony}.")

    def record(self):
        return asdict(self)
