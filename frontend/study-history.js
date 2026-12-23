"use strict";
(() => {
 const byId=id=>document.getElementById(id);
 const status=byId("study-history-status"),items=byId("study-history-items"),refresh=byId("study-history-refresh");
 const names={allocation:"تخصیص برنامه",zoning:"جانمایی طبقات",child:"تقسیم داخلی",plan_revision:"نسخه ذخیره‌شده پلان"};
 let busy=false,dirty=true;
 async function load(){
  if(busy)return;busy=true;refresh.disabled=true;
  try{
   const response=await fetch("/plan/studies",{cache:"no-store",signal:AbortSignal.timeout(10000)});
   if(!response.ok)throw new Error("خواندن تاریخچه ناموفق بود.");
   const result=await response.json();items.replaceChildren();
   document.dispatchEvent(new CustomEvent("studio:archive-status",{detail:result.status}));
   if(result.status==="DISABLED"){
    status.textContent="ذخیره دائمی فعال نیست. برای نگهداری تاریخچه، Studio را با گزینه --project-store اجرا کنید.";
    dirty=false;return;
   }
   if(result.status!=="READY"||!Array.isArray(result.studies))throw new Error("پاسخ تاریخچه معتبر نیست.");
   status.textContent=result.studies.length?"آخرین "+result.studies.length+" مطالعه ذخیره‌شده":"هنوز مطالعه‌ای ذخیره نشده است.";
   for(const study of result.studies){
    if(!/^[a-f0-9]{32}$/.test(study.id))continue;
    const row=document.createElement("p"),label=document.createElement("strong"),link=document.createElement("a");
    label.textContent=(names[study.kind]||"مطالعه")+" · "+new Date(study.created_at).toLocaleString("fa-IR");
    link.textContent="مشاهده شواهد JSON";link.href="/plan/studies/"+study.id;link.target="_blank";link.rel="noopener";
    row.append(label,document.createTextNode(" · "),link);
     if(study.kind==="plan_revision"){const open=document.createElement("button");open.type="button";open.textContent="بازکردن نسخه";open.addEventListener("click",()=>document.dispatchEvent(new CustomEvent("studio:restore-plan",{detail:{id:study.id}})));row.append(open);
      const release=document.createElement("button");release.type="button";release.dataset.releaseRevision=study.id;release.textContent="آزادسازی از نشست";
      release.title="فایل‌های نسخه ذخیره‌شده باقی می‌مانند؛ فقط اجرای غیرفعال از نشست آزاد می‌شود.";
      release.addEventListener("click",()=>document.dispatchEvent(new CustomEvent("studio:release-plan",{detail:{id:study.id}})));
      row.append(release);
     }
     items.append(row);
   }
   dirty=false;
  }catch(error){document.dispatchEvent(new CustomEvent("studio:archive-status",{detail:"UNKNOWN"}));status.textContent=error.message;dirty=true;}
  finally{busy=false;refresh.disabled=false;}
 }
 load();
 refresh.addEventListener("click",load);
 byId("study-history").addEventListener("toggle",()=>{if(byId("study-history").open&&dirty)load();});
 document.addEventListener("studio:study-completed",()=>{dirty=true;if(byId("study-history").open)load();});
})();

