"""One local learned-concept job within the existing Studio admission lock."""
import copy
import hashlib
import json
import os
import subprocess
import threading
from uuid import uuid4

from building_ai.building_model.learned_brief import LearnedBrief
from gateway.plan_process import PlanProcess

MAX_VECTOR_BYTES = 2 * 1024**2
SEEDS = (42, 137)


def _model_environment(folder):
    """Allow only runtime variables, with a job-local Torch cache and identity."""
    env = {k: os.environ[k] for k in ("PATH", "LANG", "LC_ALL", "TMP", "TEMP", "TMPDIR",
                                      "SYSTEMROOT", "WINDIR", "USERPROFILE", "HOME",
                                      "USERNAME", "USER", "LOGNAME", "LNAME") if k in os.environ}
    # Python 3.14 getpass.getuser() raises OSError on Windows without all four
    # identity variables; Torch imports it to determine the Inductor cache.
    if not any(env.get(k) for k in ("USERNAME", "USER", "LOGNAME", "LNAME")):
        env["USERNAME"] = "building-ai"
    cache = folder / "torch-cache"
    cache.mkdir()
    env.update(PYTHONUTF8="1", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", OMP_NUM_THREADS="2",
               MKL_NUM_THREADS="2", OPENBLAS_NUM_THREADS="2", TORCHINDUCTOR_CACHE_DIR=str(cache.resolve()))
    return env


def submit_learned(service, payload):
    from importlib.util import find_spec

    from building_ai.providers.text2floorplan import configuration
    from gateway.plan_service import MAX_JOBS, PlanError

    if (not isinstance(payload, dict)
            or not {"site_ref", "entry_x_m", "entry_y_m"} <= set(payload)
            or set(payload) - {"site_ref", "entry_x_m", "entry_y_m", "program", "engine"}):
        raise PlanError(400, "زمین و ورودی معتبر لازم است.")
    engine = payload.get("engine", "TEXT2FLOORPLAN")
    if engine not in ("TEXT2FLOORPLAN", "SITE_NATIVE"):
        raise PlanError(400, "Unsupported concept engine")
    try:
        brief = LearnedBrief.parse(payload.get("program", {}))
    except (ValueError, TypeError, OverflowError) as error:
        raise PlanError(400, str(error)) from error
    config = configuration() if engine == "TEXT2FLOORPLAN" else None
    if (engine == "TEXT2FLOORPLAN" and config is None) or any(find_spec(pkg) is None for pkg in ("shapely", "ezdxf")):
        raise PlanError(503, "مدل آموزش‌دیده نصب یا پیکربندی نشده است؛ جایگزین هندسی اجرا نمی‌شود.")
    with service.lock:
        if service.closed or service.active is not None:
            raise PlanError(409, "یک اجرای طراحی فعال است یا سرویس در حال توقف است.")
        stored = service.site_refs.get(payload["site_ref"]) if isinstance(payload["site_ref"], str) else None
        if stored is None:
            raise PlanError(400, "زمین دوباره باید باز و تأیید شود.")
        binding, witness = copy.deepcopy(stored)
        if witness.get("scope") == "INTERIOR_RECTANGLE_ONLY":
            raise PlanError(400, "مرز کامل قطعه برای مدل آموزشی تأیید نشده است.")
        from math import isfinite

        # No client-supplied geometry, raw prompt or model executable.
        try:
            entry = tuple(float(payload[k]) for k in ("entry_x_m", "entry_y_m"))
            if not all(isfinite(x) and 0 <= x <= float(binding[k])
                       for x, k in zip(entry, ("width_m", "length_m"), strict=True)):
                raise ValueError
        except (ValueError, TypeError, OverflowError) as error:
            raise PlanError(400, "موقعیت ورودی نامعتبر است.") from error
        if len(service.learned_jobs) + len(service.jobs) >= MAX_JOBS:
            raise PlanError(429, "سقف اجرای این نشست پر شده است.")
        ident = uuid4().hex
        service.learned_jobs[ident] = {"id": ident, "state": "RUNNING", "site_binding": binding,
                                       "attempts": [], "scope": "SITE_NATIVE_CONCEPT" if engine == "SITE_NATIVE" else "LEARNED_CONCEPT",
                                       "engine": engine,
                                       "program": brief.record(),
                                       "source_sha256": binding["source_sha256"]}
        service.active = "learned:" + ident
        if engine == "SITE_NATIVE":
            from gateway.site_concept_study import site_worker

            worker = threading.Thread(target=site_worker, args=(service, ident, binding, witness, entry, brief),
                                      daemon=True)
        else:
            worker = threading.Thread(target=_worker, args=(service, ident, config, binding, witness, entry, brief),
                                      daemon=True)
        service.study_thread = worker
        worker.start()
        return copy.deepcopy(service.learned_jobs[ident])


def publish_concepts(folder, candidates, summary):
    """Same bounded, hash-checked publication path for both concept engines."""
    digests, options = {}, []

    def publish(name, body):
        (folder/name).write_bytes(body)
        digests[name] = hashlib.sha256(body).hexdigest()

    for number, (report, contents) in enumerate(candidates, 1):
        prefix = f"option-{number}-"
        names = {}
        for name, body in contents.items():
            names[name] = prefix + name
            publish(names[name], body)
            if number == 1:
                publish(name, body)
        options.append({"option": number, "report": report, "files": names})
    summary = {**summary, "options": options}
    publish("comparison.json", json.dumps(summary, ensure_ascii=False, indent=2).encode())
    return {"state": "COMPLETED", "report": options[0]["report"],
            "files": digests, "options": options}


def _worker(service, ident, config, binding, witness, entry, brief):
    from shapely.geometry import Polygon, box

    from building_ai.design.learned_placement import place_learned
    from building_ai.exporters.learned_cad import export_learned_dxf, learned_svg
    from building_ai.providers.text2floorplan import (
        MODEL_ID,
        MODEL_SHA256,
        SOURCE_REVISION,
        command,
    )
    from building_ai.verification.learned_plan import (
        check_learned_vector,
        verify_placement,
    )
    from building_ai.verification.learned_review import (
        candidate_identity,
        review_learned,
        selection_key,
    )

    folder = service.root / ("learned-" + ident)
    result = {"state": "NO_SOLUTION", "error": "هیچ پیشنهاد مدل در بودجه فعلی از کنترل زمین، برنامه و هندسه عبور نکرد."}
    try:
        folder.mkdir()
        ring = binding.get("parcel_vertices_m")
        width, height = (float(binding[k]) for k in ("width_m", "length_m"))
        if not (4 <= width <= 30 and 4 <= height <= 30):
            raise ValueError("This learned experiment is limited to 4–30 m frames")
        parcel = Polygon(ring) if ring else box(0, 0, width, height)
        if not parcel.is_valid:
            raise ValueError("Invalid parcel")
        root = config[0]
        env = _model_environment(folder)
        candidates = []
        identities = set()
        prompt = brief.prompt()
        for index, seed in enumerate(SEEDS, 1):
            attempt = folder / f"attempt-{index}"
            attempt.mkdir()
            process = None
            phase = "MODEL_EXECUTION"
            try:
                args = command(config, attempt, seed, prompt)
                with (attempt / "stdout.log").open("wb") as out, (attempt / "stderr.log").open("wb") as err:
                    with service.lock:
                        if service.closed:
                            raise ValueError("Service closing")
                        process = PlanProcess(args, cwd=root, env=env, stdout=out, stderr=err,
                                              memory_bytes=6*1024**3, cpu_seconds=400)
                        service.process = process
                    try:
                        code = process.wait(timeout=180)
                    except subprocess.TimeoutExpired as error:
                        process.kill_tree()
                        raise ValueError("CPU model timed out after 180 s") from error
                files = list(attempt.glob("floorplan_*.json"))
                if code != 0:
                    raise ValueError(f"Model execution failed (exit {code}); inspect attempt logs")
                phase = "VECTOR_OUTPUT"
                if len(files) != 1 or files[0].stat().st_size > MAX_VECTOR_BYTES:
                    raise ValueError("Model did not produce exactly one bounded vector JSON; inspect attempt logs")
                raw_bytes = files[0].read_bytes()
                raw = json.loads(raw_bytes)
                phase = "GEOMETRY_CHECK"
                plan = place_learned(parcel, check_learned_vector(
                    raw, bedrooms=brief.bedrooms, bathrooms=brief.bathrooms, balconies=brief.balconies), entry)
                report = verify_placement(parcel, plan)
                report.update(model=MODEL_ID, checkpoint_sha256=MODEL_SHA256, source_revision=SOURCE_REVISION,
                              prompt=prompt, seed=raw.get("seed"), requested_seed=seed,
                              program=brief.record(),
                              source_sha256=binding["source_sha256"], placement=plan["placement"],
                              raw_vector_sha256=hashlib.sha256(raw_bytes).hexdigest(),
                              furniture="NOT_GENERATED", architectural_quality="UNVERIFIED",
                              limits="Concept, not boundary-conditioned inference; rigid placement, no code compliance")
                review = review_learned(plan, parcel, brief)
                report["concept_review"] = review
                identity = candidate_identity(plan)
                if identity in identities:
                    with service.lock:
                        service.learned_jobs[ident]["attempts"].append({
                            "seed": seed, "status": "DUPLICATE", "phase": "GEOMETRY_CHECK"})
                    continue
                phase = "CAD_EXPORT"
                cad = export_learned_dxf(parcel, plan, binding, witness["insunits"])
                contents = {"plan-source-xy.dxf": cad,
                            "plan-cad.svg": learned_svg(parcel, plan, width, height),
                            "proposal.json": raw_bytes,
                            "report.json": json.dumps(report, ensure_ascii=False, indent=2).encode()}
                identities.add(identity)
                candidates.append((report, contents))
                with service.lock:
                    service.learned_jobs[ident]["attempts"].append({"seed": seed, "status": "ACCEPTED"})
            except (ValueError, KeyError, TypeError, OSError, ArithmeticError, RuntimeError) as error:
                with service.lock:
                    service.learned_jobs[ident]["attempts"].append({
                        "seed": seed, "status": "REJECTED" if phase == "GEOMETRY_CHECK" else "ERROR",
                        "phase": phase, "reason": str(error)[:250]})
            finally:
                with service.lock:
                    if process:
                        process.close()
                    service.process = None
        if candidates:
            # Compare all bounded attempts. Publish only verified candidates.
            # The existing file names remain aliases for the recommended option.
            candidates.sort(key=lambda item: selection_key(item[0]))
            summary = {
                "program": brief.record(),
                "selection_policy": ["bedroom transit proxy", "direct exterior window proxy",
                                     "absolute target clear area error", "entry shift", "seed"],
                "scope": "text-conditioned proposals; parcel used for rigid placement and selection, not inference",
                "attempts": service.learned_jobs[ident]["attempts"],
            }
            result = publish_concepts(folder, candidates, summary)
        if result["state"] != "COMPLETED" and any(
            a["status"] == "ERROR" for a in service.learned_jobs[ident]["attempts"]
        ):
            result = {"state": "FAILED",
                      "error": "اجرای مدل یا ساخت فایل کامل نشد؛ این نتیجه رد هندسی زمین نیست. لاگ‌ها را بررسی کنید."}
    except (ValueError, OSError, TypeError, KeyError, RuntimeError) as error:
        result = {"state": "FAILED", "error": str(error)[:250]}
    finally:
        with service.lock:
            service.learned_jobs[ident].update(result)
            service.active = None
            service.study_thread = None


def learned_state(service, ident):
    from gateway.plan_service import PlanError

    with service.lock:
        if ident not in service.learned_jobs:
            raise PlanError(404, "اجرای مدل پیدا نشد.")
        return copy.deepcopy(service.learned_jobs[ident])


def learned_file(service, ident, name):
    from gateway.plan_service import PlanError

    job = learned_state(service, ident)
    # Logs from rejected attempts are allowed, but never export a failed plan.
    if name in {"attempt-1-stdout.log", "attempt-1-stderr.log", "attempt-2-stdout.log", "attempt-2-stderr.log"}:
        a, b, suffix = name.split("-")
        path = service.root / ("learned-"+ident) / (a+"-"+b) / suffix
        if not path.is_file() or job["state"] == "RUNNING" or path.stat().st_size > MAX_VECTOR_BYTES:
            raise PlanError(404, "لاگ در دسترس نیست.")
        return path.read_bytes(), "text/plain"
    if job["state"] != "COMPLETED" or name not in job.get("files", {}):
        raise PlanError(404, "خروجی طرح پذیرفته نشده است.")
    path = service.root / ("learned-"+ident) / name
    try:
        body = path.read_bytes()
    except OSError as error:
        raise PlanError(404, "فایل خروجی در دسترس نیست.") from error
    if hashlib.sha256(body).hexdigest() != job["files"][name]:
        raise PlanError(409, "یکپارچگی فایل خروجی تأیید نشد.")
    return body, {"dxf": "application/octet-stream", "svg": "image/svg+xml", "json": "application/json"}[name.rsplit(".",1)[-1]]
