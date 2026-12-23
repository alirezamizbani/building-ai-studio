"""Site-first concept job; use the existing admission and publication gates."""
import hashlib
import json


def site_worker(service, ident, binding, witness, entry, brief):
    from shapely.geometry import Polygon, box

    from building_ai.design.concept_furniture import furnish_concept
    from building_ai.design.site_concept import generate_site_concepts
    from building_ai.exporters.learned_cad import export_learned_dxf, learned_svg
    from building_ai.verification.concept_furniture import verify_furniture
    from gateway.learned_study import publish_concepts

    folder = service.root / ("learned-" + ident)
    result = {"state": "NO_SOLUTION", "error": "No verified site-first concept fits the given program."}
    try:
        folder.mkdir()
        width, height = (float(binding[k]) for k in ("width_m", "length_m"))
        if not (4 <= width <= 30 and 4 <= height <= 30):
            raise ValueError("Site concept supports 4-30 m plot frames")
        ring = binding.get("parcel_vertices_m")
        parcel = Polygon(ring) if ring else box(0, 0, width, height)
        options, statistics = generate_site_concepts(parcel, entry, brief)
        with service.lock:
            service.learned_jobs[ident]["search"] = statistics
            service.learned_jobs[ident]["attempts"] = [
                {"status": "ACCEPTED" if options else "REJECTED", "phase": "SITE_NATIVE_SEARCH",
                 "valid_layouts": statistics["valid_layouts"], "reason": None if options else
                 "No checked layout; consider target area and minimum room requirements."}]
        candidates = []
        for raw, plan, gate, review, design in options:
            if service.closed:
                raise ValueError("Service closing")
            furniture, missing = furnish_concept(plan)
            furnishing = verify_furniture(plan, furniture)
            plan["furniture"] = furniture
            furnishing.update(missing=missing, level="NOMINAL_FIT_PROBES_NOT_PROFESSIONAL_DESIGN",
                              objects=[{"room_id": item["room_id"], "kind": item["kind"],
                                        "bounds_m": list(item["geometry"].bounds)} for item in furniture])
            raw_bytes = json.dumps(raw, ensure_ascii=False, indent=2).encode()
            report = {**gate, "engine": "SITE_NATIVE", "model": None,
                      "program": brief.record(), "source_sha256": binding["source_sha256"],
                      "raw_vector_sha256": hashlib.sha256(raw_bytes).hexdigest(),
                      "placement": plan["placement"], "concept_review": review, "site_design": design,
                      "search": statistics, "furniture": furnishing,
                      "architectural_quality": "NEEDS_DESIGN_REVIEW",
                      "limits": "Site-native single-storey concept; bounded spine and service-core search; nominal furniture; no regulatory approval"}
            native = export_learned_dxf(parcel, plan, binding, witness["insunits"])
            contents = {"plan-source-xy.dxf": native,
                        "plan-cad.svg": learned_svg(parcel, plan, width, height),
                        "proposal.json": raw_bytes,
                        "report.json": json.dumps(report, ensure_ascii=False, indent=2).encode()}
            candidates.append((report, contents))
        if candidates:
            summary = {"program": brief.record(), "scope": "site-first geometry; independently checked; not neural inference",
                       "search": statistics,
                       "selection_policy": ["independent circulation", "exterior windows", "area target and room shape", "entry approach"]}
            result = publish_concepts(folder, candidates, summary)
    except (ValueError, KeyError, TypeError, OSError, ArithmeticError, RuntimeError) as error:
        result = {"state": "FAILED", "error": str(error)[:250]}
    finally:
        with service.lock:
            service.learned_jobs[ident].update(result)
            service.active = None
            service.study_thread = None
