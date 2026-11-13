"use strict";
const get = id => document.getElementById(id);
const drawings = {};
const geometry = {};
let cadTicket = 0;
let cadQueue = Promise.resolve();
let role = "architecture", view = role, version = 0, selection = null, comparison = null;
const urls = [];
const ns = "http://www.w3.org/2000/svg";
const statuses = {
  MATCH: "منطبق", POSITION_DISCREPANCY: "اختلاف موقعیت",
  SIZE_DISCREPANCY: "اختلاف ابعاد", NO_MATCH: "بدون معادل",
  MULTIPLE_CANDIDATES: "چند نامزد", NOT_EVALUATED: "ارزیابی‌نشده",
};

function reset() {
  hideCad();
  version += 1;
  selection = comparison = null;
  for (const url of urls.splice(0)) URL.revokeObjectURL(url);
  for (const id of ["findings", "answer", "downloads", "selected", "status"]) get(id).replaceChildren();
  delete get("answer").dataset.status;
  get("ai").textContent = "AI_UNAVAILABLE · ابزارهای محلی در دسترس‌اند.";
  if (view === "overlay") view = role;
  render();
  return version;
}

async function api(action, fields = {}) {
  const response = await fetch("/session");
  const {csrf} = await response.json();
  const result = await fetch("/studio-api", {
    method: "POST", headers: {"Content-Type": "application/json", "X-CSRF-Token": csrf},
    body: JSON.stringify({action, role, drawings, ...fields}),
  });
  const body = await result.json();
  if (!result.ok) throw new Error(body.error);
  return body;
}

function settings() {
  const value = id => get(id).value.trim();
  const list = id => value(id).split(",").map(x => x.trim()).filter(Boolean);
  const numeric = id => value(id) === "" ? null : Number(value(id));
  return {
    layers: {architecture: list("arch-layers"), structure: list("struct-layers")},
    confirmed_insunits_code: numeric("unit"),
    coordinate_confirmation: {
      architecture_frame: value("arch-frame"), structure_frame: value("struct-frame"),
      evidence: value("evidence"),
    },
    candidate_radius: numeric("radius"), position_tolerance: numeric("position"),
    size_tolerance: numeric("size"),
  };
}

function render(focus = []) {
  const svg = get("map");
  svg.replaceChildren();
  const active = view === "overlay" ? ["architecture", "structure"] : [view];
  const rows = [];
  for (const side of active) {
    const data = geometry[side];
    if (!data) continue;
    data.lines.slice(0, 2000).forEach((line, index) => rows.push({
      side, index, kind: "line", points: [line.start, line.end], entity: line,
    }));
    data.polylines.slice(0, 2000).forEach((poly, index) => {
      if (poly.previewable && poly.vertices.length > 1) rows.push({
        side, index, kind: "polyline", points: poly.vertices, closed: poly.closed, entity: poly,
      });
    });
  }
  for (const ref of focus) {
    if (active.includes(ref.role) && ref.anchors) rows.push({
      side: ref.role, kind: ref.kind, index: ref.index, points: ref.anchors,
      entity: {layer: ref.layer, handle: ref.handle},
    });
  }
  const matches = row => focus.some(ref =>
    ref.role === row.side && ref.kind === row.kind && ref.index === row.index);
  const all = rows.flatMap(row => row.points);
  const fit = rows.filter(matches).flatMap(row => row.points);
  if (!all.length) return;
  let scale = 1;
  for (const [x,y] of all) scale = Math.max(scale, Math.abs(x), Math.abs(y));
  let loX = Infinity, loY = Infinity, hiX = -Infinity, hiY = -Infinity;
  for (const [x,y] of fit.length ? fit : all) {
    loX = Math.min(loX,x/scale); hiX = Math.max(hiX,x/scale);
    loY = Math.min(loY,-y/scale); hiY = Math.max(hiY,-y/scale);
  }
  const span = Math.max(hiX-loX, hiY-loY, .000001);
  const pad = span * .12;
  svg.setAttribute("viewBox", [loX-pad,loY-pad,hiX-loX+2*pad,hiY-loY+2*pad].join(" "));
  for (const row of rows) {
    const shape = document.createElementNS(ns, row.closed ? "polygon" : "polyline");
    shape.setAttribute("points", row.points.map(([x,y]) => [x/scale,-y/scale].join(",")).join(" "));
    shape.classList.add(row.side);
    if (matches(row)) shape.classList.add("selected");
    if (row.kind !== "dimension") shape.addEventListener("click", () => showReferences([{
      role: row.side, index: row.index, kind: row.kind, layer: row.entity.layer, handle: row.entity.handle,
    }]));
    svg.append(shape);
  }
}

function showReferences(refs) {
  if (!get("cad-view").hidden) hideCad("شاهد در نمای تحلیلی نمایش داده می‌شود.");
  const ref = refs[0];
  if (!ref || !drawings[ref.role]) return;
  role = ref.role;
  selection = {...ref, sha256: drawings[role].sha256};
  view = refs.some(item => item.role !== role) && comparison && !comparison.comparison_limitation
    ? "overlay" : role;
  get("selected").textContent = refs.map(item => [item.role,item.layer,item.handle ?? "—"].join(" / ")).join(" · ");
  if (!ref.anchors && !["line", "polyline"].includes(ref.kind)) {
    get("selected").append(" · موقعیت نمایشی این نوع در پیش‌نمایش پشتیبانی نمی‌شود.");
  }
  render(refs);
}

async function load(side, file, current) {
  if (!file || file.size > 2000000) throw new Error("فایل DXF باید حداکثر ۲٬۰۰۰٬۰۰۰ بایت باشد.");
  const bytes = new Uint8Array(await file.arrayBuffer());
  const hash = await crypto.subtle.digest("SHA-256", bytes);
  const digest = [...new Uint8Array(hash)].map(n => n.toString(16).padStart(2,"0")).join("");
  let binary = "";
  for (let i=0; i<bytes.length; i+=8192) binary += String.fromCharCode(...bytes.subarray(i,i+8192));
  const item = {name:file.name, data:btoa(binary), sha256:digest};
  const result = await api("view",{role:side,drawings:{[side]:item}});
  if (current !== version || result.sha256 !== digest) return;
  drawings[side] = item;
  geometry[side] = result.geometry;
  get("units").textContent = Object.entries(geometry).map(([name,data]) =>
    `${name}: ${data.drawing_units.insunits_code ?? "UNKNOWN"}`).join(" · ");
  render();
}

function protect(work) {
  return async () => {
    const current = version;
    try { await work(); } catch (error) {
      if (current === version) get("status").textContent = error.message;
    }
  };
}
for (const side of ["architecture","structure"]) {
  get(side).addEventListener("change", async () => {
    delete drawings[side]; delete geometry[side];
    for (const id of ["unit", "arch-frame", "struct-frame", "evidence"]) get(id).value = "";
    view = role = side;
    const current = reset();
    try { await load(side,get(side).files[0],current); }
    catch(error) { if (current === version) get("status").textContent = error.message; }
  });
  get("show-"+side).onclick = () => { hideCad(); view = role = side; selection = null; get("selected").textContent = ""; render(); };
}
function hideCad(message = "") {
  cadTicket += 1;
  get("cad-view").hidden = true;
  get("map").hidden = false;
  get("cad-status").textContent = message;
}

get("analytic-mode").onclick = () => hideCad();
get("cad-mode").onclick = () => {
  if (view === "overlay" || !drawings[view]) {
    hideCad("برای نمای CAD یکی از دو نقشه را انتخاب کنید.");
    return;
  }
  const side = view, ticket = ++cadTicket;
  get("cad-view").hidden = false;
  get("map").hidden = true;
  get("cad-status").textContent = "در حال بازکردن DXF…";
  cadQueue = cadQueue.then(async () => {
    if (ticket !== cadTicket) return;
    try {
      const {showCad} = await import("/cad/viewer.js");
      if (ticket !== cadTicket) return;
      const drawing = drawings[side];
      const prepared = await api("cad", {role: side, drawings: {[side]: drawing}});
      if (ticket !== cadTicket || prepared.sha256 !== drawing.sha256) return;
      await showCad(get("cad-view"), {...drawing, data: prepared.data}, geometry[side].preview_bounding_box);
      if (ticket === cadTicket) get("cad-status").textContent = "نمای CAD · MLightCAD";
    } catch {
      if (ticket === cadTicket) hideCad("نمای CAD در دسترس نیست؛ نمای تحلیلی نمایش داده شد.");
    }
  });
};
get("fit").onclick = () => { hideCad(); render(); };
get("overlay").onclick = () => {
  if (!comparison || comparison.comparison_limitation) {
    get("status").textContent = "Overlay به تأیید واحد و دستگاه مشترک و اجرای مقایسه نیاز دارد.";
    return;
  }
  hideCad(); view = "overlay"; render();
};
get("sample").onclick = async () => {
  const current = reset();
  for (const key of Object.keys(drawings)) { delete drawings[key]; delete geometry[key]; }
  view = role = "architecture";
  render();
  try {
    for (const side of ["architecture","structure"]) {
      const sample = side === "architecture" && get("dimension-sample").checked ? "dimensions" : side;
      const response = await fetch("/sample-"+sample);
      if (!response.ok) throw new Error("نمونه دریافت نشد.");
      await load(side,new File([await response.blob()],sample+".dxf"),current);
      if (current !== version) return;
    }
    for (const [id,value] of Object.entries({
      "arch-layers":"ARCH_COL","struct-layers":"STRUCT_COL",unit:4,
      "arch-frame":"fixture-xy","struct-frame":"fixture-xy",
      evidence:"فقط برای دو نقشهٔ مصنوعی ستون با مبدأ و تراز مشترک",
    })) get(id).value = value;
  } catch (error) { if (current === version) get("status").textContent = error.message; }
};
get("dimension-sample").onchange = () => get("sample").click();
for (const input of document.querySelectorAll("details input")) input.oninput = reset;

get("compare").onclick = protect(async () => {
  const current = version;
  const output = await api("compare",{settings:settings()});
  if (current !== version) return;
  const report = JSON.parse(output.report);
  if (Object.entries(report.sources).some(([side,source]) => source.sha256_hex !== drawings[side]?.sha256)) return;
  comparison = report;
  get("findings").replaceChildren();
  for (const url of urls.splice(0)) URL.revokeObjectURL(url);
  get("downloads").replaceChildren();
  for (const [name,body] of Object.entries({
    "column-crosscheck.json":output.report,"column-crosscheck-manifest.json":JSON.stringify(output.manifest),
  })) {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([body],{type:"application/json"}));
    urls.push(link.href); link.download = name; link.textContent = name; get("downloads").append(link);
  }
  const reference = (side,row) => ({role:side,index:row.polyline_index,kind:"polyline",layer:row.layer,handle:row.handle});
  for (const finding of report.findings) {
    const left = finding.architecture_boundary;
    const refs = [reference("architecture",left),...finding.candidates.map(c => reference("structure",c.boundary))];
    const button = document.createElement("button");
    button.dataset.status = finding.status;
    const details = finding.candidates.map(c => {
      const b = c.boundary;
      return `${b.layer}/${b.handle} (${b.center_xy.join(",")}) ${b.width} × ${b.length} | Δ مرکز ${c.center_distance} (${c.center_offset_xy.join(",")}) | Δ ابعاد ${c.width_difference} × ${c.length_difference}`;
    });
    button.textContent = [statuses[finding.status],`${left.layer}/${left.handle} (${left.center_xy?.join(",") ?? "—"}) ${left.width ?? "—"} × ${left.length ?? "—"}`,...details].join(" · ");
    button.onclick = () => showReferences(refs);
    get("findings").append(button);
  }
  if (!report.comparison_limitation) { hideCad(); view = "overlay"; }
  get("status").textContent = report.comparison_limitation ? "مقایسه ارزیابی نشد. واحد و دستگاه را بررسی کنید." : "مقایسه انجام شد.";
  render();
});

get("chat").onsubmit = event => {
  event.preventDefault();
  const button = get("chat").querySelector("button");
  if (button.disabled) return;
  button.disabled = true;
  protect(async () => {
    const current = version;
    get("answer").replaceChildren();
    try {
      const answer = await api("ask",{
        question:get("question").value, selection, model_consent:get("consent").checked,settings:settings(),
      });
      if (current !== version || Object.entries(answer.source_sha256).some(([side,hash]) => drawings[side]?.sha256 !== hash)) return;
      get("answer").dataset.status = answer.status;
      const content = document.createElement("p");
      content.textContent = [answer.answer_fa,answer.units,answer.calculation_method,...answer.tool_calls,...answer.limitations].filter(Boolean).join(" · ");
      get("answer").append(content);
      get("ai").textContent = answer.ai_status;
      for (const ref of answer.element_references) {
        const link = document.createElement("button");
        link.textContent = `شاهد ${ref.role} / ${ref.layer} / ${ref.handle ?? "—"}`;
        link.onclick = () => showReferences([ref]);
        get("answer").append(link);
      }
    } finally { button.disabled = false; }
  })();
};
