"""Acceptance against an installed ResPlan index, through the real Studio service."""
import json
import time
from pathlib import Path

from gateway.plan_service import PlanService, default_brief


def main():
    output = Path("resplan-evidence")
    output.mkdir(exist_ok=True)
    service = PlanService()
    try:
        brief = default_brief()
        brief["layout_strategy"] = "RESPLAN_SEARCH"
        queued = service.submit(brief)
        deadline = time.monotonic() + 75
        job = queued
        while job["state"] in {"QUEUED", "RUNNING"} and time.monotonic() < deadline:
            time.sleep(0.1)
            job = service.get(queued["id"])
        (output / "job.json").write_text(json.dumps(job, indent=2, ensure_ascii=False), encoding="utf-8")
        assert job["state"] == "COMPLETED", job.get("error")
        assert job["publication"]["status"] == "PASS"
        strategy = job["result"]["strategy"]
        assert strategy["policy"] == "RESPLAN_SEARCH"
        assert strategy["reference"]["indexed_cases"] >= 100
        assert len(strategy["reference"]["retrieved_cases"]) == 8
        selected = {graph["family"] for graph in strategy["selected_graphs"]}
        assert selected
        assert any(option["family"] in selected for option in job["options"]), "No retrieved-reference graph produced a published plan"
        for option in job["options"]:
            for name in option["files"]:
                raw, _ = service.file(queued["id"], name)
                target = output / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
        print(json.dumps({"publication": job["publication"], "reference": strategy["reference"],
                          "accepted_count": len(job["options"])}, ensure_ascii=False))
    finally:
        service.close()


if __name__ == "__main__":
    main()
