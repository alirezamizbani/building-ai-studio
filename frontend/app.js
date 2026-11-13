"use strict";

const get = (id) => document.getElementById(id);
const urls = [];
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
  const segments = [];
  for (const line of analysis.lines) {
    if (segments.length === 2000) break;
    segments.push([line.start, line.end]);
  }
  let count = analysis.line_count;
  for (const polyline of analysis.polylines) {
    if (!polyline.previewable || polyline.vertex_count < 2) continue;
    const {vertices, closed} = polyline;
    const size = vertices.length - (closed ? 0 : 1);
    count += size;
    for (let i = 0; i < size && segments.length < 2000; i += 1) {
      segments.push([vertices[i], vertices[(i + 1) % vertices.length]]);
    }
  }
  get("preview-note").textContent = count > segments.length
    ? `نمایش ۲۰۰۰ قطعه از ${count} قطعه.`
    : segments.length ? "" : "خطی برای نمایش وجود ندارد.";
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
  for (const [start, end] of segments) {
    const [x1, y1] = project(start);
    const [x2, y2] = project(end);
    const samePoint = x1 === x2 && y1 === y2;
    const element = document.createElementNS(svgNamespace, samePoint ? "circle" : "line");
    const attrs = samePoint ? {cx: x1, cy: y1, r: 3} : {x1, y1, x2, y2};
    for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, value);
    svg.append(element);
  }
}

get("form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const file = get("file").files[0];
  if (!file) return;
  get("submit").disabled = true;
  get("results").hidden = true;
  get("status").textContent = "در حال تحلیل…";
  for (const url of urls.splice(0)) URL.revokeObjectURL(url);
  get("downloads").replaceChildren();
  get("metrics").replaceChildren();
  try {
    if (file.size > 2000000) throw new Error("حداکثر اندازهٔ فایل ۲٬۰۰۰٬۰۰۰ بایت است.");
    const session = await fetch("/session");
    if (!session.ok) throw new Error("شروع نشست محلی ممکن نشد.");
    const {csrf} = await session.json();
    const filename = Array.from(new TextEncoder().encode(file.name),
      (byte) => byte.toString(16).padStart(2, "0")).join("");
    const response = await fetch("/analyze", {
      method: "POST",
      headers: {"Content-Type": "application/octet-stream", "X-CSRF-Token": csrf,
        "X-DXF-Filename": filename},
      body: file,
    });
    const outputs = await response.json();
    if (!response.ok) throw new Error(outputs.error);
    const {analysis} = JSON.parse(outputs["dxf-analysis.json"]);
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
    get("results").hidden = false;
    get("status").textContent = "تحلیل انجام شد.";
  } catch (error) {
    get("status").textContent = error instanceof TypeError ? "ارتباط با سرویس محلی برقرار نشد." : error.message;
  } finally {
    get("submit").disabled = false;
  }
});
