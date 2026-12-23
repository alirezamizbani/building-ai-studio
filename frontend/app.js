"use strict";

const get = (id) => document.getElementById(id);
const urls = [];
const reviewUrls = [];
let generation = 0;
let analyzed = null;
const svgNamespace = "http://www.w3.org/2000/svg";
const files = {
  "dxf-analysis.json": "گزارش تحلیل",
  "dxf-input-manifest.json": "Manifest ورودی",
  "dxf-analysis-manifest.json": "Manifest گزارش",
};

function metric(label, value) {
  const term = document.createElement("dt");
  const detail = document.createElement("dd");
  term.textContent = label;
  detail.textContent = value;
  get("metrics").append(term, detail);
}

function preview(analysis) {
  const svg = get("preview");
  svg.replaceChildren();
  window.StudioSourceProjection = null;
  const segments = [];
  for (const line of analysis.lines) {
    if (segments.length === 2000) break;
    segments.push([line.start, line.end, segments.length, line.layer]);
  }
  let count = analysis.line_count;
  for (const polyline of analysis.polylines) {
    if (!polyline.previewable || polyline.vertex_count < 2) continue;
    const {vertices, closed} = polyline;
    const size = vertices.length - (closed ? 0 : 1);
    count += size;
    for (let i = 0; i < size && segments.length < 2000; i += 1) {
      segments.push([vertices[i], vertices[(i + 1) % vertices.length], undefined, polyline.layer]);
    }
  }
  get("preview-note").textContent = count > segments.length
    ? `نمایش ۲۰۰۰ قطعه از ${count} قطعه.`
    : segments.length ? "" : "خطی برای نمایش وجود ندارد.";
  svg.classList.toggle("empty-preview", !segments.length);
  if (!segments.length) return;
  const {min, max} = analysis.preview_bounding_box;
  // Normalize before subtraction to avoid overflow for extreme finite coordinates.
  const scale = Math.max(...min.slice(0, 2).map(Math.abs), ...max.slice(0, 2).map(Math.abs)) || 1;
  const [left, bottom] = min.map((value) => value / scale);
  const [right, top] = max.map((value) => value / scale);
  const width = right - left;
  const height = top - bottom;
  const factor = Math.min(width ? 752 / width : Infinity, height ? 392 / height : Infinity);
  const project = (point) => {
    if (!Number.isFinite(factor)) return [400, 220];
    return [
      400 + (point[0] / scale - left - width / 2) * factor,
      220 - (point[1] / scale - bottom - height / 2) * factor,
    ];
  };
  window.StudioSourceProjection = {project, rawToView: factor / scale, originRaw: min.slice(0,2)};
  for (const [start, end, index, layer] of segments) {
    const [x1, y1] = project(start);
    const [x2, y2] = project(end);
    const samePoint = x1 === x2 && y1 === y2;
    const element = document.createElementNS(svgNamespace, samePoint ? "circle" : "line");
    const attrs = samePoint ? {cx: x1, cy: y1, r: 3} : {x1, y1, x2, y2};
    for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, value);
    if (index !== undefined) element.dataset.lineIndex = index;
    if (get("layer-filter")) element.dataset.layer = layer ?? "";
    svg.append(element);
  }
  if (get("layer-filter")) {
    const filter = get("layer-filter");
    filter.replaceChildren(new Option("همه لایه‌ها", ""));
    for (const layer of [...new Set(segments.map(segment => segment[3]))].sort()) {
      if (layer) filter.append(new Option(layer, layer));
    }
    get("layer-controls").hidden = false;
    const omitted = Object.entries(analysis.unsupported_entity_counts).map(([kind, n]) => `${kind}: ${n}`).join("، ");
    const unsupportedPolys = analysis.polylines.filter(poly => !poly.previewable).length;
    if (omitted || unsupportedPolys) get("preview-note").textContent += ` پیش‌نمایش ناقص است؛ عناصر خارج از پوشش: ${omitted || "—"}؛ پلی‌لاین غیرقابل نمایش: ${unsupportedPolys}.`;
  }
}

async function analyzeFile(event, unitOverride = null) {
  event.preventDefault();
  const file = get("file").files[0];
  if (!file) return;
  const current = resetAnalysis();
  if (get("source-file")) get("source-file").textContent = file.name;
  get("submit").disabled = true;
  if (get("input-evidence")) document.dispatchEvent(new CustomEvent("studio-upload-state",{detail:{busy:true}}));
  get("status").textContent = "در حال تحلیل…";
  try {
    if (file.size > 2000000) throw new Error("حداکثر اندازهٔ فایل ۲٬۰۰۰٬۰۰۰ بایت است.");
    const session = await fetch("/session");
    if (!session.ok) throw new Error("شروع نشست محلی ممکن نشد.");
    const {csrf} = await session.json();
    const filename = Array.from(new TextEncoder().encode(file.name),
      (byte) => byte.toString(16).padStart(2, "0")).join("");
    const universal = Boolean(get("input-evidence"));
    const response = await fetch(universal ? "/plan/inputs" : "/analyze", {
      method: "POST",
      headers: {"Content-Type": "application/octet-stream", "X-CSRF-Token": csrf,
        [universal ? "X-Input-Filename" : "X-DXF-Filename"]: filename,
        ...(universal && unitOverride !== null ? {"X-Site-Units": unitOverride} : {})},
      body: file,
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error);
    if (current !== generation) return;
    if (universal) {
      document.dispatchEvent(new CustomEvent("studio-input", {detail: result}));
      if (!result.dxf_outputs) {
        get("status").textContent = result.status === "ADAPTER_REQUIRED" || result.status === "UNSUPPORTED" ? "موتور خواندن این فرمت هنوز فعال نیست." : "بررسی فایل انجام شد.";
        return;
      }
    }
    const outputs = universal ? result.dxf_outputs : result;
    const {analysis, source_artifact: source} = JSON.parse(outputs["dxf-analysis.json"]);
    metric("تعداد LINE", analysis.line_count);
    metric("سایر موجودیت‌ها", analysis.modelspace_entity_count - analysis.line_count - analysis.polylines.length);
    for (const [kind, count] of Object.entries(analysis.unsupported_entity_counts)) metric(kind, count);
    metric("طول کل در واحد خام", analysis.total_line_length);
    const lengths = analysis.lines.slice(0, 2000).map((line) => line.length);
    metric("طول خطوط در واحد خام", lengths.length
      ? lengths.join("، ") + (analysis.line_count > lengths.length ? " …" : "")
      : "—");
    metric("واحد ترسیم", analysis.drawing_units.status === "UNKNOWN" ? "نامشخص (UNKNOWN)"
      : `کد INSUNITS: ${analysis.drawing_units.insunits_code}`);
    metric("Bounding Box", analysis.bounding_box
      ? `(${analysis.bounding_box.min.join(", ")}) تا (${analysis.bounding_box.max.join(", ")})`
      : "بدون محدوده");
    for (const [layer, count] of Object.entries(analysis.lines_by_layer)) metric(`لایهٔ ${layer}`, count);
    metric("Polyline باز", analysis.polyline_counts.open);
    metric("Polyline بسته", analysis.polyline_counts.closed);
    for (const [index, shape] of analysis.polylines.entries()) {
      if (!shape.closed) continue;
      metric("محیط شکل " + (index + 1), shape.perimeter ?? "محاسبه نشد");
      metric("مساحت شکل " + (index + 1) + " در واحد خام مربع", shape.area ?? "محاسبه نشد");
    }
    preview(analysis);
    if (universal) document.dispatchEvent(new Event("studio-map-rendered"));
    for (const [name, label] of Object.entries(files)) {
      const link = document.createElement("a");
      // The server supplies UTF-8 JSON text; do not parse and reserialize downloads.
      const url = URL.createObjectURL(new Blob([outputs[name]], {type: "application/json"}));
      urls.push(url);
      link.href = url;
      link.download = name;
      link.textContent = label;
      get("downloads").append(link);
    }
    if (universal && result.evidence?.conversion) {
      const link = document.createElement("a");
      const url = URL.createObjectURL(new Blob([JSON.stringify({source:result.source, evidence:result.evidence},null,2)], {type:"application/json"}));
      urls.push(url);link.href=url;link.download="dwg-source-evidence.json";link.textContent="منشأ DWG و هندسه تبدیل‌شده";
      get("downloads").append(link);
    }
    const converted = universal && result.source.extension === ".dwg";
    analyzed = converted ? null : {file, digest: source.sha256_hex, csrf, filename};
    get("review").hidden = converted;
    get("results").hidden = false;
    get("status").textContent = universal ? "" : "نقشه باز شد.";
  } catch (error) {
    if (current !== generation) return;
    get("status").textContent = error instanceof TypeError ? "ارتباط با سرویس محلی برقرار نشد." : error.message;
  } finally {
    if (current === generation) {
      get("submit").disabled = false;
      if (get("input-evidence")) document.dispatchEvent(new CustomEvent("studio-upload-state",{detail:{busy:false}}));
    }
  }
}
get("form").addEventListener("submit", analyzeFile);
get("site-unit")?.addEventListener("click", event => {
  const button = event.target.closest("button[data-unit]");
  if (button && !button.disabled) analyzeFile(event, button.dataset.unit);
});

const labels = {
  CANDIDATE_CONSISTENT: "نامزد سازگار",
  CANDIDATE_DISCREPANCY: "اختلاف عددی در نامزد هندسی؛ نیازمند بررسی",
  MULTIPLE_CANDIDATES: "چند نامزد؛ ارتباط نیازمند بررسی",
  NO_CANDIDATE: "بدون نامزد",
  NOT_EVALUATED: "خارج از پوشش",
  LIMIT_EXCEEDED: "سقف بررسی",
};

function clearReview() {
  for (const url of reviewUrls.splice(0)) URL.revokeObjectURL(url);
  for (const id of ["review-counts", "findings", "review-downloads"]) get(id).replaceChildren();
  get("preview").querySelector(".selected")?.classList.remove("selected");
  get("candidate-preview").textContent = "";
  get("review-status").textContent = "";
}

function resetAnalysis() {
  generation += 1;
  analyzed = null;
  if (get("input-evidence")) document.dispatchEvent(new Event("studio-input-reset"));
  clearReview();
  get("review").hidden = true;
  get("review-submit").disabled = false;
  get("results").hidden = true;
  for (const url of urls.splice(0)) URL.revokeObjectURL(url);
  get("downloads").replaceChildren();
  get("metrics").replaceChildren();
  get("preview").replaceChildren();
  window.StudioSourceProjection = null;
  if (get("layer-controls")) get("layer-controls").hidden = true;
  return generation;
}

get("file").addEventListener("change", () => {
  resetAnalysis();
  get("submit").disabled = false;
  get("status").textContent = "";
  if (get("input-evidence") && document.body.classList.contains("simple-view") && get("file").files.length) {
    get("form").requestSubmit();
  }
});

function showFindings(report) {
  const counts = Object.fromEntries(Object.keys(labels).map((status) => [status, 0]));
  for (const {dimension, status, candidates} of report.findings) {
    counts[status] += 1;
    const item = document.createElement("li");
    item.dataset.status = status;
    const summary = document.createElement("strong");
    summary.textContent = labels[status];
    item.append(summary);
    const evidence = document.createElement("p");
    evidence.textContent = [
      `DIMENSION: ${dimension.geometry_measurement ?? "—"}`,
      `لایه: ${dimension.layer} · Handle: ${dimension.source_handle ?? "—"}`,
      dimension.display_value_status === "TEXT_OVERRIDE_REVIEW_REQUIRED"
        ? `متن دستی نیازمند بررسی: ${dimension.raw_dimension_text}` : "",
    ].filter(Boolean).join(" | ");
    item.append(evidence);
    for (const candidate of candidates) {
      const {line, modelspace_line_index: index, absolute_length_difference: difference} = candidate;
      const row = document.createElement("p");
      row.textContent = `LINE: ${line.length} · اختلاف: ${Number(difference.toPrecision(12))} · لایه: ${line.layer} · Handle: ${line.handle ?? "—"}`;
      const segment = get("preview").querySelector(`[data-line-index="${index}"]`);
      if (segment) {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = "نمایش خط در پیش‌نمایش";
        button.addEventListener("click", () => {
          if (get("view-source")) {
            get("view-source").click();
            get("layer-filter").value = "";
            get("layer-filter").dispatchEvent(new Event("change"));
          }
          get("preview").querySelector(".selected")?.classList.remove("selected");
          segment.classList.add("selected");
          get("candidate-preview").textContent = `خط انتخاب‌شده: ${line.handle ?? index + 1}`;
          get("preview").scrollIntoView({block: "nearest"});
        });
        row.append(button);
      } else {
        row.append(" · خارج از محدوده پیش‌نمایش");
      }
      item.append(row);
    }
    get("findings").append(item);
  }
  for (const [status, label] of Object.entries(labels)) {
    const item = document.createElement("li");
    item.textContent = `${label} (${counts[status]})`;
    get("review-counts").append(item);
  }
}

get("review-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!analyzed) return;
  const current = generation;
  const {file, digest, csrf, filename} = analyzed;
  clearReview();
  get("review-submit").disabled = true;
  get("review-status").textContent = "در حال بررسی…";
  try {
    const response = await fetch("/crosscheck", {
      method: "POST",
      headers: {"Content-Type": "application/octet-stream", "X-CSRF-Token": csrf,
        "X-DXF-Filename": filename, "X-Input-SHA256": digest,
        "X-Association-Tolerance": get("association").value,
        "X-Measurement-Tolerance": get("measurement").value},
      body: file,
    });
    const outputs = await response.json();
    if (current !== generation) return;
    if (!response.ok) throw new Error(outputs.error);
    const report = JSON.parse(outputs["dxf-crosscheck.json"]);
    const source = JSON.parse(outputs["dxf-input-manifest.json"]);
    if (report.sha256_hex !== digest || source.sha256_hex !== digest) {
      throw new Error("هش فایل با تحلیل فعلی تطبیق ندارد.");
    }
    showFindings(report);
    for (const [name, content] of Object.entries(outputs)) {
      const link = document.createElement("a");
      link.href = URL.createObjectURL(new Blob([content], {type: "application/json"}));
      reviewUrls.push(link.href);
      link.download = name;
      link.textContent = name;
      get("review-downloads").append(link);
    }
    get("review-status").textContent = "بررسی انجام شد.";
  } catch (error) {
    if (current === generation) get("review-status").textContent = error.message;
  } finally {
    if (current === generation) get("review-submit").disabled = false;
  }
});

// Reuse the same real DXF upload path in the optional Studio page.
const drop = get("dxf-drop");
if (drop) {
  for (const event of ["dragenter", "dragover"]) drop.addEventListener(event, (e) => {
    e.preventDefault(); drop.classList.add("dragging");
  });
  drop.addEventListener("dragleave", () => drop.classList.remove("dragging"));
  drop.addEventListener("drop", (e) => {
    e.preventDefault(); drop.classList.remove("dragging");
    const incoming = e.dataTransfer.files;
    if (incoming.length !== 1) {
      get("status").textContent = "فقط یک فایل انتخاب کنید.";
      return;
    }
    get("file").files = incoming;
    get("file").dispatchEvent(new Event("change"));
  });
  drop.addEventListener("click", () => get("file").click());
  drop.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); get("file").click(); }
  });
}

