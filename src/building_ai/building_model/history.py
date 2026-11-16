"""Immutable snapshot changesets with validated apply/undo and stable identities."""

from .brief import FrozenModel
from .plan import BuildingPlan, stable_id


class ChangeSet(FrozenModel):
    change_id: str
    before: BuildingPlan
    after: BuildingPlan
    differences: tuple[dict, ...]

    @classmethod
    def between(cls, before: BuildingPlan, after: BuildingPlan):
        if before.project.project_id != after.project.project_id:
            raise ValueError("Changeset cannot cross projects")
        if after.design_version.parent_version_id != before.design_version.version_id:
            raise ValueError("New version must refer to its actual parent")
        old = {s.element.element_id: s for s in before.floor.spaces}
        new = {s.element.element_id: s for s in after.floor.spaces}
        if set(old) != set(new):
            raise ValueError("MVP geometry edit must preserve stable space identities")
        differences = tuple(
            _diff(before.model_dump(mode="json"), after.model_dump(mode="json"))
        )
        if all(old[key] == new[key] for key in old):
            raise ValueError("Changeset must contain a real space change")
        if not differences:
            raise ValueError("Changeset must contain a real space change")
        return cls(
            change_id=stable_id(
                before.project.project_id, "changeset", before.digest() + after.digest()
            ),
            before=before,
            after=after,
            differences=differences,
        )

    def apply(self, current: BuildingPlan, *, undo: bool = False) -> BuildingPlan:
        expected, target = (
            (self.after, self.before) if undo else (self.before, self.after)
        )
        if current.digest() != expected.digest():
            raise ValueError(
                "Stale model: changeset does not apply to this exact version"
            )
        return BuildingPlan.model_validate_json(target.model_dump_json())


def _diff(before, after, path=""):
    if before == after:
        return
    if (
        isinstance(before, dict)
        and isinstance(after, dict)
        and before.keys() == after.keys()
    ):
        for key in sorted(before):
            yield from _diff(before[key], after[key], path + "/" + key)
    elif (
        isinstance(before, list)
        and isinstance(after, list)
        and len(before) == len(after)
    ):
        for index, (old, new) in enumerate(zip(before, after, strict=True)):
            yield from _diff(old, new, path + "/" + str(index))
    else:
        yield {"path": path, "before": before, "after": after}
