"use strict";
(async()=>{
 const list=document.getElementById("engine-list"),out=document.getElementById("engine-exchange");
 async function refresh(){
  const data=await(await fetch("/plan/engines/status")).json();list.replaceChildren();
  if(data.disabled){list.textContent=data.disabled;return;}
  for(const e of data.engines){
   const row=document.createElement("p"),b=document.createElement("button");
   row.append(document.createTextNode(`${e.id} | ${e.tool_type} | اکنون: ${e.current_availability || e.proof_level} | سابقه: ${e.historical_proof_level || "—"} | ${e.observed_installation || e.state} `));
   b.textContent="آزمایش ارتباط و نمونه";b.disabled=!e.enabled;
   b.onclick=async()=>{
    for(const button of list.querySelectorAll("button"))button.disabled=true;
    out.textContent=e.id==="qwen_local"?"در حال اجرا؛ مهلت کارگر ۱۳۰ ثانیه…":"در حال اجرا؛ مهلت کارگر ۴۰ ثانیه…";
    try{const token=await(await fetch("/session")).json();const response=await fetch("/plan/engines/probe",{method:"POST",headers:{"Content-Type":"application/json","X-CSRF-Token":token.csrf},body:JSON.stringify({engine_id:e.id})});out.textContent=JSON.stringify(await response.json(),null,2);}
    catch(error){out.textContent=String(error);}finally{await refresh();}
   };row.append(b);
   if(e.last_execution){const v=document.createElement("button");v.textContent="آخرین درخواست و پاسخ";v.onclick=()=>{out.textContent=JSON.stringify(e.last_execution,null,2);};row.append(v);}
   if(e.reason)row.append(document.createTextNode(" — "+e.reason));list.append(row);
  }
 }
 try{await refresh();}catch(error){out.textContent=String(error);}
})();
