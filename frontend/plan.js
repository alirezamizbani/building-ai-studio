"use strict";
const $ = id => document.getElementById(id);
const labels = {living:"پذیرایی",bedroom_a:"خواب A",bedroom_b:"خواب B",kitchen:"آشپزخانه",bathroom:"سرویس",circulation:"گردش"};
const fields = ["min_area_m2","target_area_m2","max_area_m2","min_side_m","max_aspect"];
let template, csrf, polling = false, cadEnabled = false;
function text(tag, content) { const el=document.createElement(tag);el.textContent=content;return el; }
async function api(path, options={}) {const r=await fetch(path,{cache:"no-store",signal:AbortSignal.timeout(15000),...options});const data=await r.json();if(!r.ok)throw new Error(`${r.status}: ${data.error||"خطای درخواست"}`);return data;}
function fileURL(id,name){return `/plan/jobs/${id}/files/${name}`;}
function link(parent,id,name,label){const a=text("a",label);a.href=fileURL(id,name);a.download=name.replaceAll("/","-");parent.append(a);}
function clearResults(){ $("plan-results").hidden=true;$("plan-cards").replaceChildren();$("versions").hidden=true;$("version-image").removeAttribute("src");$("version-diff").textContent="";$("version-downloads").replaceChildren();$("job-downloads").replaceChildren();$("job-meta").textContent="";$("job-error").textContent=""; }
function show(job){
 if(job.state!=="COMPLETED")for(const button of document.querySelectorAll(".plan-card button"))button.disabled=true;
 $("job-status").textContent=`${job.state}${job.result?" · "+job.result.status:""}`;
 $("job-meta").textContent=`Job: ${job.id} · ${(job.transitions||[]).join(" → ")}${job.elapsed_seconds?" · "+job.elapsed_seconds.toFixed(2)+"s":""}`;
 if(job.error)$("job-error").textContent=job.error;
 if(!["COMPLETED","NO_SOLUTION"].includes(job.state))return;
 $("job-downloads").className="downloads";
 link($("job-downloads"),job.id,"run.json","گزارش واقعی Job");link($("job-downloads"),job.id,"brief.json","Brief اجراشده");
 if(!job.options.length){$("job-status").textContent=job.result.status==="UNKNOWN"?"نتیجه حل هنوز مشخص نیست":"با این قیود در سه خانواده فعلی پلانی پیدا نشد";$("job-error").textContent=(job.diagnosis?.reasons||["UNKNOWN اثبات ناممکن بودن نیست؛ INFEASIBLE محدود به خانواده‌های فعلی است."]).join("\n");$("job-meta").textContent+=" · "+(job.diagnosis?.families||[]).map(f=>`${f.family}: ${f.status}`).join(" · ");return;}
 $("plan-results").hidden=false;
 $("acceptance-note").textContent=`${job.options.length} گزینهٔ پذیرفته‌شدهٔ هندسی · سه گزینه: ${job.result.three_options_acceptance} · کیفیت معماری NEEDS_DESIGN_REVIEW؛ نورگیری و مبلمان UNVERIFIED`;
 for(const option of job.options){
  const card=document.createElement("article");card.className="plan-card";card.dataset.option=option.option;
  card.append(text("h3",`گزینه ${option.option}`));
  const q=job.result.quality_review?.metrics?.find(m=>m.version_id===option.version_id);
  const img=document.createElement("img");img.alt=`پلان واقعی گزینه ${option.option}`;img.src=fileURL(job.id,`option-${option.option}/plan.svg`);card.append(img);
  if(q){
   const note=text("p",q.nondominated?"گزینه غیرمغلوب در معیارهای محدود":"گزینه مغلوب در معیارهای محدود");note.className="quality-caption";card.append(note);
   const metrics=document.createElement("div");metrics.className="metric-grid";
   for(const [label,value] of [["اختلاف از مساحت هدف",`${Number(q.area_target_deviation_m2).toFixed(2)} m²`],["سهم گردش",`${(Number(q.circulation_ratio)*100).toFixed(1)}٪`],["نسبت بیشینه اضلاع",Number(q.worst_noncirculation_aspect).toFixed(2)],["فضاهای اصلی بدون تماس با نما",String(q.habitable_rooms_without_facade_contact)]]){
    const metric=document.createElement("div");metric.className="metric";metric.append(text("small",label),text("strong",value));metrics.append(metric);
   }
   card.append(metrics);const caveat=text("p","تماس با نما به معنی تأیید نورگیری نیست.");caveat.className="quality-caption";card.append(caveat);
  }
  const details=document.createElement("details");details.append(text("summary","ابعاد، مساحت و فایل‌های فنی"));
  const table=document.createElement("table");const head=document.createElement("tr");for(const h of ["فضا","ابعاد خالص m","مساحت m²"])head.append(text("th",h));table.append(head);
  for(const room of option.rooms){const row=document.createElement("tr");for(const value of [labels[room.role]||room.label,`${room.width_m} × ${room.length_m}`,room.area_m2])row.append(text("td",value));table.append(row);}details.append(table);
  const downloads=document.createElement("div");downloads.className="downloads";
  for(const [file,label] of [["model.json","JSON"],["plan.svg","SVG"],["plan.dxf","DXF"],["validation.json","کنترل هندسی"],["dxf-validation.json","بازخوانی DXF"],["areas-access.json","مساحت و دسترسی"]])link(downloads,job.id,`option-${option.option}/${file}`,label);
  details.append(downloads);card.append(details);
  const dxf=text("a","دانلود DXF");dxf.href=fileURL(job.id,`option-${option.option}/plan.dxf`);dxf.download=`option-${option.option}-plan.dxf`;dxf.className="primary-download";card.append(dxf);
  const build=text("button","ساخت در AutoCAD");build.type="button";build.disabled=!cadEnabled;
  build.addEventListener("click",async()=>{
   build.disabled=true;
   try{const cadJob=await api(`/plan/jobs/${job.id}/autocad`,{method:"POST",headers:{"Content-Type":"application/json","X-CSRF-Token":csrf},body:JSON.stringify({option:option.option})});await watchCAD(cadJob);}
   catch(error){$("cad-availability").textContent=error.message;}
   finally{build.disabled=!cadEnabled;}
  });
  card.append(build);$("plan-cards").append(card);
 }
 if(job.history.status==="AVAILABLE"){
  $("versions").hidden=false;$("version-note").textContent=job.history.note;
  $("version-ids").textContent=`والد: ${job.history.parent_version_id} · نسخه جدید: ${job.history.version_id}`;
  $("version-image").src=fileURL(job.id,"version-2/plan.svg");$("version-diff").textContent=JSON.stringify(job.history.diff,null,2);
  $("version-downloads").className="downloads";
  for(const [file,label] of [["version-2/model.json","مدل نسخهٔ تغییرکرده"],["version-2/plan.dxf","DXF نسخهٔ تغییرکرده"],["diff.json","Diff"],["changeset.json","ChangeSet"],["undo.json","گزارش Undo خودکار موتور"]])link($("version-downloads"),job.id,file,label);
 }
}
$("plan-form").addEventListener("submit",async event=>{
 event.preventDefault();if(polling)return;clearResults();polling=true;$("generate").disabled=true;$("job-status").textContent="ارسال Brief…";
 const brief=structuredClone(template);brief.project.site.width_m=$("width").value;brief.project.site.length_m=$("length").value;brief.entry_center.x=$("entry").value;brief.solve_seconds_per_family=Number($("budget").value);
 for(const rule of brief.spaces)for(const field of fields)rule[field]=$(`${rule.role}-${field}`).value;
 try{
  let job=await api("/plan/jobs",{method:"POST",headers:{"Content-Type":"application/json","X-CSRF-Token":csrf},body:JSON.stringify(brief)});show(job);
  while(["QUEUED","RUNNING"].includes(job.state)){await new Promise(r=>setTimeout(r,250));job=await api(`/plan/jobs/${job.id}`);if(["QUEUED","RUNNING"].includes(job.state))show(job);}
  show(job);
 }catch(error){$("job-status").textContent="REQUEST_ERROR";$("job-error").textContent=error.message;}
 finally{polling=false;$("generate").disabled=false;}
});
(async()=>{
 try{
  const [session,data,cad]=await Promise.all([api("/session"),api("/plan/brief"),api("/plan/cad/jobs")]);csrf=session.csrf;template=data.brief;cadEnabled=cad.enabled&&!cad.blocked;
  $("cad-availability").textContent=cad.enabled?`ساخت DWG جدید با انتخاب گزینه؛ خروجی پایدار: ${cad.output_root}${cad.blocked?" · عملیات قبلی نامشخص؛ اجرای جدید مسدود است.":""}`:"اتصال AutoCAD فعال نیست؛ برنامه را با --autocad در Windows اجرا کنید.";
  for(const job of cad.jobs){renderCAD(job);if(["QUEUED","RUNNING"].includes(job.state))watchCAD(job).catch(error=>{$("cad-availability").textContent=error.message;});}
  $("width").value=template.project.site.width_m;$("length").value=template.project.site.length_m;$("entry").value=template.entry_center.x;$("budget").value=template.solve_seconds_per_family;
  for(const rule of template.spaces){const row=document.createElement("tr");row.append(text("th",labels[rule.role]));for(const field of fields){const td=document.createElement("td"),input=document.createElement("input");input.id=`${rule.role}-${field}`;input.type="number";input.step="any";input.min="0.001";input.required=true;input.value=rule[field];input.setAttribute("aria-label",`${labels[rule.role]} ${field}`);td.append(input);row.append(td);}$("space-inputs").append(row);}
  for(const assumption of template.assumptions)$("assumptions").append(text("li",assumption));
  $("job-status").textContent="آماده؛ هیچ Job اجرا نشده است.";$("generate").disabled=false;
 }catch(error){$("job-status").textContent="UNAVAILABLE";$("job-error").textContent=error.message;}
})();

// The site workflow reuses canonical Backend views; no geometry is rebuilt here.
document.addEventListener("site-job", event => {
 const job=event.detail;
 if(job.state==="COMPLETED" && job.options.length){clearResults();show(job);} else if(["QUEUED","RUNNING"].includes(job.state)){show(job);} else {show(job);}
});
function renderCAD(job){
 let row=document.getElementById(`cad-${job.id}`);if(!row){row=document.createElement("article");row.id=`cad-${job.id}`;$("cad-jobs").prepend(row);}row.replaceChildren();
 row.append(text("h3",`AutoCAD · گزینه ${job.option} · ${job.state}`));
 row.append(text("p",job.error||`DWG: ${job.dwg}`));
 if(job.state==="UNKNOWN"){cadEnabled=false;for(const button of document.querySelectorAll(".plan-card button"))button.disabled=true;}
 const files=job.state==="PASS"?["plan.dwg","model.json","brief.json","verification.json","readback.json","readback.dxf"]:["job.json"];
 for(const name of files){const a=text("a",name);a.href=`/plan/cad/jobs/${job.id}/files/${name}`;a.download=name;row.append(a,document.createTextNode(" · "));}
 if(job.verification)row.append(text("p",`بازخوانی: ${job.verification.status} · خطای مختصات ${job.verification.max_coordinate_delta_m} m · شناسه‌ها ${job.verification.xdata_ids}`));
}
async function watchCAD(job){renderCAD(job);while(["QUEUED","RUNNING"].includes(job.state)){await new Promise(r=>setTimeout(r,500));job=await api(`/plan/cad/jobs/${job.id}`);renderCAD(job);}}

document.addEventListener("sample-reset",()=>{clearResults();$("job-status").textContent="نمونه آماده مرور است؛ قیود را تأیید و سپس پلان تولید کنید.";});
