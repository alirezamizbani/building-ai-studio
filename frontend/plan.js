"use strict";
const $ = id => document.getElementById(id);
const labels = {living:"پذیرایی",bedroom_a:"خواب A",bedroom_b:"خواب B",kitchen:"آشپزخانه",bathroom:"سرویس",circulation:"گردش"};
const simpleView=()=>document.body.classList.contains("simple-view");
$("workspace-view").addEventListener("click",()=>{
 const simple=document.body.classList.toggle("simple-view");
 $("workspace-view").setAttribute("aria-pressed",String(!simple));
 $("workspace-view").textContent=simple?"تنظیمات پیشرفته":"نمای ساده";
 if(!simple)$("assistant-panel").open=true;
 resultContext();
});
$("nav-constraints").addEventListener("click",()=>{
 if(simpleView()&&!programMode)$("workspace-view").click();
});
const fields = ["min_area_m2","target_area_m2","max_area_m2","min_side_m","max_aspect"];
let template, csrf, polling = false, programBusy=false, programMode=false, programRevision=0, programStudy=null, zoningResult=null, zoningAlternatives=[], zoningStudyRef=null;
let currentInput=null;
let dwgReaderAvailable=false;
let siteRef=null, siteMode="manual", submittedDraft=null, resultAvailable=false, inputRevision=0, uploadBusy=false;
let activeJobId=null, resumePending=false, activeElementOption=null, activeSelectedJob=null;
let revisionBusy=false, savedRevision=null;
let assistantReady=false,assistantBusy=false,assistantProposal=null,conversation=[],pendingToolApply=null;
let originalBrief=null, suggestedRules=null, customBrief=false;
function entryLimits(){
 const half=Number(template?.entry_clear_width_m||1)/2;
 const margin=Math.ceil((half+Number(template?.exterior_wall_m||0)-1e-8)*10)/10;
 return [margin,Math.round((Number($("width").value)-margin)*10)/10];
}
function entryValid(){
 const n=Number($("entry").value),[lo,hi]=entryLimits();
 return Boolean($("entry").value)&&n>=lo&&n<=hi&&Math.abs(n*10-Math.round(n*10))<1e-7;
}
function renderEntry(){
 const svg=$("preview");
 svg.querySelector("#entry-marker")?.remove();
 const c=sourceReport?.site_candidate,p=window.StudioSourceProjection;
 if(!p||!c||siteMode!=="bound"||programMode||siteRef!==c.site_ref||!entryValid())return;
 const [x,y]=p.project(c.origin_raw.map(Number)),ppm=p.rawToView/Number(c.scale_to_m);
 const mid=x+Number($("entry").value)*ppm,half=Number(template.entry_clear_width_m)*ppm/2;
 svg.append(gridElement("path",{id:"entry-marker",d:`M${mid-half} ${y} h${half*2} M${mid} ${y} v-11`,stroke:"#ffad42","stroke-width":5,"stroke-linecap":"round","vector-effect":"non-scaling-stroke","pointer-events":"none"}));
}
$("center-entry").addEventListener("click",()=>{
 $("entry").value=String(Math.round(Number($("width").value)*5)/10);
 $("entry").dispatchEvent(new Event("input",{bubbles:true}));
});
$("review-constraints").addEventListener("click",()=>$("nav-constraints").click());
function updateGenerate(){
 $("footprint-toggle").disabled=polling||uploadBusy||programBusy||resumePending;
 $("bevel-generate").disabled=!csrf||polling||uploadBusy||programBusy;
 $("bevel-entry").readOnly=polling;
 $("bevel-request").readOnly=polling;
 document.body.classList.toggle("site-bound",siteMode==="bound");
 const width=Number($("width").value),entryOK=entryValid();
 const [lo,hi]=entryLimits();
 $("entry").min=String(lo);$("entry").max=String(hi);
 $("entry").setAttribute("aria-invalid",String(!entryOK));
 $("center-entry").disabled=polling||resumePending||programBusy||uploadBusy;
 $("file").disabled=polling||resumePending||programBusy;
 $("entry").readOnly=polling||resumePending||programBusy;
 renderEntry();
 $("generate").disabled=!template||polling||resumePending||programBusy||uploadBusy||siteMode==="pending"||!entryOK||width>20||Number($("length").value)>20;
 syncProgramSite();
 for(const id of ["mode-detail","mode-program"])$(id).disabled=polling||programBusy||resumePending;
 $("mode-program").disabled ||= currentInput?.evidence?.site_scale_witness?.scope==="INTERIOR_RECTANGLE_ONLY";
 $("resume-job").hidden=!resumePending;$("resume-job").disabled=polling||programBusy;
 syncRevisionNav();
 $("source-recovery").hidden=siteMode!=="pending"||Boolean(currentInput?.site_candidate?.site_ref||currentInput?.brief||currentInput?.evidence?.site_unit_options?.length);
 $("manual-design").hidden=siteMode!=="pending";
 $("manual-design").disabled=polling||resumePending||uploadBusy;
 $("reselect-file").disabled=polling||uploadBusy;
 for(const button of $("site-unit").children)button.disabled=polling||resumePending||programBusy||uploadBusy;
 $("apply-input").disabled=!template||polling||resumePending||programBusy||uploadBusy;
 $("recovery-note").textContent=uploadBusy?"در حال باز کردن نقشه…":currentInput?.evidence?.site_scale_witness?.reason?"مرز قابل طراحی تأیید نشد؛ برای طراحی روی همین نقشه، یک مرز بسته و واحد معتبر لازم است.":"ابتدا نقشه و واحد واقعی ترسیم را مشخص کنید.";
 $("width").readOnly=$("length").readOnly=siteMode==="bound";
 $("generate").textContent=siteMode==="bound"?(currentInput?.evidence?.site_scale_witness?.scope==="INTERIOR_RECTANGLE_ONLY"?"تولید پلان در محدوده داخلی":"تولید پلان روی زمین"):"تولید پلان آزمایشی";
 $("generate").hidden=programMode||siteMode==="pending";
 $("design-gate").textContent=siteMode==="pending"||programMode?"":!entryOK?
  `مرکز در باید بین ${lo} و ${hi} متر و با گام ۱۰ سانتی‌متر باشد. برای تنظیم خودکار «وسط ضلع» را بزنید.`:
  siteMode==="bound"?"":"برای طراحی روی زمین خودتان، نقشه را انتخاب کنید.";
 $("entry-control").hidden=programMode||siteMode==="pending";
 resultContext();assistantControls();
}
function text(tag, content) { const el=document.createElement(tag);el.textContent=content;return el; }
async function api(path, options={}) {
 let r;
 try{r=await fetch(path,{cache:"no-store",signal:AbortSignal.timeout(25000),...options});}
 catch(error){throw new Error(error.name==="TimeoutError"?"زمان انتظار پاسخ پایان یافت؛ ممکن است اجرای سرور ادامه داشته باشد.":"ارتباط با سرویس محلی برقرار نیست؛ اتصال را بررسی کنید.");}
 let data;try{data=await r.json();}catch{throw new Error(`${r.status}: پاسخ سرویس قابل خواندن نیست.`);}
 if(!r.ok)throw new Error(`${r.status}: ${data.error||"خطای درخواست"}`);return data;
}
function fileURL(id,name){return `/plan/jobs/${id}/files/${name}`;}
function link(parent,id,name,label){const a=text("a",label);a.href=fileURL(id,name);a.download=name.replaceAll("/","-");parent.append(a);}
function clearResults(){ $("simple-job-state").hidden=false;$("job-status").textContent=""; clearElementSelection();$("publication-status").textContent=""; resultAvailable=false;submittedDraft=null;$("result-context").hidden=true;$("diagnostics").hidden=true;$("diagnostic-content").replaceChildren(); $("decision-overview").hidden=true;$("decision-counts").replaceChildren();$("decision-message").textContent="";$("diagnostics").open=false; markStage("input"); $("strategy-evidence").hidden=true;$("strategy-attempts").replaceChildren();$("diversity-pairs").replaceChildren(); selectedPlan=false;setSiteOverlay(null); $("focused-plan").hidden=true;$("focused-image").removeAttribute("src");switchView("source");resetCanvasZoom();  $("plan-results").hidden=true;$("plan-cards").replaceChildren();$("versions").hidden=true;$("version-image").removeAttribute("src");$("version-diff").textContent="";$("version-downloads").replaceChildren();$("job-downloads").replaceChildren();$("job-meta").textContent="";$("job-error").textContent=""; }
function markStage(stage){for(const node of $("design-progress").children){if(node.dataset.stage===stage)node.setAttribute("aria-current","step");else node.removeAttribute("aria-current");}}
function draftSignature(){
 const brief=currentDraft();
 // Typing 10 and restoring a suggested 10.0 refer to the same door.
 if(entryValid())brief.entry_center.x=Number(brief.entry_center.x);
 return JSON.stringify({brief,siteMode,inputRevision});
}
function resultContext(){
 if(!resultAvailable||!submittedDraft||!template)return;
 const same=draftSignature()===submittedDraft;
 const node=$("result-context");node.hidden=programMode||(simpleView()&&same);node.dataset.stale=String(!same);
 $("simple-job-state").hidden=!same;
 $("element-edit").disabled=!same||!activeElementOption||!$("element-select").value||polling||resumePending;
 $("save-revision").disabled=!same||!activeSelectedJob||!activeElementOption||polling||resumePending||programBusy||revisionBusy||programMode;
 $("divider-submit").disabled=!same||!activeSelectedJob||!$("divider-select").value||polling||resumePending||programBusy||revisionBusy||programMode;
 $("swap-submit").disabled=!same||!activeSelectedJob||!$("swap-target").value||polling||resumePending||programBusy||revisionBusy||programMode;
 if(activeElementOption)$("element-context").textContent=same?"قیود قابل تغییرند؛ تولید مجدد، نسخه جدید مسئله است.":"این فضا مربوط به نسخه قبلی است؛ ابتدا نتایج را به‌روز کنید.";
 node.textContent=same?"نتایج متعلق به قیود ثبت‌شده همین اجرا هستند.":"قیود یا فایل تغییر کرده‌اند؛ این نتایج مربوط به اجرای قبلی‌اند. برای طرح جدید دوباره تولید کنید.";
}
for(const target of [$("plan-form"),$("entry")])for(const event of ["input","change"])target.addEventListener(event,()=>{
 resultContext();assistantControls();
 if(assistantProposal?.isTool&&!activeModelAvailable())clearProposal();
});
for(const id of ["width","length","entry"])$(id).addEventListener("input",updateGenerate);
function show(job){
 markStage(["QUEUED","RUNNING"].includes(job.state)?"search":["COMPLETED","NO_SOLUTION"].includes(job.state)?"verify":"input");
 $("job-status").textContent=`${job.state}${job.result?" · "+job.result.status:""}`;
 $("job-meta").textContent=`Job: ${job.id} · ${(job.transitions||[]).join(" → ")}${job.elapsed_seconds?" · "+job.elapsed_seconds.toFixed(2)+"s":""}`;
 if(job.error)$("job-error").textContent=job.error;
 if(!["COMPLETED","NO_SOLUTION"].includes(job.state))return;
 if(job.publication?.status!=="PASS"||job.publication.accepted_count!==job.options.length){$("job-status").textContent="PUBLICATION_BLOCKED";$("job-error").textContent="پذیرش مستقل خروجی تأیید نشده است؛ نقشه نمایش داده نمی‌شود.";return;}
 $("publication-status").textContent="بازخوانی مستقل سرور موفق؛ فقط کنترل هندسه، DXF، پیش‌نمایش و مقایسه در محدوده موجود."; 
 $("job-downloads").className="downloads";
 link($("job-downloads"),job.id,"run.json","گزارش واقعی Job");link($("job-downloads"),job.id,"brief.json","Brief اجراشده");
 if(["DIVIDER-EDIT-01","ROOM-SWAP-01","EDIT-SEQUENCE-01"].includes(job.result.mission)){link($("job-downloads"),job.id,"edit-parent.json","مدل والد");link($("job-downloads"),job.id,"edit-evidence.json","شواهد تغییر هندسه");}
 renderStrategy(job);resultAvailable=job.options.length>0;resultContext();
 if(!job.options.length){$("job-error").textContent=noPlanMessage(job.result);return;}
 $("plan-results").hidden=false;
 const count=job.options.length.toLocaleString("fa-IR");
 $("acceptance-note").textContent=`${count} گزینه با هندسه و فایل DXF بررسی‌شده. کیفیت معماری، نورگیری، مبلمان و ضوابط هنوز نیاز به بررسی دارند.`;
 const details=text("span"," · نتیجهٔ آزمون سه گزینه "+job.result.three_options_acceptance);
 details.className="advanced-mode";
 $("acceptance-note").append(details);
 for(const option of job.options){
  const card=document.createElement("article");card.className="plan-card";card.dataset.option=option.option;
  card.append(text("h3",`گزینه ${option.option}`));const img=document.createElement("img");img.alt=`پلان واقعی گزینه ${option.option}`;img.src=fileURL(job.id,`option-${option.option}/plan.svg`);card.append(img);const select=text("button","نمایش این گزینه");select.type="button";select.dataset.focusOption=option.option;select.setAttribute("aria-pressed","false");select.addEventListener("click",()=>focusOption(job,option));card.append(select);
  renderQuality(card,job,option);
  const table=document.createElement("table");const head=document.createElement("tr");for(const h of ["فضا","ابعاد خالص m","مساحت m²"])head.append(text("th",h));table.append(head);
  for(const room of option.rooms){const row=document.createElement("tr");for(const value of [labels[room.role]||room.label,`${room.width_m} × ${room.length_m}`,room.area_m2])row.append(text("td",value));table.append(row);}card.append(table);
  const downloads=document.createElement("div");downloads.className="downloads";
  link(downloads,job.id,`option-${option.option}/plan-share.svg`,"SVG برای اشتراک‌گذاری");
  if(job.site_binding&&job.site_scale_witness?.status==="PASS")link(downloads,job.id,`option-${option.option}/plan-source-xy.dxf`,job.site_scale_witness.unit_basis==="USER_CONFIRMED"?"DXF (XY فایل، واحد تأییدشده)":"DXF (XY و واحد فایل ورودی)");
  for(const [file,label] of [["model.json","JSON"],["plan.svg","SVG آرشیوی (جهت محلی)"],["plan.dxf","DXF (مختصات محلی، متر)"],["validation.json","کنترل هندسی"],["dxf-validation.json","بازخوانی DXF"],["areas-access.json","مساحت و دسترسی"]])link(downloads,job.id,`option-${option.option}/${file}`,label);
  card.append(downloads);$("plan-cards").append(card);
 }
 focusOption(job,job.options[0]);
 if(job.history.status==="AVAILABLE"){
  $("versions").hidden=false;$("version-note").textContent=job.history.note;
  $("version-ids").textContent=`والد: ${job.history.parent_version_id} · نسخه جدید: ${job.history.version_id}`;
  $("version-image").src=fileURL(job.id,"version-2/plan.svg");$("version-diff").textContent=JSON.stringify(job.history.diff,null,2);
  $("version-downloads").className="downloads";
  for(const [file,label] of [["version-2/model.json","مدل نسخهٔ تغییرکرده"],["version-2/plan.dxf","DXF نسخهٔ تغییرکرده"],["diff.json","Diff"],["changeset.json","ChangeSet"],["undo.json","گزارش Undo خودکار موتور"]])link($("version-downloads"),job.id,file,label);
 }
}
async function followJob(job){
 while(["QUEUED","RUNNING"].includes(job.state)){
  show(job);await new Promise(r=>setTimeout(r,250));job=await api(`/plan/jobs/${activeJobId}`);
 }
 resumePending=false;activeJobId=null;$("job-error").textContent="";show(job);
}
function jobRequestError(error){
 resumePending=Boolean(activeJobId)&&!/^404:/.test(error.message);
 if(!resumePending)activeJobId=null;
 markStage(resumePending?"search":"input");$("job-status").textContent=resumePending?"CONNECTION_INTERRUPTED":"REQUEST_ERROR";
 $("job-error").textContent=error.message+(resumePending?" اجرای قبلی را بازخوانی کنید؛ درخواست جدید ارسال نمی‌شود.":"");
}
$("resume-job").addEventListener("click",async()=>{
 if(!resumePending||!activeJobId||polling)return;
 polling=true;updateGenerate();
 try{await followJob(await api(`/plan/jobs/${activeJobId}`));}
 catch(error){jobRequestError(error);}
 finally{polling=false;updateGenerate();}
});
$("plan-form").addEventListener("submit",async event=>{
 event.preventDefault();if(!entryValid()||polling||resumePending||programBusy||uploadBusy||!template||siteMode==="pending"||Number($("width").value)>20||Number($("length").value)>20)return;
 clearResults();markStage("search");polling=true;updateGenerate();$("job-status").textContent="ارسال Brief…";
 const brief=currentDraft();submittedDraft=draftSignature();
 try{
  const job=await api("/plan/jobs",{method:"POST",headers:{"Content-Type":"application/json","X-CSRF-Token":csrf},body:JSON.stringify(brief)});
  activeJobId=job.id;await followJob(job);
 }catch(error){jobRequestError(error);}
 finally{polling=false;updateGenerate();}
});
(async()=>{
 try{
  const [session,data]=await Promise.all([api("/session"),api("/plan/brief")]);csrf=session.csrf;template=data.brief;originalBrief=structuredClone(template);
  $("width").value=template.project.site.width_m;$("length").value=template.project.site.length_m;$("entry").value=template.entry_center.x;$("budget").value=template.solve_seconds_per_family;$("layout-strategy").value=template.layout_strategy||"BASELINE";
  for(const rule of template.spaces){const row=document.createElement("tr");row.append(text("th",labels[rule.role]));for(const field of fields){const td=document.createElement("td"),input=document.createElement("input");input.id=`${rule.role}-${field}`;input.type="number";input.step="any";input.min="0.001";input.required=true;input.value=rule[field];input.setAttribute("aria-label",`${labels[rule.role]} ${field}`);td.append(input);row.append(td);}$("space-inputs").append(row);}
  for(const assumption of template.assumptions)$("assumptions").append(text("li",assumption));
  $("job-status").textContent="آماده؛ هیچ Job اجرا نشده است.";updateGenerate();assistantControls();
 }catch(error){$("job-status").textContent="UNAVAILABLE";$("job-error").textContent=error.message;}
})();

let zoom=1, panX=0, panY=0, drag=null, selectedPlan=false, activeView="source", sourceReport=null;
const inputView=$("preview"), focusView=$("focused-image");
function refreshCanvas(){
 const hasInput=activeView==="source"&&!$("results").hidden&&inputView.childElementCount>0, hasPlan=activeView==="plan"&&selectedPlan;
 const hasDocument=activeView==="source"&&!$("document-view").hidden;
 $("canvas-empty").hidden=hasInput||hasPlan||hasDocument;
 for(const id of ["zoom-in","zoom-out","zoom-fit"])$(id).disabled=!(hasInput||hasPlan);
 const w=800/zoom,h=440/zoom;
 inputView.setAttribute("viewBox",`${400-w/2+panX} ${220-h/2+panY} ${w} ${h}`);
 $("plan-layer").style.width=`${zoom*100}%`;
 $("zoom-label").textContent=Math.round(zoom*100)+"%";
 refreshMetricGrid();
}
function resetCanvasZoom(){zoom=1;panX=0;panY=0;refreshCanvas();}
function scaleCanvas(factor){zoom=Math.min(64,Math.max(1,zoom*factor));if(zoom===1){panX=0;panY=0;}refreshCanvas();}
$("zoom-in").addEventListener("click",()=>scaleCanvas(1.25));
$("zoom-out").addEventListener("click",()=>scaleCanvas(.8));
$("zoom-fit").addEventListener("click",resetCanvasZoom);
inputView.addEventListener("pointerdown",e=>{
 if(zoom===1||e.button!==0)return;
 drag={x:e.clientX,y:e.clientY,px:panX,py:panY,id:e.pointerId};inputView.setPointerCapture(e.pointerId);
});
inputView.addEventListener("pointermove",e=>{
 if(!drag||drag.id!==e.pointerId)return;
 const bounds=inputView.getBoundingClientRect();const scale=Math.min(bounds.width/(800/zoom),bounds.height/(440/zoom));
 if(scale>0){panX=drag.px-(e.clientX-drag.x)/scale;panY=drag.py-(e.clientY-drag.y)/scale;refreshCanvas();}
});
for(const ev of ["pointerup","pointercancel","lostpointercapture"])inputView.addEventListener(ev,()=>{drag=null;});
$("file").addEventListener("change",()=>{
 uploadBusy=false;
 inputRevision+=1;savedRevision=null;syncRevisionNav();
 const file=$("file").files[0];$("source-file").textContent=file?.name||"";
 $("dwg-setup-note").hidden=!file?.name.toLowerCase().endsWith(".dwg")||dwgReaderAvailable;
 // Every newly selected source requires a fresh decision, independent of its extension.
 if(siteMode==="bound"||file){
  siteRef=null;siteMode="pending";$("design-source").textContent="منبع طراحی: فایل جدید هنوز تأیید نشده است.";
  $("manual-design").hidden=false;updateGenerate();
 }
 updateGenerate();resetCanvasZoom();
});
new MutationObserver(()=>{renderView();resetCanvasZoom();}).observe($("results"),{attributes:true,attributeFilter:["hidden"]});
let activeSiteBinding=null;
// One world-coordinate grid. The source transform is the exact transform
// used to draw CAD lines; the generated plan SVG is already in metres.
function metricScale(report){
 const witness=report?.evidence?.site_scale_witness;
 if(witness?.status==="PASS")return Number(witness.scale_to_m);
 return ({1:.0254,2:.3048,4:.001,5:.01,6:1})[report?.evidence?.measured_unit]||0;
}
function gridElement(tag,attrs){const el=document.createElementNS("http://www.w3.org/2000/svg",tag);for(const [k,v] of Object.entries(attrs))el.setAttribute(k,String(v));return el;}
function paintGrid(svg,id,ppm,anchor,view){
 svg.querySelectorAll(`[data-metric-grid="${id}"]`).forEach(n=>n.remove());
 const step=Number($("metric-grid").value), pitch=ppm*step;
 if(!(Number.isFinite(pitch)&&pitch>0&&view.every(Number.isFinite)))return false;
 // Keep one-metre lines readable without painting a solid sheet at 1 cm.
 const matrix=svg.getScreenCTM();
 const screenPitch=matrix?Math.hypot(matrix.a,matrix.b)*pitch:0;
 let stride=1;
 while(screenPitch>0&&screenPitch*stride<5&&stride<1000)stride*=10;
 const visiblePitch=pitch*stride;
 svg.dataset.visibleStep=String(step*stride);
 const lineWidth=id==="plan"?1.2:1;
 const defs=gridElement("defs",{"data-metric-grid":id});
 const phase=n=>((n%visiblePitch)+visiblePitch)%visiblePitch;
 const pattern=gridElement("pattern",{id:`metric-${id}`,patternUnits:"userSpaceOnUse",width:visiblePitch,height:visiblePitch});
 pattern.setAttribute("x",phase(anchor[0]));pattern.setAttribute("y",phase(anchor[1]));
 pattern.append(gridElement("path",{d:`M 0 0 H ${visiblePitch} V ${visiblePitch} H 0 Z`,fill:"none",stroke:id==="plan"?"#344654":"#86aaba","stroke-opacity":id==="plan"?".44":".36","stroke-width":lineWidth,"vector-effect":"non-scaling-stroke"}));
 defs.append(pattern);
 const grid=gridElement("rect",{x:view[0],y:view[1],width:view[2],height:view[3],fill:`url(#metric-${id})`,"data-metric-grid":id,"pointer-events":"none"});
 // Keep rendered lines and boundary above the grid. A generated source
 // image is under the grid, so grid cells remain visible over it as well.
 const image=svg.querySelector("#source-plan-image");
 if(image){image.after(defs,grid);}else svg.prepend(defs,grid);
 svg.dataset.gridStepM=String(step);svg.dataset.gridPitch=String(pitch);svg.dataset.gridScreenPitch=String(screenPitch);
 return true;
}
function refreshMetricGrid(){
 const projection=window.StudioSourceProjection, scale=metricScale(sourceReport);
 const sourceView=inputView.getAttribute("viewBox").split(/\s+/).map(Number);
 let sourceOK=false;
 if(projection&&scale>0){
  // When a design envelope exists, use its raw lower-left origin so the
  // source grid and the local generated-plan grid have the same phase.
  const origin=(bevelActive()?sourceReport?.bevel_site:sourceReport?.site_candidate)?.origin_raw?.map(Number)||[0,0];
  sourceOK=paintGrid(inputView,"source",projection.rawToView/scale,projection.project(origin),sourceView);
 }
 else {inputView.querySelectorAll('[data-metric-grid]').forEach(n=>n.remove());delete inputView.dataset.gridStepM;delete inputView.dataset.gridPitch;delete inputView.dataset.gridScreenPitch;}
 const grid=$("plan-grid"),frame=activeElementOption?.spatial_snapshot?StudioSpatialView.frame(activeElementOption.spatial_snapshot,1):null,w=frame?.boundary.w||0,h=frame?.boundary.h||0;
 if(selectedPlan&&w>0&&h>0){const view=[-.7,-.8,w+1.4,h+2.1];grid.setAttribute("viewBox",view.join(" "));paintGrid(grid,"plan",1,[0,h],view);}
 else grid.replaceChildren();
 $("metric-grid").disabled=activeView==="source"?!sourceOK:!selectedPlan;
 const activeGrid=activeView==="source"?inputView:grid;
 const shown=Number(activeGrid.dataset.visibleStep),selected=Number($("metric-grid").value);
 $("grid-note").textContent=$("metric-grid").disabled?"":shown>selected?
  `خطوط هر ${shown} متر · برای گام ریزتر زوم کنید`:`هر خانه ${$("metric-grid").selectedOptions[0].textContent} × ${$("metric-grid").selectedOptions[0].textContent}`;
}
function renderSourceEnvelope(){
 inputView.querySelectorAll("#source-envelope").forEach(n=>n.remove());
 const p=window.StudioSourceProjection,c=sourceReport?.site_candidate;
 if(bevelActive()||!p||!c||!(Number(c.scale_to_m)>0))return;
 const origin=c.origin_raw.map(Number),s=Number(c.scale_to_m),w=Number(c.width_m)/s,h=Number(c.length_m)/s;
 const [x,y]=p.project([origin[0],origin[1]+h]);
 inputView.append(gridElement("rect",{id:"source-envelope",x,y,width:w*p.rawToView,height:h*p.rawToView,fill:"none",stroke:"#ffcc7b","stroke-width":1.5,"stroke-dasharray":"6 4","vector-effect":"non-scaling-stroke","pointer-events":"none"}));
}
function renderSourcePlan(job,option){
 inputView.querySelector("#source-plan-image")?.remove();
 const p=window.StudioSourceProjection,c=job.site_binding;
 const candidate=sourceReport?.site_candidate;
 // Same bytes do not imply the same calibrated coordinate system.
 if(!p||!c||!candidate||siteMode!=="bound"||siteRef!==candidate.site_ref||
    c.source_sha256!==sourceReport.source.sha256||c.layer!==candidate.layer||
    !["width_m","length_m","scale_to_m"].every(k=>Number(c[k])===Number(candidate[k]))||
    !c.origin_raw.every((v,i)=>Number(v)===Number(candidate.origin_raw[i])))return;
 const s=Number(c.scale_to_m),w=Number(c.width_m),h=Number(c.length_m),origin=c.origin_raw.map(Number),ppm=p.rawToView/s;
 const [x,y]=p.project([origin[0],origin[1]+h/s]);
 const image=gridElement("image",{id:"source-plan-image",href:fileURL(job.id,`option-${option.option}/plan.svg`),x:x-.7*ppm,y:y-.8*ppm,width:(w+1.4)*ppm,height:(h+2.1)*ppm,opacity:.88,"pointer-events":"none"});
 inputView.prepend(image);renderSourceEnvelope();refreshMetricGrid();
}
$("metric-grid").addEventListener("change",refreshMetricGrid);
document.addEventListener("studio-map-rendered",()=>{renderSourceEnvelope();refreshMetricGrid();drawBevelEntry();});
new ResizeObserver(()=>refreshMetricGrid()).observe($("drawing-surface"));

function setSiteOverlay(binding){
 activeSiteBinding=binding;
 if(!binding)inputView.querySelector("#source-plan-image")?.remove();
 const btn=$("site-overlay-toggle");btn.hidden=!binding;btn.setAttribute("aria-pressed","false");$("site-overlay").setAttribute("hidden","");$("site-overlay-note").hidden=true;
 if(!binding)return;
 const w=Number(binding.width_m),h=Number(binding.length_m);
 if(!(Number.isFinite(w)&&Number.isFinite(h)&&w>0&&h>0)){activeSiteBinding=null;btn.hidden=true;return;}
 $("site-overlay").setAttribute("viewBox",`-0.7 -0.8 ${w+1.4} ${h+2.1}`);
 $("site-overlay-rect").setAttribute("width",String(w));$("site-overlay-rect").setAttribute("height",String(h));
 $("site-overlay-note").textContent=`محدوده مستطیلی طراحی در فایل ${binding.filename} در مختصات محلی متر؛ مبدأ خام ${binding.origin_raw.join("، ")} و ضریب تبدیل ${binding.scale_to_m}. سایر خطوط فایل و شمال جغرافیایی نمایش/تأیید نشده‌اند.`;
 if(simpleView()){btn.setAttribute("aria-pressed","true");$("site-overlay").removeAttribute("hidden");}
}
$("site-overlay-toggle").addEventListener("click",()=>{
 if(!activeSiteBinding)return;
 const btn=$("site-overlay-toggle"),on=btn.getAttribute("aria-pressed")!=="true";btn.setAttribute("aria-pressed",String(on));$("site-overlay").toggleAttribute("hidden",!on);$("site-overlay-note").hidden=!on;
});
function focusOption(job,option){
 renderElementSelection(option);
 activeSelectedJob=job;resultContext();
 $("assistant-target").value="model";assistantControls();
 setSiteOverlay(job.site_binding||null);
 selectedPlan=true;
 $("focused-title").textContent=`پلان منتخب · گزینه ${option.option}`+(job.site_binding?` · زمین ${job.site_binding.filename} · ${job.site_binding.width_m} × ${job.site_binding.length_m} m`:" · طراحی مستقل");
 focusView.src=fileURL(job.id,`option-${option.option}/plan.svg`);
 $("focused-plan").hidden=false;
 renderSourcePlan(job,option);
 switchView(job.site_scale_witness?.scope==="INTERIOR_RECTANGLE_ONLY"&&inputView.querySelector("#source-plan-image")?"source":"plan");
 for(const button of $("plan-cards").querySelectorAll("button[data-focus-option]"))button.setAttribute("aria-pressed",String(button.dataset.focusOption===String(option.option)));
 resetCanvasZoom();
}
refreshCanvas();

function clearElementSelection(){
 activeSelectedJob=null;activeElementOption=null;$("assistant-target").value="brief";$("assistant-target-label").hidden=true;$("assistant-model-context").hidden=true;if(assistantProposal?.isTool)clearProposal();$("swap-inspector").hidden=true;$("swap-target").replaceChildren();$("swap-submit").disabled=true;$("swap-status").textContent="";$("swap-issues").replaceChildren();$("divider-inspector").hidden=true;$("divider-select").replaceChildren();$("divider-submit").disabled=true;$("divider-status").textContent="";$("divider-issues").replaceChildren();$("save-revision").disabled=true;$("revision-status").textContent="";$("space-overlay").replaceChildren();$("space-overlay").setAttribute("hidden","");
 $("element-inspector").hidden=true;$("element-select").replaceChildren();$("element-properties").replaceChildren();$("element-context").textContent="";$("element-edit").disabled=true;
}
function renderElementSelection(option){
 clearElementSelection();
 const snap=option.spatial_snapshot;
 if(!snap||snap.scope!=="detailed_single_floor")return;
 const frame=StudioSpatialView.frame(snap,1),overlay=$("space-overlay");
 activeElementOption=option;
 overlay.setAttribute("viewBox",`-0.7 -0.8 ${frame.boundary.w+1.4} ${frame.boundary.h+2.1}`);
 for(const node of frame.spaces){
  const item=text("option",labels[node.source_key]||node.label);item.value=node.node_id;$("element-select").append(item);
  const polygon=svgNode("polygon",{points:StudioSpatialView.points(node.polygon,frame.boundary),class:"space-hit","data-node-id":node.node_id});
  polygon.addEventListener("click",()=>{$("element-select").value=node.node_id;showElementProperties();});
  overlay.append(polygon);
 }
 renderDividers(option,overlay,frame);
 overlay.removeAttribute("hidden");$("element-inspector").hidden=false;showElementProperties();
}
function renderDividers(option,overlay,frame){
 const dividers=option.editable_dividers||[];
 const elements=option.spatial_snapshot.levels[0].physical_elements||[];
 $("divider-inspector").hidden=!dividers.length;
 for(const d of dividers){
  const node=elements.find(e=>e.node_id===d.wall_id&&e.kind==="wall");if(!node)continue;
  const item=text("option",(labels[d.low_role]||d.low_role)+" / "+(labels[d.high_role]||d.high_role));item.value=d.wall_id;$("divider-select").append(item);
  const polygon=svgNode("polygon",{points:StudioSpatialView.points(node.polygon,frame.boundary),class:"divider-hit","data-wall-id":d.wall_id});
  polygon.addEventListener("click",()=>{$("divider-select").value=d.wall_id;showDivider();});
  overlay.append(polygon);
 }
 showDivider();
}
function showDivider(){
 const d=activeElementOption?.editable_dividers?.find(x=>x.wall_id===$("divider-select").value);
 $("divider-direction").textContent=d?"راستای "+d.axis.toUpperCase()+"؛ مقدار مثبت، "+(labels[d.low_role]||d.low_role)+" را بزرگ‌تر و "+(labels[d.high_role]||d.high_role)+" را کوچک‌تر می‌کند.":"";
 for(const polygon of $("space-overlay").querySelectorAll(".divider-hit"))polygon.classList.toggle("selected-divider",polygon.dataset.wallId===d?.wall_id);
 resultContext();
}
$("divider-select").addEventListener("change",showDivider);
$("divider-form").addEventListener("submit",async event=>{
 event.preventDefault();
 if($("divider-submit").disabled||!activeSelectedJob||!activeElementOption)return;
 const parent=activeSelectedJob,option=activeElementOption;
 const payload={job_id:parent.id,option:option.option,command:{parent_digest:option.spatial_snapshot.source_digest,wall_id:$("divider-select").value,delta_m:$("divider-delta").value}};
 programBusy=true;updateGenerate();$("divider-status").textContent="در حال تغییر هندسه و کنترل مستقل…";$("divider-issues").replaceChildren();
 try{
  const result=await api("/plan/edit/divider",{method:"POST",headers:{"Content-Type":"application/json","X-CSRF-Token":csrf},body:JSON.stringify(payload)});
  if(result.status!=="EDIT_ACCEPTED"){
   $("divider-status").textContent="ویرایش پذیرفته نشد؛ نسخه والد بدون تغییر باقی ماند.";
   for(const issue of result.evidence?.issues||[])$("divider-issues").append(text("li",issueLabels[issue.code]||issue.code));
   return;
  }
  if(activeSelectedJob!==parent||activeElementOption!==option||draftSignature()!==submittedDraft){
   $("divider-status").textContent="نسخه فرزند پذیرفته شد اما ورودی یا گزینه فعال تغییر کرده است؛ شناسه اجرا "+result.job.id;
   return;
  }
  const signature=submittedDraft;clearResults();submittedDraft=signature;show(result.job);
  $("divider-status").textContent="دیوار و فضاهای وابسته واقعاً تغییر کردند؛ نسخه جدید پس از کنترل هندسه و DXF پذیرفته شد.";
 }catch(error){$("divider-status").textContent=error.message;}
 finally{programBusy=false;updateGenerate();}
});
function showElementProperties(){
 if(!activeElementOption)return;
 const id=$("element-select").value,node=activeElementOption.spatial_snapshot.levels[0].spaces.find(n=>n.node_id===id);
 if(!node)return;
 const room=activeElementOption.rooms.find(r=>r.role===node.source_key),root=$("element-properties");root.replaceChildren();
 if(room)for(const [label,value] of [["نام",labels[room.role]||room.label],["مساحت خالص",room.area_m2+" m²"],["ابعاد",room.width_m+" × "+room.length_m+" m"]])root.append(text("dt",label),text("dd",value));
 for(const polygon of $("space-overlay").children)polygon.classList.toggle("selected",polygon.dataset.nodeId===id);
 if(assistantProposal?.isTool&&assistantProposal.selected!==id)clearProposal();
 renderSwapTargets(id);resultContext();assistantControls();
}
function renderSwapTargets(id){
 const option=activeElementOption;
 const targets=(option?.swappable_rooms||[]).filter(pair=>pair.first_space_id===id||pair.second_space_id===id)
  .map(pair=>pair.first_space_id===id?pair.second_space_id:pair.first_space_id);
 const spaces=option?.spatial_snapshot.levels[0].spaces||[];
 $("swap-target").replaceChildren(...targets.map(target=>{
  const node=spaces.find(n=>n.node_id===target);
  const el=text("option",labels[node.source_key]||node.label);el.value=target;return el;
 }));
 $("swap-inspector").hidden=targets.length===0;
 $("swap-status").textContent="";$("swap-issues").replaceChildren();
}
$("swap-target").addEventListener("change",resultContext);
$("swap-form").addEventListener("submit",async event=>{
 event.preventDefault();
 if($("swap-submit").disabled||!activeSelectedJob||!activeElementOption)return;
 const parent=activeSelectedJob,option=activeElementOption;
 const payload={job_id:parent.id,option:option.option,command:{parent_digest:option.spatial_snapshot.source_digest,first_space_id:$("element-select").value,second_space_id:$("swap-target").value}};
 programBusy=true;updateGenerate();$("swap-status").textContent="در حال جابه‌جایی و کنترل مستقل…";$("swap-issues").replaceChildren();
 try{
  const result=await api("/plan/edit/room-swap",{method:"POST",headers:{"Content-Type":"application/json","X-CSRF-Token":csrf},body:JSON.stringify(payload)});
  if(result.status!=="EDIT_ACCEPTED"){
   $("swap-status").textContent="جابه‌جایی پذیرفته نشد؛ نسخه والد بدون تغییر باقی ماند.";
   for(const issue of result.evidence?.issues||[])$("swap-issues").append(text("li",issueLabels[issue.code]||issue.code));
   return;
  }
  if(activeSelectedJob!==parent||activeElementOption!==option||draftSignature()!==submittedDraft){
   $("swap-status").textContent="نسخه فرزند پذیرفته شد اما ورودی یا گزینه فعال تغییر کرده است؛ شناسه اجرا "+result.job.id;
   return;
  }
  const signature=submittedDraft;clearResults();submittedDraft=signature;show(result.job);
  $("element-select").value=payload.command.first_space_id;showElementProperties();
  $("swap-status").textContent="موقعیت فضاها واقعاً عوض شد؛ کنترل هندسه و DXF موفق بود.";
 }catch(error){$("swap-status").textContent=error.message;}
 finally{programBusy=false;updateGenerate();}
});
$("element-select").addEventListener("change",showElementProperties);
$("element-edit").addEventListener("click",()=>{
 if(!activeElementOption||$("element-edit").disabled)return;
 const node=activeElementOption.spatial_snapshot.levels[0].spaces.find(n=>n.node_id===$("element-select").value);
 if(node){const field=$(`${node.source_key}-target_area_m2`);if(field){field.scrollIntoView({block:"nearest"});field.focus();}}
});

function syncRevisionNav(){
 const busy=polling||programBusy||resumePending||uploadBusy||revisionBusy;
 $("revision-nav").hidden=!savedRevision;
 $("revision-undo").disabled=busy||!savedRevision?.parent_id;
 $("revision-redo").disabled=busy||!$("revision-child").value;
 $("revision-child").disabled=busy;
}
function setSavedRevision(id,links){
 savedRevision={id,parent_id:links.parent_id,children:links.children||[]};
 $("revision-child").replaceChildren(...savedRevision.children.map(child=>{const option=text("option","نسخه "+child.slice(0,8));option.value=child;return option;}));
 syncRevisionNav();
}
function requestRevision(id){if(id)document.dispatchEvent(new CustomEvent("studio:restore-plan",{detail:{id}}));}
$("revision-undo").addEventListener("click",()=>requestRevision(savedRevision?.parent_id));
$("revision-redo").addEventListener("click",()=>requestRevision($("revision-child").value));
$("revision-child").addEventListener("change",syncRevisionNav);

$("save-revision").addEventListener("click",async()=>{
 if($("save-revision").disabled||!activeSelectedJob||!activeElementOption)return;
 const jobId=activeSelectedJob.id,option=activeElementOption.option,parentId=savedRevision?.id||null;
 revisionBusy=true;programBusy=true;updateGenerate();
 $("revision-status").textContent="در حال ذخیره نسخه پذیرفته‌شده…";
 try{
  const result=await api("/plan/revisions/save",{method:"POST",headers:{"Content-Type":"application/json","X-CSRF-Token":csrf},body:JSON.stringify({job_id:jobId,option,parent_id:parentId})});
  setSavedRevision(result.id,result);
  $("revision-status").textContent="نسخه و فایل‌های معتبر ذخیره شدند.";
  document.dispatchEvent(new Event("studio:study-completed"));
 }catch(error){$("revision-status").textContent=error.message;}
 finally{revisionBusy=false;programBusy=false;updateGenerate();}
});
document.addEventListener("studio:release-plan",async event=>{
 if(!csrf||polling||programBusy||resumePending||uploadBusy||revisionBusy)return;
 const id=event.detail?.id;if(typeof id!=="string"||!/^[0-9a-f]{32}$/.test(id))return;
 revisionBusy=true;programBusy=true;updateGenerate();
 try{
  const saved=await api("/plan/studies/"+id);
  if(saved.snapshot?.job?.id===activeSelectedJob?.id||saved.snapshot?.job?.id===pendingToolApply?.parent?.id){
   throw new Error("ابتدا نسخه دیگری را در محیط طراحی فعال کنید؛ اجرای فعال آزاد نمی‌شود.");
  }
  const result=await api("/plan/revisions/release",{method:"POST",headers:{"Content-Type":"application/json","X-CSRF-Token":csrf},body:JSON.stringify({id})});
  $("study-history-status").textContent=result.status==="RELEASED"?"ظرفیت نشست آزاد شد؛ نسخه و فایل‌های ذخیره‌شده محفوظ‌اند.":"این نسخه از قبل خارج از نشست است.";
 }catch(error){$("study-history-status").textContent=error.message;}
 finally{revisionBusy=false;programBusy=false;updateGenerate();}
});
document.addEventListener("studio:restore-plan",async event=>{
 if(!template||!csrf||polling||programBusy||resumePending||uploadBusy||revisionBusy)return;
 const id=event.detail?.id;if(typeof id!=="string"||!/^[0-9a-f]{32}$/.test(id))return;
 revisionBusy=true;programBusy=true;updateGenerate();
 $("study-history-status").textContent="در حال بازخوانی مستقل نسخه…";
 try{
  const saved=await api("/plan/revisions/restore",{method:"POST",headers:{"Content-Type":"application/json","X-CSRF-Token":csrf},body:JSON.stringify({id})});
  if(saved.job.publication?.status!=="PASS"||!saved.job.options.some(o=>o.option===saved.selected))throw new Error("نسخه بازخوانی‌شده قابل پذیرش نیست.");
  clearResults();clearProposal();clearInputEvidence();$("results").hidden=true;$("preview").replaceChildren();$("file").value="";$("source-file").textContent="فایل خام بازگردانده نشده است.";
  customBrief=true;template=structuredClone(saved.brief);delete template.site_binding;
  siteRef=saved.site_ref;siteMode=siteRef?"bound":"manual";
  $("width").value=template.project.site.width_m;$("length").value=template.project.site.length_m;$("entry").value=template.entry_center.x;$("budget").value=template.solve_seconds_per_family;$("layout-strategy").value=template.layout_strategy||"BASELINE";
  for(const rule of template.spaces)for(const field of fields)$((rule.role)+"-"+field).value=rule[field];
  $("assumptions").replaceChildren(...template.assumptions.map(a=>text("li",a)));
  $("design-source").textContent=siteRef?"منبع طراحی: شاهد ذخیره‌شده زمین؛ فایل خام بازگردانده نشده است.":"منبع طراحی: Brief نسخه ذخیره‌شده.";
  setSavedRevision(saved.archive_id,saved);setProgramMode(false);submittedDraft=draftSignature();show(saved.job);focusOption(saved.job,saved.job.options.find(o=>o.option===saved.selected));
  $("revision-status").textContent="نسخه ذخیره‌شده بدون تولید مجدد باز شد. تغییر قیود به حل جدید نیاز دارد.";
  $("study-history-status").textContent="نسخه بازخوانی و در محیط طراحی فعال شد.";
 }catch(error){$("study-history-status").textContent=error.message;}
 finally{revisionBusy=false;programBusy=false;updateGenerate();}
});


// A polygon study has its own scope. Never mix its downloads with rectangular jobs.
let bevelURL=null;
function bevelActive(){return document.body.classList.contains("bevel-active");}
function resetBevel(){
 inputView.querySelector("#bevel-plan")?.remove();
 $("bevel-options").replaceChildren();
 $("bevel-state").textContent="";
 $("bevel-review").textContent="";
 if(bevelURL)URL.revokeObjectURL(bevelURL);
 bevelURL=null;
}
function bevelPoint([x,y]){
 const s=sourceReport.bevel_site;
 return window.StudioSourceProjection.project(s.origin_raw.map((v,i)=>Number(v)+(i?y:x)/Number(s.scale_to_m)));
}
function drawBevelEntry(){
 inputView.querySelector("#bevel-marker")?.remove();
 if(!bevelActive()||!window.StudioSourceProjection)return;
 const s=sourceReport.bevel_site,x=Number($("bevel-entry").value);
 if(!$("bevel-entry").checkValidity())return;
 const [px,py]=bevelPoint([x,x*s.ring[1][1]/s.width_m]);
 inputView.append(gridElement("path",{id:"bevel-marker",d:`M${px-6} ${py+13} l6 -11 6 11 Z`,fill:"#ffba56"}));
}
function chooseFootprint(on){
 if(polling||programBusy||resumePending||!currentInput?.bevel_site)return;
 clearResults();resetBevel();clearProposal();
 if(programMode)setProgramMode(false);
 siteMode="pending";siteRef=null;
 document.body.classList.toggle("bevel-active",on);
 const report=currentInput,c=report.site_candidate,w=report.evidence.site_scale_witness;
 $("bevel-panel").hidden=!on;
 $("footprint-toggle").hidden=false;
 $("footprint-toggle").textContent=on?"تغییر به مستطیل داخلی":"بازگشت به شش‌ضلعی";
 $("apply-input").hidden=on;
 $("site-default-note").hidden=true;
 $("input-summary").textContent=report.source.filename;
 $("site-size").textContent=`زمین ${Number(w.parcel_area_m2).toFixed(2)} مترمربع · `+
  (on?"هر ۶ ضلع با دو پخ شمالی":`مستطیل داخلی ${dimensions(c)} متر · فقط کادر زرد`);
 $("bevel-entry").max=String(Math.floor((report.bevel_site.width_m-.8)*10)/10);
 $("bevel-entry").value=String(report.bevel_site.entry_m);
 $("input-confirmation").textContent="";
 $("design-source").textContent=on?"مطالعه شش‌ضلعی با الگوی دوخوابه مستقل است.":"برای طراحی مستطیلی، محدوده را تأیید کنید.";
 inputView.querySelector("#bevel-marker")?.remove();
 updateGenerate();renderSourceEnvelope();drawBevelEntry();
}
$("footprint-toggle").addEventListener("click",()=>chooseFootprint(!bevelActive()));
$("bevel-entry").addEventListener("input",()=>{resetBevel();drawBevelEntry();});
 $("bevel-request").addEventListener("input",resetBevel);
function drawBevel(option){
 const group=gridElement("g",{id:"bevel-plan","pointer-events":"none"});
 const polygon=(points,attrs)=>group.append(gridElement("polygon",{points:points.map(p=>bevelPoint(p).join(",")).join(" "),...attrs}));
 const colors={living:"#f4d8a1",kitchen:"#aad9c1",bedroom_a:"#acceea",bedroom_b:"#bacee8",bathroom:"#d3c4e6",circulation:"#e1e4dc"};
 polygon(sourceReport.bevel_site.ring,{fill:"#08121a"});
 for(const [role,points] of Object.entries(option.rooms))polygon(points,{fill:colors[role],stroke:"#182936","stroke-width":.6});
 for(const [name,points] of Object.entries(option.doors))polygon(points,{fill:name==="entry"?"#ffae46":"#faf7de",stroke:"#faf7de","stroke-width":.5});
 for(const [role,points] of Object.entries(option.rooms)){
  const [xs,ys]=[0,1].map(i=>points.map(p=>p[i]));
  const [x,y]=bevelPoint([xs,ys].map(a=>(Math.min(...a)+Math.max(...a))/2));
  const size=Math.min(14,(Math.max(...xs)-Math.min(...xs))*window.StudioSourceProjection.rawToView/Number(sourceReport.bevel_site.scale_to_m)/4);
  const label=gridElement("text",{x,y:y-2,"text-anchor":"middle",fill:"#112a39","font-size":size,"font-weight":700});
  label.textContent=({bedroom_a:"خواب ۱",bedroom_b:"خواب ۲",circulation:"هال"})[role]||labels[role];
  const area=gridElement("text",{x,y:y+size,"text-anchor":"middle",fill:"#233947","font-size":size*.9,direction:"ltr"});
  area.textContent=option.areas[role]+" m²";
  group.append(label,area);
 }
 inputView.querySelector("#bevel-plan")?.remove();
 inputView.prepend(group);refreshMetricGrid();drawBevelEntry();
}
$("bevel-generate").addEventListener("click",async()=>{
 if(!bevelActive()||!csrf||polling||uploadBusy||!$("bevel-entry").reportValidity())return;
 const report=currentInput,ref=report.site_candidate.site_ref;
 resetBevel();polling=true;updateGenerate();
 $("bevel-state").textContent="در حال بررسی هندسه و فایل اتوکد…";
 try{
  const result=await api("/plan/bevel",{method:"POST",headers:{"Content-Type":"application/json","X-CSRF-Token":csrf},
   body:JSON.stringify({site_ref:ref,entry_m:Number($("bevel-entry").value),request:$("bevel-request").value.trim()})});
  if(report!==currentInput||!bevelActive())return;
  if(result.site_ref!==ref||result.source_sha256!==report.source.sha256||result.scope!=="SIX_EDGE_CONCEPT")throw new Error("منبع طرح تغییر کرده است.");
  const download=document.createElement("a");
  download.id="bevel-dxf";download.textContent="دانلود DXF در مختصات زمین";
  for(const opt of result.options){
   const button=text("button",opt.kitchen_side==="west"?"آشپزخانه غربی":"آشپزخانه شرقی");
   button.type="button";
   button.addEventListener("click",()=>{
    if(bevelURL)URL.revokeObjectURL(bevelURL);
    bevelURL=URL.createObjectURL(new Blob([opt.dxf],{type:"application/dxf"}));
    download.href=bevelURL;download.download="six-edge-"+opt.kitchen_side+".dxf";
    for(const node of $("bevel-options").querySelectorAll("button"))node.setAttribute("aria-pressed",String(node===button));
    drawBevel(opt);
     const targets=Object.entries(result.preferences?.targets_m2||{}).map(([role,area])=>`${labels[role]||role}: هدف ${area}، حاصل ${opt.areas[role]} مترمربع`);
     const review=result.review;
     $("bevel-review").textContent=[review?`بررسی مستقل: ${review.checked} گزینه، ${review.rejected} ردشده، ${review.accepted} پذیرفته‌شده`:"",result.model_calls?"مدل محلی: ۱ فراخوانی (مساحت هدف تضمین نشده)":"",...targets].filter(Boolean).join(" · ");
   });
   $("bevel-options").append(button);
  }
  $("bevel-options").append(download);
  $("bevel-options").firstElementChild.click();
  $("bevel-state").textContent="هر دو پخ در اتاق‌های شمالی لحاظ شد.";
 }catch(error){if(currentInput===report){resetBevel();$("bevel-state").textContent=error.message;}}
 finally{polling=false;updateGenerate();}
});

function clearInputEvidence(){
 resetBevel();$("bevel-request").value="";document.body.classList.remove("bevel-active");
 $("bevel-panel").hidden=true;$("footprint-toggle").hidden=true;
 if(!polling&&(resultAvailable||$("job-error").textContent||assistantProposal)){clearResults();clearProposal();}
 $("site-default-note").hidden=true;
 inputRevision+=1;savedRevision=null;syncRevisionNav();
 currentInput=null;sourceReport=null;$("site-size").textContent="";$("unit-calibration").hidden=true;$("site-unit").replaceChildren();$("unit-note").textContent="";
 // Re-analysis must also invalidate an earlier explicit manual decision.
 if(siteMode==="bound"||$("file").files[0]){siteRef=null;siteMode="pending";$("design-source").textContent="منبع طراحی: فایل هنوز تأیید نشده است.";updateGenerate();}$("input-evidence").hidden=true;$("input-technical").hidden=true;$("apply-input").hidden=true;
 $("input-checks").replaceChildren();$("input-next").textContent="";$("document-content").replaceChildren();$("document-view").hidden=true;
 $("input-summary").textContent="";$("input-details").textContent="";$("input-confirmation").textContent="";switchView("source");
}
document.addEventListener("studio-input-reset",clearInputEvidence);
document.addEventListener("studio-upload-state",event=>{uploadBusy=event.detail.busy;updateGenerate();});
$("reselect-file").addEventListener("click",()=>$("file").click());
document.addEventListener("studio-input",event=>{
 const report=event.detail;currentInput=report;sourceReport=report;
 $("input-technical").hidden=false;
 const source=report.source;
 $("source-file").textContent=source.filename;
 $("input-evidence").hidden=false;$("input-review-details").open=!simpleView();
 const statuses={EXTRACTED:report.dxf_outputs?"نقشه خوانده شد":"محتوا خوانده شد",BRIEF_READY:"مشخصات طراحی آماده تأیید",ADAPTER_REQUIRED:"فرمت شناسایی‌شده بر اساس پسوند؛ موتور استخراج نصب/متصل نیست",UNSUPPORTED:"فرمت پشتیبانی نمی‌شود"};
 $("input-summary").textContent=`${source.filename} · ${statuses[report.status]||report.status}`;
 if(source.extension===".dwg"&&report.status==="ADAPTER_REQUIRED")$("input-summary").textContent="خواننده DWG نصب نیست؛ راه‌اندازی یک‌باره لازم است.";
 $("input-details").textContent=JSON.stringify({source,evidence:report.evidence,adapter:report.adapter,site_candidate:report.site_candidate,brief:report.brief},null,2);
 // An extracted text/document or a proposal without a server witness is not design input.
 $("apply-input").hidden=!(report.brief||report.site_candidate?.site_ref);
 renderUnitOptions(report);
 siteMode="pending";siteRef=null;$("design-source").textContent="منبع طراحی: فایل هنوز تأیید نشده است.";updateGenerate();
 if(report.site_candidate){
  const c=report.site_candidate,w=report.evidence.site_scale_witness,inside=w.scope==="INTERIOR_RECTANGLE_ONLY";
  const size=dimensions(c);
  const measured=report.evidence.site_unit_options?.find(o=>o.unit===w.insunits);
  const full=measured?.parcel?dimensions(measured)+" متر · ":"";
  $("site-size").textContent=inside?
   `زمین ${full}${formatSize(w.parcel_area_m2)} مترمربع · محدوده پیشنهادی داخل مرز ${size} متر · طراحی فقط در کادر زرد`:
   `زمین ${size} متر · ${formatSize(Number(c.width_m)*Number(c.length_m))} مترمربع`;
  $("apply-input").textContent=inside?"تأیید محدوده داخل زمین":report.site_defaults?"تأیید زمین":"بررسی ظرفیت زمین";
 }else if(report.dxf_outputs&&!report.evidence?.site_unit_options?.length){
  $("input-confirmation").textContent="برای طراحی، یک مرز بسته و بدون شکاف روی یک لایه لازم است.";
 }else if(report.brief){$("apply-input").textContent="اعمال نیازهای طراحی";}
 renderInputChecks(report);renderDocument(report);switchView("source");
 if(report.bevel_site)chooseFootprint(true);
});
$("apply-input").addEventListener("click",()=>{
 if(!currentInput||!template||polling||resumePending||programBusy||uploadBusy){$("input-confirmation").textContent="کمی صبر کنید تا بررسی فایل تمام شود.";return;}
 const report=currentInput;

 if(!report.brief&&!report.site_candidate?.site_ref){$("input-confirmation").textContent="فایل هنوز شاهد معتبر قابل انتقال به طراحی ندارد.";return;}
 clearResults();
 if(report.brief){
  siteMode="manual";siteRef=null;customBrief=true;template=structuredClone(report.brief);delete template.site_binding;
  $("width").value=template.project.site.width_m;$("length").value=template.project.site.length_m;$("entry").value=template.entry_center.x;$("budget").value=template.solve_seconds_per_family;$("layout-strategy").value=template.layout_strategy||"BASELINE";
  for(const rule of template.spaces)for(const field of fields)$(`${rule.role}-${field}`).value=rule[field];
  $("assumptions").replaceChildren(...template.assumptions.map(a=>text("li",a)));
  $("design-source").textContent="منبع طراحی: Brief تأییدشده از "+report.source.filename+"؛ تغییرات فرم نیز اعمال می‌شوند.";
  $("input-confirmation").textContent="Brief به فرم واقعی حل‌گر منتقل شد. قیود را مرور و تولید پلان را انتخاب کنید.";
 }else if(report.site_candidate?.site_ref){
  siteRef=report.site_candidate.site_ref;siteMode="bound";
  if(report.evidence?.site_scale_witness?.scope==="INTERIOR_RECTANGLE_ONLY"&&programMode)setProgramMode(false);
  $("width").value=report.site_candidate.width_m;$("length").value=report.site_candidate.length_m;
  const defaults=report.site_defaults;
  $("entry").value=defaults?.entry_m||"";
  if(!customBrief&&defaults){
   const rules=defaults.spaces||originalBrief.spaces;
   for(const rule of rules)for(const field of fields)$(rule.role+"-"+field).value=rule[field];
   template.corridor_clear_width_m=defaults.corridor_clear_width_m||originalBrief.corridor_clear_width_m;
   suggestedRules=defaults.spaces||null;
  }
  $("site-default-note").hidden=!defaults;
  $("site-default-note").textContent=customBrief?"نیازهای ویرایش‌شده حفظ شد.":`پیشنهاد اولیه دوخوابه · راهرو ${template.corridor_clear_width_m} متر · برای تغییر جای در روی ضلع پایین کلیک کنید.`;
  $("design-source").textContent="منبع طراحی: ابعاد تأییدشده از "+report.source.filename+"؛ سایر قیود از فرم فعال.";
  $("input-confirmation").textContent="مرکز در قابل تغییر است. برای جابه‌جایی، روی ضلع پایین کلیک کنید.";
 }
 $("input-review-details").open=false;$("unit-calibration").open=false;$("apply-input").hidden=true;
 $("input-summary").textContent=report.source.filename+" · زمین / اطلاعات تأیید شد";
 $("manual-design").hidden=true;updateGenerate();if(siteMode==="bound"&&report.evidence?.site_scale_witness?.scope!=="INTERIOR_RECTANGLE_ONLY"&&(Number($("width").value)>20||Number($("length").value)>20)){setProgramMode(true);$("program-panel").scrollIntoView({block:"nearest"});}else if(simpleView())$("entry-control").scrollIntoView({block:"nearest"});else $("design-controls").scrollIntoView({block:"nearest"});
});
(async()=>{
 try{
  const data=await api("/plan/inputs/catalog");
  for(const row of data.formats)$("input-catalog").append(text("li",`${row.extension} · ${row.adapter} · ${row.status==="AVAILABLE"?"فعال (استخراج محدود)":"در انتظار آداپتور"}`));
  const dwg=data.formats.find(row=>row.extension===".dwg");
  dwgReaderAvailable=dwg?.status==="AVAILABLE";
  $("dwg-setup-note").hidden=dwgReaderAvailable||!$("file").files[0]?.name.toLowerCase().endsWith(".dwg");
  $("dwg-setup-note").textContent="برای باز کردن DWG، خواننده محلی را یک بار با scripts/install-dwg-reader.ps1 نصب کنید.";
 }catch(error){$("input-catalog").append(text("li","فهرست موتورهای ورودی در دسترس نیست."));}
})();

function renderView(){
 const source=activeView==="source";
 $("drawing-surface").classList.toggle("source-mode",source);
 $("drawing-surface").classList.toggle("plan-mode",!source);
 $("view-source").setAttribute("aria-pressed",String(source));
 $("view-plan").setAttribute("aria-pressed",String(!source));
 $("view-plan").disabled=!selectedPlan;
 $("focused-plan").hidden=!selectedPlan;
 $("view-context").textContent=source?(sourceReport?.source.filename||"بدون فایل فعال")+(inputView.querySelector("#source-plan-image")?" · طرح منطبق بر مختصات فایل":""):"پلان پیشنهادی؛ تأیید معماری نشده";
 $("viewer-title").textContent=source?"فایل اصلی · پیش‌نمایش در حد پوشش":"پلان پیشنهادی · خروجی حل‌گر";
 if(source){
  $("canvas-empty").textContent=sourceReport?"این فایل هنوز نقشه قابل نمایش ندارد. پیام بررسی فایل را ببینید.":"نقشه زمین را باز کنید تا اینجا نمایش داده شود.";
 }
}
function switchView(mode){
 if(mode==="plan"&&!selectedPlan)return;
 activeView=mode;renderView();resetCanvasZoom();
}
$("view-source").addEventListener("click",()=>switchView("source"));
$("view-plan").addEventListener("click",()=>switchView("plan"));
$("layer-filter").addEventListener("change",()=>{
 const selected=$("layer-filter").value;
 for(const node of inputView.querySelectorAll("[data-layer]"))node.classList.toggle("layer-hidden",Boolean(selected)&&node.dataset.layer!==selected);
});
inputView.addEventListener("click",event=>{
 if(bevelActive()&&!polling&&window.StudioSourceProjection){
  const matrix=inputView.getScreenCTM(),s=sourceReport.bevel_site;
  if(!matrix)return;
  const point=new DOMPoint(event.clientX,event.clientY).matrixTransform(matrix.inverse());
  const [left,bottom]=bevelPoint([0,0]),ppm=window.StudioSourceProjection.rawToView/Number(s.scale_to_m);
  const x=Math.round((point.x-left)*10/ppm)/10;
  if(Math.abs(point.y-bottom)<14/matrix.a&&x>=.8&&x<=s.width_m-.8){
   $("bevel-entry").value=String(x);$("bevel-entry").dispatchEvent(new Event("input"));
  }
  return;
 }
 if(siteMode==="bound"&&activeView==="source"&&!programBusy&&!polling&&sourceReport?.site_candidate&&window.StudioSourceProjection){
  const c=sourceReport.site_candidate,p=window.StudioSourceProjection,scale=Number(c.scale_to_m),origin=c.origin_raw.map(Number),matrix=inputView.getScreenCTM();
  if(matrix){const point=new DOMPoint(event.clientX,event.clientY).matrixTransform(matrix.inverse()),[left,bottom]=p.project(origin),ppm=p.rawToView/scale,entry=(point.x-left)/ppm;
   if(Math.abs(point.y-bottom)<12/Math.max(matrix.a,.001)&&entry>=Number(template.entry_clear_width_m)/2&&entry<=Number(c.width_m)-Number(template.entry_clear_width_m)/2){$("entry").value=String(Math.round(entry*10)/10);$("entry").dispatchEvent(new Event("input",{bubbles:true}));updateGenerate();return;}}
 }
 const item=event.target.closest("[data-line-index]");
 if(!item)return;
 inputView.querySelector(".selected")?.classList.remove("selected");
 item.classList.add("selected");
 $("candidate-preview").textContent="خط انتخاب‌شده · لایه "+(item.dataset.layer||"نامشخص")+" · شماره "+(Number(item.dataset.lineIndex)+1);
});
const unitLabels={1:"اینچ",2:"فوت",4:"میلی‌متر",5:"سانتی‌متر",6:"متر"};
function formatSize(v){return Number(v).toLocaleString("en-US",{useGrouping:false,maximumFractionDigits:3});}
function dimensions(c){return "\u2066"+formatSize(c.width_m)+" × "+formatSize(c.length_m)+"\u2069";}
function renderUnitOptions(report){
 const e=report.evidence,options=e?.site_unit_options||[],node=$("site-unit");
 const active=options.find(o=>o.unit===e.measured_unit);
 const calibrated=Boolean(report.site_candidate?.site_ref);
 $("unit-calibration").hidden=!options.length;
 $("unit-calibration").open=!!options.length&&!calibrated;
 node.replaceChildren();
 const declared=unitLabels[e?.drawing_units?.insunits_code]||"نامشخص";
 $("unit-summary").textContent=calibrated?
   `واحد نقشه · ${unitLabels[active?.unit]||declared} (تغییر)`:"واحد واقعی نقشه را انتخاب کنید";
 $("unit-note").textContent=active&&!calibrated?
  `با واحد ${unitLabels[active.unit]} فقط پیش‌نمایش ممکن است. ابعاد زمین برای این مسیر باید بین ۴ و ۲۰۰ متر باشد.`:
  `واحد ثبت‌شده در فایل ${declared} است. ابعاد زیر بر حسب مترند.`;
 for(const item of options){
  const button=text("button",unitLabels[item.unit]);
  button.type="button";button.dataset.unit=String(item.unit);
  button.setAttribute("aria-pressed",String(item.unit===active?.unit));
  const size=text("span",dimensions(item));button.append(size);
  if(!item.eligible)button.append(text("small","فقط نمایش"));
  else if(item.interior&&!item.parcel)button.append(text("small","محدوده داخلی"));
  else if(!item.interior&&(Number(item.width_m)>20||Number(item.length_m)>20))button.append(text("small","مطالعه ظرفیت"));
  node.append(button);
 }
}
$("space-inputs").addEventListener("input",()=>{
 customBrief=true;
 $("site-default-note").hidden=true;
});
function renderInputChecks(report){
 $("input-checks").replaceChildren();
 const rows=[];
 const pending=["ADAPTER_REQUIRED","UNSUPPORTED"].includes(report.status);
 const units=report.evidence?.drawing_units;
 rows.push(["دریافت فایل","انجام شد"],["خواندن محتوا",pending?"انجام نشده":report.dxf_outputs?"هندسه محدود":"استخراج محدود"]);
 if(report.dxf_outputs)rows.push(["واحد و مقیاس",units?.status==="DECLARED"?"واحد اعلام‌شده: "+(unitLabels[units.insunits_code]||"نامشخص"):"نامشخص؛ نیازمند تأیید"],["مرز زمین",report.site_candidate?"پیشنهاد آماده تأیید":report.evidence?.site_unit_options?.length?"مرز خوانده شد؛ واحد/ابعاد نیازمند بررسی":"مرز قابل انتقال پیدا نشد"],["دیوارها، ستون‌ها و فضاها","فهم معنایی هنوز انجام نشده"]);
 rows.push(["ورود به طراحی",report.brief||report.site_candidate?"نیازمند تأیید شما":"قابل انتقال خودکار نیست"],["کنترل مقررات","انجام نشده"]);
 for(const [label,value] of rows)$("input-checks").append(text("dt",label),text("dd",value));
 $("input-next").textContent=pending?(report.source.extension===".dwg"?"خواننده محلی DWG را یک‌بار نصب و Studio را مجدداً باز کنید.":"خواننده این فرمت فعال نیست."):report.brief||report.site_candidate?"اطلاعات پیشنهادی را مرور و در صورت صحت منتقل کنید.":report.dxf_outputs?(report.evidence?.site_unit_options?.length?"مرز خوانده شد؛ واحد واقعی و محدوده طراحی را تأیید کنید.":"محدوده معتبر داخل مرز پیدا نشد؛ طراحی روی این فایل غیرفعال است. طراحی مستقل از مرز این فایل استفاده نمی‌کند."):"محتوا قابل مرور است؛ تبدیل معنایی به قیود طراحی هنوز انجام نمی‌شود.";
}
function renderDocument(report){
 const e=report.evidence||{}, content=$("document-content");
 content.replaceChildren();$("document-view").hidden=true;
 if(report.dxf_outputs)return;
 if(typeof e.text_preview==="string"){
  $("document-title").textContent="متن استخراج‌شده";
  $("document-note").textContent="پیش‌نمایش محدود متن، نه صفحه‌آرایی اصلی سند.";
  const body=text("div",e.text_preview);body.className="document-text";content.append(body);
 }else if(Array.isArray(e.rows_preview)){
  $("document-title").textContent="جدول استخراج‌شده";
  $("document-note").textContent="حداکثر ۲۰ سطر و ۲۰ ستون از فایل.";
  const table=document.createElement("table");
  for(const row of e.rows_preview){const tr=document.createElement("tr");for(const cell of row)tr.append(text("td",cell));table.append(tr);}content.append(table);
 }else if(report.brief){
  $("document-title").textContent="مشخصات طراحی واردشده";
  $("document-note").textContent="قیود معتبر ساختاری؛ قبل از طراحی تأیید کنید.";
  const list=document.createElement("dl");list.append(text("dt","زمین"),text("dd",report.brief.project.site.width_m+" × "+report.brief.project.site.length_m+" متر"));
  for(const rule of report.brief.spaces)list.append(text("dt",labels[rule.role]||rule.label),text("dd",rule.target_area_m2+" متر مربع (هدف)"));content.append(list);
 }else return;
 $("document-view").hidden=false;
}
renderView();

function familyLabel(family){return familyNames[family]|| (family.startsWith("graph_h__")?family.slice(9).split("__").map(x=>x==="band"?"│":labels[x]||x).join(" / "):family);}
const familyNames={horizontal_services_north:"راهروی افقی · خدمات شمال",vertical_spine:"راهروی عمودی",horizontal_kitchen_north:"راهروی افقی · آشپزخانه شمال",horizontal_split_bedrooms:"راهروی افقی · سرویس بین خواب‌ها"};
const decisionLabels={
 VERIFY_EDIT_SEQUENCE:"کنترل زنجیره تغییرات هندسی",VERIFY_ROOM_SWAP:"جابه‌جایی موقعیت دو فضا با حفظ قیود",VERIFY_DIVIDER_EDIT:"ویرایش دیوار با حفظ مسئله اصلی",VERIFY_EXPORT:"بررسی نهایی و خروجی",REPAIR_R1_APERTURE:"اصلاح هدفمند بازشو",
 BLOCKED_EVIDENCE:"توقف این گزینه؛ شواهد ناکافی",REJECT_UNSUPPORTED_DEFECT:"رد گزینه؛ عملگر اصلاح مناسب موجود نیست",
 NEXT_SCOPED_HYPOTHESIS:"بررسی فرضیه بعدی در دامنه مجاز",NEXT_BOUNDED_HYPOTHESIS:"ادامه محدود جست‌وجو",NO_CANDIDATE:"بدون نامزد قابل بررسی"
};
const verdictLabels={PASS:"کنترل‌های این محدوده موفق",FAIL:"نقص اثبات‌شده در محدوده کنترل",BLOCKED:"شواهد ناکافی؛ نتیجه نامعلوم"};
function decisionText(attempt){return decisionLabels[attempt.decision?.action]||"دلیل تصمیم در این گزارش ثبت نشده";}
function verdictText(attempt){return verdictLabels[attempt.verdict_bundle?.status]||"رأی مستقل ثبت نشده";}
function noPlanMessage(result){
 if((result?.evidence_blocked_count||0)>0)return "پلان پذیرفته‌شده‌ای تولید نشد؛ شواهد بعضی گزینه‌ها ناکافی است. ناممکن بودن مسئله اثبات نشده است.";
 if(result?.status==="INFEASIBLE")return "با این ابعاد و قیود، چیدمانی پیدا نشد. جای در، حداقل عرض اتاق‌ها و سقف مساحت‌ها را بررسی کنید.";
 if(result?.status==="UNKNOWN")return "نتیجه قطعی به دست نیامد؛ ناممکن بودن اثبات نشده است.";
 return "پلان پذیرفته‌شده‌ای تولید نشد. علت هر گزینه را در گزارش تصمیم و کنترل بررسی کنید.";
}
function renderDecisionOverview(result){
 const attempts=Array.isArray(result.options)?result.options:[];
 const root=$("decision-overview"),counts=$("decision-counts");
 counts.replaceChildren();root.hidden=attempts.length===0;
 if(root.hidden)return;
 const count=fn=>attempts.filter(fn).length;
 for(const [label,value] of [
  ["گزینه منتخب",count(a=>a.accepted===true)],
  ["نقص اثبات‌شده",count(a=>a.verdict_bundle?.status==="FAIL")],
  ["شواهد ناکافی",count(a=>a.verdict_bundle?.status==="BLOCKED")],
  ["بدون رأی مستقل",count(a=>!verdictLabels[a.verdict_bundle?.status])]
 ]){
  const cell=document.createElement("div");cell.append(text("dt",label),text("dd",String(value)));counts.append(cell);
 }
 const repaired=count(a=>a.repair?.status==="SCOPED_REPAIR_PASS"&&a.verdict_bundle?.status==="PASS");
 $("decision-message").textContent=repaired>0?`اصلاح محدود بازشو و کنترل مجدد موفق: ${repaired} گزینه. پذیرش حرفه‌ای معماری هنوز انجام نشده است.`:
 "فقط گزینه‌های عبورکرده از کنترل هندسه و بازخوانی DXF می‌توانند برای تحویل انتخاب شوند؛ این کنترل‌ها تأیید کیفیت حرفه‌ای نیستند.";
}
function renderStrategy(job){
 const r=job.result||{}, strategy=r.strategy;
 if(!strategy)return;
 $("strategy-evidence").hidden=false;
 $("strategy-attempts").replaceChildren();$("diversity-pairs").replaceChildren();renderDecisionOverview(r);
 $("strategy-note").textContent=strategy.policy==="EDIT_SEQUENCE"?"زنجیره مرتب تغییرات روی مدل موقت کنترل شد؛ فقط نتیجه نهایی منتشر شد.":strategy.policy==="ROOM_SWAP"?"جابه‌جایی دو موقعیت فضایی در هندسه موجود؛ دیوارهای ثابت و قیود حفظ شده‌اند.":strategy.policy==="DIVIDER_EDIT"?"ویرایش موضعی هندسه بر اساس نسخه والد؛ حل مجدد یا تغییر قیود انجام نشده است.":strategy.policy==="GRAPH_SEARCH"?`${strategy.generated_candidate_count} ترکیب رتبه‌بندی شد؛ ${strategy.selected_graphs.length} گراف و یک مرجع عمودی برای حل؛ حداکثر سه گزینه معتبر و متمایز نمایش داده می‌شوند.`:strategy.policy==="SPLIT_BEDROOMS"?"راهبرد جایگزین: الگوی سرویس میان دو خواب به جای گزینه سوم جست‌وجو شد.":"راهبرد پایه: سه خانواده محدود چیدمان بررسی شد.";
 for(const attempt of r.options||[]){
  const status=attempt.accepted?"گزینه منتخب و معتبر":attempt.selection_status==="VALID_NOT_SELECTED"?"معتبر، خارج از مجموعه گزینه‌های منتخب":attempt.selection_status==="VALID_REPEAT"?"معتبر، تکرار طرح قبلی":"پذیرفته نشد";
  const repair=attempt.repair?.status==="SCOPED_REPAIR_PASS"?" · اصلاح محدود هندسی":attempt.decision?.action==="REPAIR_R1_APERTURE"?" · اصلاح به پذیرش هندسی نرسید":"";
  const item=text("li",familyLabel(attempt.family)+" · "+status+" · "+verdictText(attempt)+" · "+decisionText(attempt)+repair+(attempt.pool_nondominated?" · غیرمغلوب در معیارهای سنجیده‌شده":""));
  item.dataset.verdict=attempt.verdict_bundle?.status||"NOT_RUN";item.dataset.action=attempt.decision?.action||"UNREPORTED";
  $("strategy-attempts").append(item);
 }
 renderDiagnostics(r.options||[]);
 const table=document.createElement("table"),head=document.createElement("tr");
 for(const h of ["مقایسه","تغییر روابط فضایی","اختلاف سطح m²","تمایز"])head.append(text("th",h));
 table.append(head);
 for(const p of r.diversity_pairs||[]){
  const row=document.createElement("tr");
  for(const cell of [familyLabel(p.first)+" / "+familyLabel(p.second),String(p.changed_spatial_relations),Number(p.sum_space_symmetric_difference_m2).toFixed(2),p.distinct?"متمایز":"زیر آستانه"])row.append(text("td",cell));
  table.append(row);
 }
 $("diversity-pairs").append(table);
}
const issueLabels={"SPACE_RECTANGLE_REQUIRED":"مستطیل معتبر برای سنجش دقیق موجود نیست","CORRIDOR_WIDTH_MISMATCH":"عرض راهرو با خواسته اصلی متفاوت است","WALL_THICKNESS_MISMATCH":"ضخامت دیوار با خواسته اصلی متفاوت است","ACCESS_OVERLAP":"هم‌پوشانی بازشوها","ACCESS_HOST_FACE_INVALID":"بازشو روی دو وجه روبه‌روی دیوار نیست","BRIEF_HASH_MISMATCH":"پلان متعلق به قیود فعلی نیست","FLOOR_ELEVATION_MISMATCH":"تراز طبقه نادرست","SITE_BOUNDARY_MISMATCH":"مرز زمین یا طبقه متفاوت","PROJECT_MISMATCH":"شناسه پروژه متفاوت","PROGRAM_MISMATCH":"برنامه فضایی ناقص","UNEXPECTED_SPACE_ROLE":"فضای خارج از برنامه","SPACE_GEOMETRY_INVALID":"هندسه فضا نامعتبر یا خارج از مرز","SPACE_DEGENERATE":"عرض صفر","SPACE_NONRECTANGULAR":"هندسه خارج از دامنه مستطیلی","SPACE_AREA_INVALID":"مساحت خارج از قیود","SPACE_DIMENSIONS_INVALID":"ابعاد یا تناسب خارج از قیود","SPACE_AREA_CHECK_MISMATCH":"اختلاف کنترل مستقل مساحت","SPACES_OVERLAP":"هم‌پوشانی فضاها","SPACE_WALL_OVERLAP":"تداخل فضا و دیوار","WALL_OUTSIDE_FLOOR":"دیوار خارج از طبقه","FLOOR_COVERAGE_INVALID":"پوشش سطح طبقه ناقص","ACCESS_OUTSIDE_WALL":"بازشو خارج از دیوار","ACCESS_NONRECTANGULAR":"شکل بازشو نامعتبر","ACCESS_CLEAR_WIDTH_INVALID":"عرض بازشو نامعتبر","ACCESS_BLOCKED":"بازشو مسدود","ENTRY_POSITION_MISMATCH":"محل ورودی نادرست","ACCESS_CONTACT_INVALID":"اتصال بازشو به فضا کافی نیست","ENTRY_COUNT_INVALID":"تعداد ورودی نامعتبر","REQUIRED_SPACE_UNREACHABLE":"فضای لازم بدون دسترسی","PASSAGE_CLEARANCE_INVALID":"مسیر عبور پیوسته ناکافی","ADJACENCY_OUTSIDE_WALL":"مرز مجاورت خارج از دیوار","ADJACENCY_CONTACT_INVALID":"تماس مجاورت ناکافی"};
function renderDiagnostics(attempts){
 const panel=$("diagnostic-content");panel.replaceChildren();
 $("diagnostics").hidden=attempts.length===0;
 for(const a of attempts){
  const section=document.createElement("section");section.className="diagnostic-attempt";
  section.append(text("h4",familyLabel(a.family)));
  const v=a.verification;
  section.dataset.verdict=a.verdict_bundle?.status||"NOT_RUN";
  section.dataset.action=a.decision?.action||"UNREPORTED";
  const decision=text("p",decisionText(a));decision.className="decision-action";section.append(decision);
  section.append(text("p",verdictText(a)));
  if(a.decision?.action==="BLOCKED_EVIDENCE"||a.verdict_bundle?.status==="BLOCKED"){
   section.append(text("p","شواهد کافی برای نتیجه قطعی وجود ندارد؛ این وضعیت نقص اثبات‌شده یا ناممکن بودن طرح نیست."));
  }
  if(a.decision?.action==="REJECT_UNSUPPORTED_DEFECT"){
   section.append(text("p","نقص ثبت شده، اما عملگر اصلاح مجاز برای آن در موتور فعلی موجود نیست."));
  }
  if(!v||v.status==="NOT_RUN"){
   section.append(text("p",a.solver.status==="UNKNOWN"?"بودجه حل پایان یافت؛ ناممکن بودن اثبات نشده است.":a.solver.status==="INFEASIBLE"?"در محدوده همین توپولوژی و شبکه راه‌حل پیدا نمی‌شود.":"هندسه قابل کنترل تولید نشد."));
  }else{
   section.append(text("p",a.accepted?"کنترل هندسه و DXF موفق؛ کیفیت حرفه‌ای هنوز بررسی نشده.":a.selection_status==="VALID_NOT_SELECTED"?"هندسه و DXF معتبر؛ برای نمایش مجموعه محدود گزینه‌های متمایز انتخاب نشد.":a.selection_status==="VALID_REPEAT"?"هندسه معتبر اما امضای معنایی تکراری است.":"این گزینه برای خروجی پذیرفته نشده است."));
   const items=[...(a.repair?.status==="SCOPED_REPAIR_PASS"&&Array.isArray(a.repair.before?.issues)?a.repair.before.issues:[]),...(Array.isArray(v.issues)?v.issues:[])].filter(i=>i&&typeof i.code==="string");
   for(const issue of items){const subject=issue.role?(labels[issue.role]||issue.role):issue.roles?.map(r=>labels[r]||r).join(" / ")||"";section.append(text("p",(issueLabels[issue.code]||issue.code)+(subject?" · "+subject:"")));}
   if(a.repair?.status==="SCOPED_REPAIR_PASS"){
    section.append(text("p",a.verdict_bundle?.status==="PASS"?"خطای بازشو در نسخه فرزند رفع شد و کنترل هندسه و DXF موفق بود.":"اصلاح هندسی بازشو ثبت شد؛ پذیرش نهایی این گزینه تأیید نشده است."));
    const changed=a.repair.changed_openings;
    if(Array.isArray(changed))section.append(text("p","تعداد بازشوهای تغییرکرده: "+changed.length));
    section.append(text("p","نسخه والد و فرزند در شواهد Backend ثبت شده‌اند؛ مقایسه تصویری نسخه مردود هنوز در این رابط موجود نیست."));
   }
   for(const error of Array.isArray(v.dxf_errors)?v.dxf_errors:[])section.append(text("p","کنترل DXF: "+error));
  }
  panel.append(section);
 }
}
function renderQuality(card,job,option){
 const q=job.result?.quality_review?.metrics?.find(x=>x.version_id===option.version_id);
 if(!q)return;
 const panel=document.createElement("dl");panel.className="quality-metrics";
 for(const [label,value] of [
  ["راهبرد",familyLabel(option.family)],
  ["اختلاف مساحت هدف",Number(q.area_target_deviation_m2).toFixed(2)+" m²"],
  ["نسبت راهرو",(Number(q.circulation_ratio)*100).toFixed(1)+"٪"],
  ["بیشترین نسبت اضلاع",Number(q.worst_noncirculation_aspect).toFixed(2)],
  ["فضاهای اصلی بدون تماس نما",String(q.habitable_rooms_without_facade_contact)],
  ["تعداد گذر تا خواب‌ها",`${q.access_depth_by_role.bedroom_a??"نامشخص"} / ${q.access_depth_by_role.bedroom_b??"نامشخص"}`],
  ["مقایسه چندمعیاره",q.nondominated?"غیرمغلوب در شاخص‌های فعلی":"گزینه دیگری در شاخص‌های فعلی بهتر است"]
 ])panel.append(text("dt",label),text("dd",value));
 const note=text("p","تماس با نما به معنی وجود پنجره یا نورگیری تأییدشده نیست.");
 note.className="advanced-mode";
 card.append(panel,note);
}

$("manual-design").addEventListener("click",()=>{if(polling||resumePending||uploadBusy||siteMode!=="pending")return;siteRef=null;siteMode="manual";$("design-source").textContent="منبع طراحی: قیود دستی؛ نقشه فایل به طراحی متصل نیست.";$("manual-design").hidden=true;updateGenerate();});

function currentDraft(){
 const draft=structuredClone(template);delete draft.site_binding;
 if(siteRef)draft.site_ref=siteRef;
 draft.project.site.width_m=$("width").value;draft.project.site.length_m=$("length").value;
 draft.entry_center.x=$("entry").value;draft.solve_seconds_per_family=Number($("budget").value);
 draft.layout_strategy=$("layout-strategy").value;
 if(siteRef&&currentInput?.site_candidate?.site_ref===siteRef&&!customBrief){
  draft.project.name="Site concept · "+currentInput.source.filename.slice(0,60);
  draft.assumptions=["One-storey, six-room concept on the confirmed rectangle. No regulatory approval.",
   suggestedRules?"Editable area targets scaled to the confirmed envelope.":"Example area targets retained."];
 }
 for(const rule of draft.spaces)for(const field of fields)rule[field]=$(`${rule.role}-${field}`).value;
 return draft;
}
function activeModelAvailable(){return !programMode&&resultAvailable&&activeSelectedJob&&activeElementOption&&submittedDraft&&draftSignature()===submittedDraft;}
function assistantControls(){
 const modelAvailable=Boolean(activeModelAvailable());
 $("assistant-target-label").hidden=!modelAvailable;
 if(!modelAvailable)$("assistant-target").value="brief";
 const edit=modelAvailable&&$("assistant-target").value==="model";
 $("assistant-model-context").hidden=!edit;
 $("assistant-model-context").textContent=edit?(assistantReady?"مدل فعال · تغییر هندسه با کنترل مستقل؛ مقدار تغییر را دقیق بگویید.":"مدل محلی آماده نیست؛ دستورهای صریح «جای خواب A و خواب B را عوض کن» یا «مساحت خواب A را ۰.۵ مترمربع افزایش بده» و توالی با «؛ سپس» قابل استفاده‌اند."):"";
 $("assistant-send").disabled=(!assistantReady&&!edit)||assistantBusy||!template||polling||resumePending||programBusy||uploadBusy;
 $("assistant-message").disabled=false;$("assistant-scope").hidden=!programMode;
 $("assistant-recheck").disabled=assistantBusy;
 toolRecoveryControls();
 if(pendingToolApply)$("assistant-send").disabled=true;
}
async function checkAssistant(){
 try{
  const result=await api("/plan/assistant/status");
  assistantReady=result.status==="READY";
  if(assistantReady)$("assistant-panel").open=true;
  $("assistant-status").textContent=assistantReady?"دستیار آماده است":result.status==="MODEL_MISSING"?"مدل دستیار نصب نیست":"دستیار آفلاین است؛ بررسی اتصال";
 }catch(error){assistantReady=false;$("assistant-status").textContent="بررسی اتصال مدل ناموفق بود.";}
 assistantControls();
}
function chatLine(role,value){
 const el=text("p",value);el.className=role==="user"?"chat-user":"chat-assistant";$("assistant-history").append(el);
 $("assistant-history").scrollTop=$("assistant-history").scrollHeight;
 conversation.push(value.slice(0,2000));conversation=conversation.slice(-6);
}
function clearToolPreview(){
 $("tool-preview-overlay").replaceChildren();$("tool-preview-overlay").setAttribute("hidden","");$("tool-preview-note").hidden=true;
 $("assistant-ranking").hidden=true;$("assistant-ranking").textContent="";
}
function renderToolPreview(p,option){
 const before=option.spatial_snapshot,after=p.preview_snapshot;
 if(!after||after.source_digest!==p.preview_child_digest||before.source_digest!==p.parent_digest||after.problem_hash!==before.problem_hash)throw new Error("هویت پیش‌نمایش با مدل فعال تطابق ندارد.");
 const oldFrame=StudioSpatialView.frame(before,1),newFrame=StudioSpatialView.frame(after,1);
 const overlay=$("tool-preview-overlay");overlay.replaceChildren();
 overlay.setAttribute("viewBox",$("space-overlay").getAttribute("viewBox"));
 const oldNodes=[...oldFrame.spaces,...oldFrame.physicalElements],newNodes=[...newFrame.spaces,...newFrame.physicalElements];
 for(const next of newNodes){
  const old=oldNodes.find(node=>node.node_id===next.node_id);
  if(!old||JSON.stringify(old.polygon)===JSON.stringify(next.polygon))continue;
  for(const [node,kind] of [[old,"before"],[next,"after"]]){
   overlay.append(svgNode("polygon",{points:StudioSpatialView.points(node.polygon,oldFrame.boundary),class:"tool-preview-"+kind,"data-node-id":node.node_id}));
  }
 }
 overlay.removeAttribute("hidden");$("tool-preview-note").hidden=false;
 if(p.ranking){
  $("assistant-ranking").hidden=false;
  $("assistant-ranking").textContent="مقایسه محدود: "+p.ranking.verified+" نامزد معتبر از "+p.ranking.attempted+" بررسی؛ "+p.ranking.frontier_count+" نامزد غیرمغلوب. اولویت تحقق هدف و سپس معیارهای هندسی؛ نه کیفیت حرفه‌ای.";
 }
}
function clearProposal(){assistantProposal=null;$("assistant-proposal").hidden=true;$("assistant-changes").replaceChildren();clearToolPreview();}
function toolRecoveryControls(){
 $("assistant-recover").hidden=!pendingToolApply;
 $("assistant-recover").disabled=assistantBusy||programBusy||polling||resumePending||uploadBusy;
 $("assistant-recovery-status").hidden=!pendingToolApply;
 $("assistant-recovery-dismiss").hidden=!pendingToolApply;
 $("assistant-recovery-dismiss").disabled=programBusy||assistantBusy;
}
async function applyOrRecoverTool(){
 const pending=pendingToolApply;if(!pending||programBusy||polling||resumePending||uploadBusy)return;
 const {context,parent,option,signature,selected,result}=pending;
 if(!activeModelAvailable()||activeSelectedJob!==parent||activeElementOption!==option||submittedDraft!==signature||$("element-select").value!==selected){
  $("assistant-recovery-status").textContent="برای بازخوانی، ابتدا همان نسخه و فضای اصلی را انتخاب کنید.";return;
 }
 programBusy=true;updateGenerate();$("assistant-status").textContent="در حال اجرای ابزار یا بازخوانی نتیجه ثبت‌شده…";
 try{
  const applied=await api("/plan/assistant/tools/apply",{method:"POST",headers:{"Content-Type":"application/json","X-CSRF-Token":csrf},body:JSON.stringify({proposal_id:result.proposal.id,...context})});
  pendingToolApply=null;
  if(applied.status!=="EDIT_ACCEPTED"||applied.job.publication?.status!=="PASS"){chatLine("assistant","تغییر پذیرفته نشد؛ نسخه والد حفظ شد.");return;}
  if(activeSelectedJob!==parent||activeElementOption!==option||draftSignature()!==signature){chatLine("assistant","نسخه فرزند پذیرفته شد اما انتخاب تغییر کرده است؛ شناسه اجرا "+applied.job.id);return;}
  clearResults();submittedDraft=signature;show(applied.job);chatLine("assistant","ابزار اجرا شد؛ نسخه جدید پس از کنترل مستقل هندسه و DXF در محیط طراحی نمایش داده شد.");
  $("assistant-status").textContent="ابزار واقعی اجرا شد";
 }catch(error){
  chatLine("assistant",error.message);$("assistant-status").textContent="نتیجه عملیات دریافت نشد.";
  // Preserve the approved identifier for a transport failure or busy response.
  if(/^400:|^403:|^404:|^410:|^500:|^502:/.test(error.message))pendingToolApply=null;
  $("assistant-recovery-status").textContent="با بازخوانی همان شناسه، نتیجه موجود دریافت می‌شود؛ عملیات جدید ساخته نمی‌شود.";
 }finally{programBusy=false;updateGenerate();}
}
$("assistant-recover").addEventListener("click",applyOrRecoverTool);
$("assistant-recovery-dismiss").addEventListener("click",()=>{pendingToolApply=null;toolRecoveryControls();assistantControls();chatLine("assistant","پیگیری این درخواست در رابط پایان یافت؛ این کار عملیات سرور را لغو نمی‌کند.");});
$("assistant-target").addEventListener("change",()=>{clearProposal();assistantControls();});
$("assistant-recheck").addEventListener("click",checkAssistant);
$("assistant-dismiss").addEventListener("click",clearProposal);
$("assistant-form").addEventListener("submit",async event=>{
 event.preventDefault();if($("assistant-send").disabled||assistantBusy||!template)return;
 const message=$("assistant-message").value.trim();if(!message)return;
 clearProposal();const isProgram=programMode,isTool=Boolean(activeModelAvailable())&&$("assistant-target").value==="model",before=isProgram?readProgramDraft():currentDraft(),mode=siteMode,ref=siteRef,revision=inputRevision,programRev=programRevision,history=conversation.slice();
 const parent=isTool?activeSelectedJob:null,option=isTool?activeElementOption:null,selected=isTool?$("element-select").value:null,signature=submittedDraft;
 chatLine("user",message);$("assistant-message").value="";assistantBusy=true;if(isTool){programBusy=true;updateGenerate();}else assistantControls();
 $("assistant-status").textContent=isTool?"در حال تشخیص هدف و آزمایش ابزار طراحی…":"در حال فهم خواسته با Qwen محلی…";
 try{
  if(isTool){
   const context={job_id:parent.id,option:option.option,parent_digest:option.spatial_snapshot.source_digest};
   const result=await api("/plan/assistant/tools/propose",{method:"POST",headers:{"Content-Type":"application/json","X-CSRF-Token":csrf},body:JSON.stringify({message,history,...context,selected_space_id:selected||null}),signal:AbortSignal.timeout(100000)});
   if(activeSelectedJob!==parent||activeElementOption!==option||!activeModelAvailable()||submittedDraft!==signature||$("assistant-target").value!=="model"||$("element-select").value!==selected){
    chatLine("assistant","مدل یا انتخاب تغییر کرده است؛ پیشنهاد جدید بگیرید.");return;
   }
   for(const question of result.questions)chatLine("assistant",question);
   if(result.proposal){
    const p=result.proposal;
    assistantProposal={isTool:true,result,context,parent,option,signature,selected};
    const tool=p.tool==="EDIT_SEQUENCE"?"زنجیره "+p.command.steps.length+" عملیات":p.tool==="ROOM_SWAP"?"جابه‌جایی موقعیت دو فضا":"جابه‌جایی دیوار داخلی";
    chatLine("assistant",tool+" در پیش‌بررسی هندسی معتبر بود؛ هنوز تغییری منتشر نشده است.");
    $("assistant-changes").append(text("li",tool));
    if(p.tool==="EDIT_SEQUENCE"&&p.intent.kind==="sequence"){
     for(const [i,step] of p.intent.steps.entries()){
      const description=step.kind==="swap"?"جابه‌جایی "+(labels[step.first_role]||step.first_role)+" و "+(labels[step.second_role]||step.second_role):"تغییر مساحت "+(labels[step.role]||step.role)+" به میزان "+step.delta_area_m2+" m²";
      $("assistant-changes").append(text("li",(i+1)+" — "+description));
     }
     $("assistant-changes").append(text("li","مقادیر زیر تغییر نهایی نسبت به والد هستند؛ نتیجه میانی منتشر نمی‌شود."));
    }
    if(p.tool==="DIVIDER_MOVE"&&p.intent.kind==="resize")$("assistant-changes").append(text("li","تغییر مساحت درخواستی: "+p.intent.delta_area_m2+" m²؛ حرکت دیوار: "+p.command.delta_m+" m"));
    if(p.search){
     $("assistant-changes").append(text("li",p.experience==="EXACT_CASE_REVALIDATED"?"تجربه دقیق قبلی بازخوانی و دوباره کنترل شد.":"جست‌وجوی محدود: "+p.search.attempted+" بررسی، "+p.search.alternatives_explored+" شاخه جایگزین، "+p.search.dead_ends+" بن‌بست."));
     if(p.intent.kind==="joint"){
      $("assistant-changes").append(text("li","اهداف هم‌زمان؛ خطای مجاز هر فضا: "+p.search.joint_tolerance_m2+" m²"));
      for(const goal of p.search.joint_goals)$("assistant-changes").append(text("li",(labels[goal.role]||goal.role)+" · هدف "+goal.requested_delta_m2+"، تحقق "+goal.actual_delta_m2+"، خطا "+goal.error_m2+" m²"));
     }
    }
    for(const c of p.changes)$("assistant-changes").append(text("li",(labels[c.role]||c.role)+" · "+c.before_area_m2+" → "+c.after_area_m2+" m²"));
    renderToolPreview(p,option);$("assistant-apply").textContent="تأیید و اجرای ابزار";$("assistant-proposal").hidden=false;
   }
   $("assistant-status").textContent=result.origin==="EXPLICIT_COMMAND"?"دستور صریح پردازش شد؛ بدون فراخوانی مدل":"Qwen محلی · هدف ساختاریافته بررسی شد";
   return;
  }
  const result=await api(isProgram?"/plan/program/assistant":"/plan/assistant",{method:"POST",headers:{"Content-Type":"application/json","X-CSRF-Token":csrf},body:JSON.stringify({message,draft:before,site_mode:mode,history}),signal:AbortSignal.timeout(100000)});
  chatLine("assistant",result.reply);
  for(const question of result.questions)chatLine("assistant",question);
  if(result.proposal&&isProgram&&programMode&&programRev===programRevision&&revision===inputRevision&&mode===siteMode&&ref===siteRef){
   assistantProposal={result,before:JSON.stringify(before),mode,ref,revision,programRev,isProgram:true};
   const p=result.proposal;$("assistant-changes").append(text("li","زمین "+p.site_area_m2+" m² · "+p.floors.length+" طبقه"));
   for(const f of p.floors)$("assistant-changes").append(text("li","طبقه "+f.level+" · سقف "+f.gross_limit_m2+" · رزرو "+f.reserved_m2+" m²"));
   for(const g of p.groups)$("assistant-changes").append(text("li",g.label+" × "+g.count+" · "+g.area_each_m2+" m²"+(g.allowed_levels.length?" · طبقات "+g.allowed_levels.join("، "):"")));
   for(const r of p.relations)$("assistant-changes").append(text("li",p.groups.find(g=>g.group_id===r.source).label+" → "+p.groups.find(g=>g.group_id===r.target).label+" · "+({REQUIRES_SAME_LEVEL:"همراه",SEPARATE_LEVELS:"جدا",REQUIRES_ADJACENCY:"مجاور"}[r.kind])));
   if(p.gross_total_limit_m2)$("assistant-changes").append(text("li","سقف کل "+p.gross_total_limit_m2+" m²"));
   $("assistant-apply").textContent="تأیید و انتقال برنامه";$("assistant-proposal").hidden=false;
  }else if(result.proposal&&!isProgram&&!programMode){
   assistantProposal={result,before:JSON.stringify(before),mode,ref,revision};
   const captions={width_m:"عرض زمین",length_m:"طول زمین",entry_x_m:"ورودی جنوب",layout_strategy:"راهبرد طراحی",min_area_m2:"حداقل مساحت",target_area_m2:"مساحت هدف",max_area_m2:"حداکثر مساحت",min_side_m:"حداقل ضلع",max_aspect:"حداکثر نسبت"};
   for(const [key,value] of Object.entries(result.updates)){
    if(key==="spaces"){for(const [role,changes] of Object.entries(value))for(const [field,n] of Object.entries(changes))$("assistant-changes").append(text("li",(labels[role]||role)+" · "+(captions[field]||field)+": "+n));}
    else $("assistant-changes").append(text("li",(captions[key]||key)+": "+value));
   }
   if(result.generate)$("assistant-changes").append(text("li","اجرای حل‌گر با قیود تأییدشده"));
   $("assistant-apply").textContent=result.generate?"تأیید و اجرای طراحی":"تأیید و اعمال";
   $("assistant-proposal").hidden=false;
  }
  $("assistant-status").textContent="Qwen3:8b · پاسخ واقعی دریافت شد";
 }catch(error){chatLine("assistant",error.message);$("assistant-status").textContent="پاسخ مدل دریافت نشد؛ تغییری اعمال نشد.";}
 finally{assistantBusy=false;if(isTool){programBusy=false;updateGenerate();}else assistantControls();}
});
$("assistant-apply").addEventListener("click",async()=>{
 if(!assistantProposal||polling||resumePending||programBusy||uploadBusy)return;
 const {result,before,mode,ref,revision,isProgram,programRev,isTool}=assistantProposal;
 if(isTool){
  const {context,parent,option,signature,selected}=assistantProposal;
  if(!activeModelAvailable()||activeSelectedJob!==parent||activeElementOption!==option||submittedDraft!==signature||$("element-select").value!==selected||$("assistant-target").value!=="model"){clearProposal();chatLine("assistant","مدل فعال تغییر کرده؛ پیشنهاد تازه بگیرید.");return;}
  pendingToolApply=assistantProposal;clearProposal();await applyOrRecoverTool();
  return;
 }
 if(isProgram){
  if(!programMode||mode!==siteMode||ref!==siteRef||revision!==inputRevision||programRev!==programRevision||before!==JSON.stringify(readProgramDraft())){clearProposal();chatLine("assistant","برنامه تغییر کرده؛ پیشنهاد تازه بگیرید.");return;}
  applyProgramDraft(result.proposal);clearProposal();chatLine("assistant","برنامه به فرم منتقل شد؛ قبل از اجرای تخصیص مرور کنید.");return;
 }
 if(programMode)return;
 if(mode!==siteMode||ref!==siteRef||revision!==inputRevision||before!==JSON.stringify(currentDraft())){
  clearProposal();chatLine("assistant","اطلاعات پروژه تغییر کرده است؛ پیشنهاد تازه بگیرید.");return;
 }
 const d=result.proposal;customBrief=true;$("site-default-note").hidden=true;
 if(siteMode!=="bound"){$("width").value=d.project.site.width_m;$("length").value=d.project.site.length_m;}
 $("entry").value=d.entry_center.x;$("layout-strategy").value=d.layout_strategy;
 for(const rule of d.spaces)for(const field of fields)$(`${rule.role}-${field}`).value=rule[field];
 clearProposal();updateGenerate();chatLine("assistant","قیود تأییدشده به فرم حل‌گر منتقل شدند.");
 if(result.generate)$("plan-form").requestSubmit();
});
checkAssistant();

function setProgramMode(on){
 if(programMode!==on)clearProposal();
 programMode=on;assistantControls();
 $("mode-program").setAttribute("aria-pressed",String(on));$("mode-detail").setAttribute("aria-pressed",String(!on));
 $("program-panel").hidden=!on;$("detail-workspace").hidden=on;$("generate").hidden=on;
 $("entry-control").hidden=on||siteMode==="pending";$("design-controls").hidden=on;$("nav-constraints").href=on?"#program-panel":"#design-controls";
 $("viewer-title").textContent=on?"مطالعه ظرفیت و برنامه فضایی":"پیش‌نمایش محلی";
 $("result-context").hidden=on||!resultAvailable;
 $("drawing-canvas").classList.toggle("program-active",on);
 document.body.classList.toggle("program-mode",on);$("program-inspector-note").hidden=!on;
 if(siteMode==="bound")$("input-confirmation").textContent=on?"مرز زمین تأیید شده است؛ محدوده جانمایی را در مرحله بعد مشخص کنید.":"زمین تأیید شد. محل ورودی را مشخص کنید.";
 syncProgramSite();
}
function markProgramStale(){programRevision++;programStudy=null;zoningResult=null;zoningStudyRef=null;zoningAlternatives=[];resetChildView();$("program-zoning").hidden=true;$("zoning-view").hidden=true;$("allocation-review").open=true;if($("program-results").childElementCount)$("program-status").textContent="ورودی تغییر کرده؛ نتایج قبلی هستند. دوباره بررسی کنید.";}
let programSourceKey="";
function syncProgramSite(){
 const key=JSON.stringify([siteMode,siteRef,inputRevision]);
 if(key!==programSourceKey){programSourceKey=key;markProgramStale();}
 const bound=siteMode==="bound";
 $("program-site").readOnly=bound;
 if(bound)$("program-site").value=String(Math.round(Number($("width").value)*Number($("length").value)*100)/100);
 $("program-source").textContent=bound?(currentInput?.evidence?.site_scale_witness?.scope==="INTERIOR_RECTANGLE_ONLY"?"محدوده داخلی فقط برای پلان یک‌طبقه است؛ مطالعه ظرفیت کل قطعه غیرفعال است.":"مساحت از مرز تأییدشده فایل گرفته شده و قفل است."):siteMode==="pending"?"ابتدا مرز فایل را تأیید کنید یا طراحی مستقل را صریحاً انتخاب کنید.":"مساحت زمین را دستی وارد کنید.";
 $("program-run").disabled=!csrf||polling||resumePending||programBusy||uploadBusy||siteMode==="pending"||currentInput?.evidence?.site_scale_witness?.scope==="INTERIOR_RECTANGLE_ONLY";
 $("zoning-run").disabled=$("program-run").disabled||!programStudy;
 $("child-run").disabled=$("program-run").disabled||!zoningStudyRef||!zoningResult||!$("child-parent").value;
}
let nextGroupId=0,nextRelationId=0;
function addProgramGroup(label="",count="",area="",levels=""){
 const root=document.createElement("div");root.className="program-group";root.dataset.groupId="group_"+nextGroupId++;
 for(const [key,title,value,type] of [["label","نام گروه",label,"text"],["count","تعداد",count,"number"],["area","مساحت هر مورد (m²)",area,"number"],["levels","طبقات مجاز (اختیاری، مثل 1,2)",levels,"text"]]){
  const wrap=text("label",title),input=document.createElement("input");input.dataset.field=key;input.type=type;input.value=value;input.required=key!=="levels";
  if(type==="number"){input.min=key==="count"?"1":"0.01";input.step=key==="count"?"1":"0.01";input.max=key==="count"?"500":"100000";}else input.maxLength=key==="label"?100:100;
  wrap.append(input);root.append(wrap);
 }
 const remove=text("button","حذف");remove.type="button";remove.addEventListener("click",()=>{if($("program-groups").children.length>1){if(Array.from($("program-relations").querySelectorAll("select[data-group]")).some(s=>s.value===root.dataset.groupId)){$("program-status").textContent="ابتدا رابطه وابسته به این گروه را حذف کنید.";return;}root.remove();refreshRelationGroups();markProgramStale();}});root.append(remove);$("program-groups").append(root);refreshRelationGroups();
}
$("mode-program").addEventListener("click",()=>setProgramMode(true));$("mode-detail").addEventListener("click",()=>setProgramMode(false));
$("program-add").addEventListener("click",()=>{if($("program-groups").children.length<40){addProgramGroup();markProgramStale();}});
$("program-form").addEventListener("input",event=>{if(event.target.dataset.field==="label")refreshRelationGroups();markProgramStale();});
$("program-levels").addEventListener("change",renderFloorOverrides);
$("program-example").addEventListener("click",()=>{
 if(siteMode!=="bound")$("program-site").value="3000";
 $("program-levels").value="5";$("program-cap").value="600";$("program-reserve").value="60";$("program-total").value="3000";
 $("program-floor-overrides").replaceChildren();renderFloorOverrides();$("program-relations").replaceChildren();$("program-groups").replaceChildren();addProgramGroup("واحد مسکونی","26","90");markProgramStale();
});
function refreshRelationGroups(){
 const groups=Array.from($("program-groups").children,(row,i)=>[row.dataset.groupId,row.querySelector('[data-field="label"]').value.trim()||"گروه "+(i+1)]);
 for(const select of $("program-relations").querySelectorAll("select[data-group]")){
  const old=select.value;
  select.replaceChildren(...groups.map(([id,name])=>{const opt=text("option",name);opt.value=id;return opt;}));
  if(groups.some(([id])=>id===old))select.value=old;
 }
 $("program-add-relation").disabled=groups.length<2||$("program-relations").children.length>=80;
}
$("program-add-relation").addEventListener("click",()=>{
 if($("program-groups").children.length<2||$("program-relations").children.length>=80)return;
 const row=document.createElement("div");row.className="program-relation";row.dataset.relationId="relation_"+nextRelationId++;
 for(const [field,title] of [["source","گروه اول"],["kind","نوع رابطه"],["target","گروه دوم"]]){
  const label=text("label",title),select=document.createElement("select");select.dataset.field=field;
  if(field==="kind"){for(const [id,name] of [["REQUIRES_SAME_LEVEL","همراه در هر طبقه"],["SEPARATE_LEVELS","طبقات جدا"],["REQUIRES_ADJACENCY","مجاورت با مرز مشترک"]]){const opt=text("option",name);opt.value=id;select.append(opt);}}
  else select.dataset.group=field;
  label.append(select);row.append(label);
 }
 const remove=text("button","حذف رابطه");remove.type="button";remove.addEventListener("click",()=>{row.remove();refreshRelationGroups();markProgramStale();});row.append(remove);$("program-relations").append(row);refreshRelationGroups();row.querySelector('[data-field="target"]').selectedIndex=1;markProgramStale();
});
function renderFloorOverrides(){
 const root=$("program-floor-overrides"),levels=Number($("program-levels").value);
 if(!Number.isInteger(levels)||levels<1||levels>30)return;
 const saved=new Map(Array.from(root.children,row=>[row.dataset.level,Array.from(row.querySelectorAll("input"),i=>i.value)]));
 root.replaceChildren();
 for(let i=1;i<=levels;i++){
  const row=document.createElement("div");row.className="program-floor-override";row.dataset.level=String(i);row.append(text("strong","طبقه "+i));
  const old=saved.get(String(i))||[];
  for(const [key,title,min,index] of [["cap","سقف زیربنا (m²)","0.01",0],["reserve","رزرو مشترک (m²)","0",1]]){
   const label=text("label",title),input=document.createElement("input");input.type="number";input.min=min;input.max="100000";input.step="0.01";input.dataset.override=key;input.value=old[index]||"";input.placeholder="مقدار عمومی";label.append(input);row.append(label);
  }
  root.append(row);
 }
}
renderFloorOverrides();
addProgramGroup();
function renderProgram(data){
 const root=$("program-results");root.replaceChildren();
 for(const result of data.results){
  const section=document.createElement("section");section.className="program-option";
  section.append(text("h3",result.strategy==="BALANCED"?"توزیع متعادل مساحت":"تمرکز گروه‌ها در طبقات"));
  if(result.status!=="ALLOCATION_PASS"){section.append(text("p",result.status==="INFEASIBLE_IN_SCOPE"?"تخصیص در ظرفیت‌ها و روابط تعریف‌شده ناممکن است.":"نتیجه معتبر در بودجه حل تولید نشد."));
   for(const issue of result.capacity_conflicts||[]){if(issue.code==="GROUP_CAPACITY_SHORTFALL"){const name=data.program.groups.find(g=>g.group_id===issue.group_id)?.label||issue.group_id;section.append(text("p",name+" · تعداد لازم "+issue.required_count+"، حداکثر ظرفیت حسابی "+issue.maximum_count));}else section.append(text("p",(issue.code==="NET_CAPACITY_SHORTFALL"?"کسری ظرفیت خالص":"کسری سقف زیربنای کل")+" · نیاز "+issue.required_m2+" / موجود "+issue.available_m2+" m²"));}
   if(result.status==="INFEASIBLE_IN_SCOPE"&&!result.capacity_conflicts?.length)section.append(text("p","علت دقیق تعارض ترکیبی هنوز تشخیص داده نشده است؛ روابط و محدودیت طبقات را بررسی کنید."));root.append(section);continue;}
  section.append(text("p","تعداد و بودجه مساحت مستقل کنترل شد؛ هندسه و ضوابط بررسی نشده‌اند."));
  for(const f of result.floors){
   const row=document.createElement("article");row.className="program-floor";
   const m=result.verification.floors.find(x=>x.level===f.level),cap=data.program.floors.find(x=>x.level===f.level);
   const heading=text("strong","طبقه "+f.level+" · "+m.gross_used_m2+" / "+cap.gross_limit_m2+" m²");
   const bar=document.createElement("progress");bar.max=Number(cap.gross_limit_m2);bar.value=Number(m.gross_used_m2);bar.setAttribute("aria-label","زیربنای تخصیص‌یافته طبقه "+f.level);
   const counts=data.program.groups.filter(g=>f.counts[g.group_id]).map(g=>g.label+" × "+f.counts[g.group_id]).join("، ");
   row.append(heading,bar,text("p",(counts||"بدون فضای برنامه")+" · رزرو "+m.reserved_m2+" m²"));section.append(row);
  }
  section.append(text("p","مجموع زیربنای بودجه‌بندی‌شده: "+result.verification.gross_used_m2+" m²"));root.append(section);
 }
}
function readProgramDraft(){
 const requestedLevels=Number($("program-levels").value),levels=Number.isInteger(requestedLevels)&&requestedLevels>=1&&requestedLevels<=30?requestedLevels:0,cap=$("program-cap").value,reserve=$("program-reserve").value;
 const groups=Array.from($("program-groups").children,row=>{
  const get=k=>row.querySelector('[data-field="'+k+'"]').value.trim();
  return {group_id:row.dataset.groupId,label:get("label"),count:Number(get("count")),area_each_m2:get("area"),allowed_levels:get("levels")?get("levels").split(/[,،]/).map(s=>Number(s.trim())):[]};
 });
 const relations=Array.from($("program-relations").children,row=>({relation_id:row.dataset.relationId,source:row.querySelector('[data-field="source"]').value,target:row.querySelector('[data-field="target"]').value,kind:row.querySelector('[data-field="kind"]').value}));
 const overrides=new Map(Array.from($("program-floor-overrides").children,row=>[Number(row.dataset.level),row]));
 const floors=Array.from({length:levels},(_,i)=>{const row=overrides.get(i+1);return {level:i+1,gross_limit_m2:row?.querySelector('[data-override="cap"]').value||cap,reserved_m2:row?.querySelector('[data-override="reserve"]').value||reserve};});
 return {relations,site_area_m2:$("program-site").value,floors,groups,gross_total_limit_m2:$("program-total").value||null};
}
function applyProgramDraft(p){
 if(siteMode!=="bound")$("program-site").value=p.site_area_m2;
 $("program-levels").value=p.floors.length;$("program-cap").value=p.floors[0].gross_limit_m2;$("program-reserve").value=p.floors[0].reserved_m2;$("program-total").value=p.gross_total_limit_m2||"";
 $("program-floor-overrides").replaceChildren();renderFloorOverrides();
 for(const f of p.floors){const row=$("program-floor-overrides").querySelector(`[data-level="${f.level}"]`);row.querySelector('[data-override="cap"]').value=f.gross_limit_m2;row.querySelector('[data-override="reserve"]').value=f.reserved_m2;}
 $("program-relations").replaceChildren();$("program-groups").replaceChildren();const ids=new Map();
 for(const g of p.groups){addProgramGroup(g.label,String(g.count),g.area_each_m2,g.allowed_levels.join(","));ids.set(g.group_id,$("program-groups").lastElementChild.dataset.groupId);}
 for(const r of p.relations){$("program-add-relation").click();const row=$("program-relations").lastElementChild;row.querySelector('[data-field="source"]').value=ids.get(r.source);row.querySelector('[data-field="target"]').value=ids.get(r.target);row.querySelector('[data-field="kind"]').value=r.kind;}
 $("program-edit").open=true;markProgramStale();$("program-panel").scrollIntoView({block:"start"});
}
$("program-form").addEventListener("submit",async event=>{
 event.preventDefault();if(programBusy||polling||resumePending||uploadBusy||siteMode==="pending"||!csrf)return;
 const draft=readProgramDraft();
 if(draft.relations.some(r=>r.source===r.target)){$("program-status").textContent="دو گروه متفاوت برای هر رابطه انتخاب کنید.";return;}
 if(draft.floors.some(f=>Number(f.reserved_m2)>=Number(f.gross_limit_m2)||Number(f.gross_limit_m2)>Number(draft.site_area_m2))){$("program-status").textContent="سقف هر طبقه باید از رزرو آن بیشتر و از مساحت زمین بیشتر نباشد.";return;}
 programStudy=null;zoningResult=null;$("program-zoning").hidden=true;$("zoning-view").hidden=true;
 programBusy=true;const revision=programRevision;updateGenerate();$("program-status").textContent="در حال حل و کنترل مستقل…";$("program-results").replaceChildren();
 try{
  const data=await api("/plan/program",{method:"POST",headers:{"Content-Type":"application/json","X-CSRF-Token":csrf},body:JSON.stringify({program:draft,site_ref:siteMode==="bound"?siteRef:null})});
  document.dispatchEvent(new Event("studio:study-completed"));renderProgram(data);if(revision===programRevision)enableZoning(data);$("program-status").textContent=revision===programRevision?"مطالعه ظرفیت پایان یافت؛ این خروجی پلان معماری نیست.":"ورودی تغییر کرده؛ نتایج قبلی هستند.";
 }catch(error){$("program-status").textContent=error.message;}
 finally{programBusy=false;updateGenerate();}
});

function enableZoning(data){
 const accepted=data.results.filter(r=>r.status==="ALLOCATION_PASS");
 if(!accepted.length)return;
 $("program-zoning").hidden=false;$("zoning-view").hidden=true;
 const supported=data.program.floors.length<=8&&data.program.groups.reduce((n,g)=>n+g.count,0)<=60;
 $("zoning-form").hidden=!supported;
 if(!supported){$("zoning-status").textContent="تخصیص معتبر است، اما جانمایی فعلی حداکثر ۸ طبقه و ۶۰ فضای برنامه را پشتیبانی می‌کند.";return;}
 programStudy=data;$("zoning-status").textContent="";
 $("zoning-strategy").replaceChildren(...accepted.map(r=>{const opt=text("option",r.strategy==="BALANCED"?"توزیع متعادل":"تمرکز گروه‌ها");opt.value=r.strategy;return opt;}));
}
function svgNode(name,attrs){const node=document.createElementNS("http://www.w3.org/2000/svg",name);for(const [k,v] of Object.entries(attrs))node.setAttribute(k,String(v));return node;}
const zoneColors=["#87c1d8","#b1c998","#d4ac84","#b3a1d4","#e0c77b","#8acac1"];
function renderZoningFloor(){
 if(!zoningResult||!programStudy)return;
 const row=zoningResult.floors.find(f=>f.level===Number($("zoning-floor").value));
 if(!row)return;
 const frame=StudioSpatialView.frame(zoningResult.spatial_snapshot,row.level);
 const svg=$("zoning-svg"),{w,h}=frame.boundary;
 svg.setAttribute("viewBox",[-.5,-.5,w+1,h+1].join(" "));svg.replaceChildren(svgNode("polygon",{points:StudioSpatialView.points(frame.boundary.polygon,frame.boundary),fill:"#fff",stroke:"#6b7280","stroke-width":".075",class:"level-boundary"}));
 const legend=$("zoning-legend");legend.replaceChildren();
 childRevision++;resetChildView();
 $("child-parent").replaceChildren(...row.zones.filter(z=>!z.group_id.startsWith("@")).map(z=>{const g=programStudy.program.groups.find(g=>g.group_id===z.group_id);const opt=text("option",(g?.label||z.group_id)+" · "+z.id+" · "+z.w*z.h/4+" m²");opt.value=z.id;return opt;}));
 for(const [i,box] of frame.spaces.entries()){
  const groupId=box.source_key.split(":")[0],index=programStudy.program.groups.findIndex(g=>g.group_id===groupId),label=box.kind==="core"?"هسته عمودی رزروشده":box.kind==="reserve"?"رزرو مشترک":box.label;
  const color=box.kind==="core"?"#e9ad55":index<0?"#d1d5db":zoneColors[index%zoneColors.length],y=frame.boundary.y+h-box.y-box.h;
  const r=svgNode("polygon",{points:StudioSpatialView.points(box.polygon,frame.boundary),fill:color,stroke:"#334155","stroke-width":".06",class:"zone-rect","data-node-id":box.node_id});
  const title=svgNode("title",{});title.textContent=label+" · "+box.area+" m²";r.append(title);svg.append(r);
  if(box.kind==="space"){r.classList.add("selectable-zone");r.addEventListener("click",()=>{$("child-parent").value=box.source_key;$("child-parent").dispatchEvent(new Event("change"));$("child-design").open=true;});}
  const number=svgNode("text",{x:box.x-frame.boundary.x+box.w/2,y:y+box.h/2,"text-anchor":"middle","dominant-baseline":"middle","font-size":Math.min(1,Math.min(box.w,box.h)*.55),fill:"#172334","pointer-events":"none"});number.textContent=String(i+1);svg.append(number);
  const entry=text("div",(i+1)+" · "+label+" · "+box.w+" × "+box.h+" m (محدوده) · "+box.area+" m²");entry.className="zoning-legend-item";legend.append(entry);
 }
}
$("zoning-floor").addEventListener("change",()=>{renderZoningFloor();syncProgramSite();});
$("zoning-alternative").addEventListener("change",()=>{zoningResult=zoningAlternatives[Number($("zoning-alternative").value)];renderZoningFloor();syncProgramSite();});
$("zoning-edit").addEventListener("click",()=>{$("program-edit").open=true;$("program-edit").scrollIntoView({block:"start"});$("program-edit").querySelector("summary").focus();});
$("zoning-form").addEventListener("input",()=>{zoningResult=null;zoningStudyRef=null;$("zoning-view").hidden=true;$("zoning-status").textContent="محدوده یا راهبرد تغییر کرده؛ دوباره جانمایی کنید.";});
$("zoning-form").addEventListener("submit",async event=>{
 event.preventDefault();if(!programStudy||programBusy||polling||resumePending||uploadBusy||siteMode==="pending")return;
 const study=programStudy,revision=programRevision;
 const cw=$("core-width").value,ch=$("core-length").value;
 if(Boolean(cw)!==Boolean(ch)){$("zoning-status").textContent="هر دو بعد هسته را مشخص کنید یا هر دو را خالی بگذارید.";return;}
 const payload={study_ref:study.study_ref,strategy:$("zoning-strategy").value,allow_reallocation:$("zoning-backtrack").checked,envelope:{width_m:$("zoning-width").value,length_m:$("zoning-length").value,...(cw?{core:{width_m:cw,length_m:ch}}:{})}};
 programBusy=true;updateGenerate();$("zoning-status").textContent="در حال تولید و کنترل هندسی…";$("zoning-view").hidden=true;
 try{
  const result=await api("/plan/program/zoning",{method:"POST",headers:{"Content-Type":"application/json","X-CSRF-Token":csrf},body:JSON.stringify(payload)});
  document.dispatchEvent(new Event("studio:study-completed"));
  if(revision!==programRevision||programStudy!==study)return;
  if(payload.strategy!==$("zoning-strategy").value||payload.envelope.width_m!==$("zoning-width").value||payload.envelope.length_m!==$("zoning-length").value||cw!==$("core-width").value||ch!==$("core-length").value||payload.allow_reallocation!==$("zoning-backtrack").checked){$("zoning-status").textContent="ورودی جانمایی تغییر کرده؛ دوباره اجرا کنید.";return;}
  const reasons={AREA_NOT_ON_GRID:"مساحت یکی از گروه‌ها بر شبکه ۰٫۵ متر قابل بیان نیست.",NO_RECTANGLE_IN_PROFILE:"مستطیل مناسب در دامنه فعلی پیدا نمی‌شود.",ENVELOPE_CAPACITY_EXCEEDED:"محدوده از ظرفیت یک طبقه یا مساحت زمین بزرگ‌تر است.",FLOOR_PACKING_NOT_ACCEPTED:"جانمایی این طبقه در دامنه و بودجه فعلی پذیرفته نشد.",PROFILE_LIMIT:"تعداد طبقات یا فضاها از محدوده این مسیر بیشتر است.",CORE_RESERVE_EXCEEDED:"مساحت هسته از رزرو یکی از طبقات بیشتر است.",SEARCH_BUDGET_EXHAUSTED:"بودجه جست‌وجو پایان یافته؛ ناممکن بودن اثبات نشده است."};
  if(result.status!=="ZONING_PASS"){$("zoning-status").textContent=result.status+" · "+(reasons[result.reason]||"کنترل جانمایی موفق نبود.")+(result.failed_level?" · طبقه "+result.failed_level:"");return;}
  zoningStudyRef=result.zoning_ref;zoningAlternatives=result.alternatives?.length?result.alternatives:[result];zoningResult=zoningAlternatives[0];
  const names={CENTER:"مرکزی",WEST:"غربی",NORTH:"شمالی"};
  $("zoning-alternative").replaceChildren(...zoningAlternatives.map((r,i)=>{const opt=text("option","گزینه "+(i+1)+" · "+(names[r.core_anchor]||"بدون هسته"));opt.value=i;return opt;}));$("zoning-alternative-label").hidden=zoningAlternatives.length<2;
  $("zoning-floor").replaceChildren(...result.floors.map(f=>{const opt=text("option","طبقه "+f.level);opt.value=f.level;return opt;}));$("zoning-view").hidden=false;
  $("zoning-status").textContent=(result.backtracking_status==="REALLOCATION_PASS"?"تخصیص اولیه به هندسه نرسید؛ تخصیص معتبر جایگزین با حفظ قیود پذیرفته شد. ":"")+zoningAlternatives.length+" گزینه معتبر در دامنه هندسی · "+(result.verification.vertical_alignment_checked?"هم‌راستایی رزرو هسته کنترل شد. ":"هسته عمودی تعریف نشده. ")+(result.site_scope==="LOCAL_RECTANGLE_SIZE_ONLY"?"این جانمایی فقط ابعاد مستطیلی زمین را در نظر می‌گیرد و در مختصات فایل ورودی نیست. ":"")+"هنوز پلان اجرایی یا تأیید معماری نیست.";renderZoningFloor();
  $("program-edit").open=false;$("allocation-review").open=false;$("program-zoning").scrollIntoView({block:"start"});$("zoning-floor").focus({preventScroll:true});
 }catch(error){if(revision===programRevision)$("zoning-status").textContent=error.message;}
 finally{programBusy=false;updateGenerate();}
});


function resetChildView(){
 $("zoning-svg").querySelectorAll(".child-placement-overlay").forEach(node=>node.remove());
 $("child-svg").setAttribute("hidden","");$("child-svg").replaceChildren();$("child-legend").replaceChildren();$("child-status").textContent="";
}
let childRevision=0;
function addChildGroup(){
 const root=$("child-groups");if(root.children.length>=20)return;
 const row=document.createElement("div");row.className="program-group";
 for(const [key,title,type] of [["label","نام فضای داخلی","text"],["count","تعداد","number"],["area","مساحت هر فضا (m²)","number"]]){
  const label=text("label",title),input=document.createElement("input");input.dataset.child=key;input.type=type;input.required=true;
  if(key==="label")input.maxLength=100;
  else {input.min=key==="count"?"1":"0.25";input.max=key==="count"?"60":"100000";input.step=key==="count"?"1":"0.25";if(key==="count")input.value="1";}
  label.append(input);row.append(label);
 }
 const remove=text("button","حذف");remove.type="button";remove.addEventListener("click",()=>{if(root.children.length>1){row.remove();childRevision++;resetChildView();}});row.append(remove);root.append(row);
}
addChildGroup();
$("child-add").addEventListener("click",()=>{addChildGroup();childRevision++;resetChildView();});
$("child-form").addEventListener("input",()=>{childRevision++;resetChildView();});
$("child-parent").addEventListener("change",()=>{childRevision++;resetChildView();syncProgramSite();});
$("child-form").addEventListener("submit",async event=>{
 event.preventDefault();if(!zoningStudyRef||!zoningResult||programBusy||polling||resumePending||uploadBusy||!$("child-parent").value)return;
 const parent=zoningResult,ref=zoningStudyRef,revision=childRevision,programRev=programRevision;
 const groups=Array.from($("child-groups").children,(row,i)=>{const get=k=>row.querySelector('[data-child="'+k+'"]').value.trim();return {group_id:"child_"+i,label:get("label"),count:Number(get("count")),area_each_m2:get("area")};});
 const payload={zoning_ref:ref,alternative:Number($("zoning-alternative").value||0),level:Number($("zoning-floor").value),zone_id:$("child-parent").value,groups,relations:[],reserved_m2:$("child-reserve").value};
 programBusy=true;updateGenerate();resetChildView();$("child-status").textContent="در حال حل تقسیم داخلی…";
 try{
  const result=await api("/plan/program/subdivide",{method:"POST",headers:{"Content-Type":"application/json","X-CSRF-Token":csrf},body:JSON.stringify(payload)});
  document.dispatchEvent(new Event("studio:study-completed"));
  if(!programMode||parent!==zoningResult||ref!==zoningStudyRef||revision!==childRevision||programRev!==programRevision||payload.alternative!==Number($("zoning-alternative").value||0)||payload.zone_id!==$("child-parent").value||payload.level!==Number($("zoning-floor").value))return;
  if(result.status!=="ZONING_PASS"){$("child-status").textContent="تقسیم داخلی پذیرفته نشد · "+(result.reason||result.status)+"؛ ظرفیت و ابعاد را بررسی کنید.";return;}
  const parentSnapshot=parent.spatial_snapshot,childSnapshot=result.spatial_snapshot;
  const placement=childSnapshot?.parent_placement;
  const parentLevel=parentSnapshot.levels.find(f=>f.level===payload.level);
  const parentNode=parentLevel?.spaces.find(n=>n.source_key===payload.zone_id);
  if(!placement||!parentNode||placement.parent_source_digest!==parentSnapshot.source_digest
     ||placement.parent_problem_hash!==parentSnapshot.problem_hash||placement.parent_root_id!==parentSnapshot.root_id
     ||placement.parent_level_id!==parentLevel.node_id||placement.parent_level!==payload.level
     ||placement.parent_zone_id!==parentNode.node_id||childSnapshot.parent_zone_id!==parentNode.node_id){
   throw new Error("پیوند تقسیم داخلی با نسخه و طبقه والد معتبر نیست.");
  }
  const frame=StudioSpatialView.frame(childSnapshot,1);
  const parentFrame=StudioSpatialView.frame(parentSnapshot,payload.level);
  const parentBox=parentFrame.spaces.find(n=>n.node_id===parentNode.node_id);
  const px=Number(placement.origin_x_m),py=Number(placement.origin_y_m);
  const svg=$("child-svg"),{w,h}=frame.boundary;
  if(!parentBox||px!==parentBox.x||py!==parentBox.y||w!==parentBox.w||h!==parentBox.h){
   throw new Error("ابعاد یا موقعیت تقسیم داخلی با فضای والد یکسان نیست.");
  }
  const overlay=svgNode("g",{class:"child-placement-overlay","pointer-events":"none","data-parent-node-id":parentNode.node_id,"aria-hidden":"true"});
  for(const [i,box] of frame.spaces.entries()){
   overlay.append(svgNode("polygon",{points:StudioSpatialView.points(box.polygon,parentFrame.boundary,px-frame.boundary.x,py-frame.boundary.y),fill:zoneColors[i%zoneColors.length],stroke:"#172334","stroke-width":".08","fill-opacity":".85","data-child-node-id":box.node_id}));
  }
  $("zoning-svg").append(overlay);
  svg.setAttribute("viewBox",[-.5,-.5,w+1,h+1].join(" "));svg.replaceChildren(svgNode("polygon",{points:StudioSpatialView.points(frame.boundary.polygon,frame.boundary),fill:"#fff",stroke:"#6b7280","stroke-width":".075",class:"level-boundary"}));
  for(const [i,box] of frame.spaces.entries()){
   const label=box.kind==="reserve"?"رزرو داخلی":box.label;
   const rect=svgNode("polygon",{points:StudioSpatialView.points(box.polygon,frame.boundary),fill:zoneColors[i%zoneColors.length],stroke:"#334155","stroke-width":".06",class:"child-zone","data-node-id":box.node_id});
   const title=svgNode("title",{});title.textContent=label;rect.append(title);svg.append(rect);
   $("child-legend").append(text("p",label+" · "+box.area+" m²"));
  }
  svg.hidden=false;svg.removeAttribute("hidden");$("child-status").textContent="تقسیم هندسی داخل فضای والد کنترل شد و روی طبقه "+placement.parent_level+" در موقعیت واقعی محلی نمایش داده شد؛ پلان معماری کامل نیست.";
 }catch(error){if(parent===zoningResult&&revision===childRevision)$("child-status").textContent=error.message;}
 finally{programBusy=false;updateGenerate();}
});

const simpleStates={QUEUED:"در صف طراحی",RUNNING:"در حال طراحی…",COMPLETED:"طرح آماده است؛ گزینه‌ها را بررسی کنید.",NO_SOLUTION:"طرح معتبر در محدوده فعلی پیدا نشد.",FAILED:"طراحی انجام نشد.",PUBLICATION_BLOCKED:"طرح هنوز قابل نمایش نیست.",REQUEST_ERROR:"درخواست طراحی انجام نشد."};
function refreshSimpleJob(){
 const raw=$("job-status").textContent;
 const state=raw.split(" · ")[0];
 $("simple-job-state").textContent=simpleStates[state]||((polling||resumePending)?"در حال بررسی…":"");
 $("simple-job-error").textContent=$("job-error").textContent;
 $("review-constraints").hidden=state!=="NO_SOLUTION";
}
const simpleJobObserver=new MutationObserver(refreshSimpleJob);
for(const id of ["job-status","job-error"])simpleJobObserver.observe($(id),{childList:true,subtree:true,characterData:true});

