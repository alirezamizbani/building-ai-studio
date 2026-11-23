/* Thin, staged UX. Backend owns geometry, Brief and all acceptance decisions. */
"use strict";
(()=>{
 const el=id=>document.getElementById(id), roles={living:"پذیرایی",bedroom_a:"خواب A",bedroom_b:"خواب B",kitchen:"آشپزخانه",bathroom:"سرویس",circulation:"گردش"};
 const fields=["min_area_m2","target_area_m2","max_area_m2","min_side_m","max_aspect"];
 const questions=[
  {key:"occupancy",label:"کاربری مورد نظر چیست؟",choices:[["residential","مسکونی"],["other","کاربری دیگر — پشتیبانی نمی‌شود"],["unknown","نمی‌دانم"]]},
  {key:"storeys",label:"چند طبقه؟ این نسخه فقط یک طبقه را طراحی می‌کند.",choices:[["1","یک طبقه"],["2","بیش از یک طبقه — پشتیبانی نمی‌شود"],["unknown","نمی‌دانم"]]},
  {key:"units",label:"چند واحد در این طبقه؟",choices:[["1","یک واحد"],["2","چند واحد — پشتیبانی نمی‌شود"],["unknown","نمی‌دانم"]]},
  {key:"bedrooms",label:"چند اتاق‌خواب؟ برنامه فعلی دقیقاً دو اتاق‌خواب دارد.",choices:[["2","دو اتاق‌خواب"],["1","تعداد دیگر — پشتیبانی نمی‌شود"],["unknown","نمی‌دانم"]]},
  {key:"entry_x",label:"ورودی روی لبهٔ پایین مدل، Y=0، چند متر از مبدأ فاصله دارد؟ جهت جغرافیایی تأیید نشده است."}
 ];
 let state=null, questionIndex=0, token=null, busy=false, dirty=false;
 const ready=fetch('/session').then(r=>r.json()).then(v=>token=v.csrf);
 function err(e){el('site-error').textContent=e.message||String(e);}
 function old(){if(!el('plan-results').hidden)el('previous-result').hidden=false;}
 async function request(path,body,headers){await ready;const r=await fetch(path,{method:'POST',headers:{'X-CSRF-Token':token,...(headers||{'Content-Type':'application/json'})},body:headers?body:JSON.stringify(body),signal:AbortSignal.timeout(15000)});const v=await r.json();if(!r.ok)throw Error(`درخواست پذیرفته نشد؛ ورودی را اصلاح کنید یا مسیر ابعاد را انتخاب کنید. (${r.status}) ${v.error||''}`);return v;}
 async function act(action,extra={}){if(action==='generate'&&dirty)throw Error('قیود تغییر کرده‌اند؛ دوباره تأیید کنید.');if(!state)throw Error('ابتدا زمین را معرفی کنید.');const v=await request('/plan/design',{session_id:state.id,revision:state.revision,action,...extra});if(['answer','review','unit','confirm_site'].includes(action))old();dirty=false;if(v.session){state=v.session;render();return v;}state=v;render();return v;}
 async function guarded(fn){if(busy)return;busy=true;el('site-error').textContent='';try{await fn();}catch(e){err(e);}finally{busy=false;}}
 function download(name,value){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:'application/json'}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);}
 function question(){const q=questions[questionIndex];el('question-label').textContent=q.label;const control=document.createElement(q.choices?'select':'input');control.id='question-value';control.setAttribute('aria-label',q.label);if(q.choices){const blank=document.createElement('option');blank.value='';blank.textContent='انتخاب کنید';control.append(blank);for(const [value,label]of q.choices){const o=document.createElement('option');o.value=value;o.textContent=label;control.append(o);}}else{control.type='number';control.min='0.1';control.max=state.source.width_m;control.step='0.1';}control.value=state.answers[q.key]??'';el('question-control').replaceChildren(control);el('answer-back').disabled=questionIndex===0;}
 function render(){
  if(!state)return;const source=state.source, raw=source.source||{};
  el('site-confirm').hidden=false;
  el('site-provenance').textContent=`منشأ: ${raw.filename||source.kind||'ابعاد اعلام‌شده'}\nواحد: ${source.unit||'نامعلوم'} · ابعاد متر: ${source.width_m||'?'} × ${source.length_m||'?'}\nSHA256: ${raw.sha256||source.sha256||'بدون فایل'}\nمبدأ خام: ${(source.origin_raw||['0','0']).join(', ')} · مقیاس متر: ${source.scale_to_m||'?'}\nوضعیت: ${state.status||''} · نسخه Brief: ${state.revision}`;
  el('unit-question').hidden=!!source.unit;el('confirm-site').disabled=!source.unit||state.site_confirmed;el('site-image').hidden=!source.unit;
  if(source.unit)el('site-image').src=`/plan/design/${state.id}/site.svg?revision=${state.revision}`;
  el('requirements').hidden=!state.site_confirmed;
  const complete=questions.every(q=>state.answers[q.key]!==undefined&&state.answers[q.key]!==null&&state.answers[q.key]!=='');
  el('brief-review').hidden=!state.site_confirmed||!complete;
  if(state.site_confirmed){el('site-progress').textContent=state.brief_confirmed?'۴. بررسی اولیه انجام شد؛ تولید پلان از همین Brief':'۳. ثبت نیازها؛ هنوز هیچ پلان جدیدی تولید نشده است.';question();}
  if(complete&&state.brief){el('answer-summary').textContent=`کاربری: ${state.answers.occupancy==='residential'?'مسکونی':'پشتیبانی‌نشده'} · طبقه: ${state.answers.storeys} · واحد: ${state.answers.units} · اتاق‌خواب: ${state.answers.bedrooms} · فاصله ورودی: ${state.answers.entry_x} متر`;const rows=[];for(const rule of state.brief.spaces){const row=document.createElement('tr'),th=document.createElement('th');th.textContent=roles[rule.role];row.append(th);for(const field of fields){const td=document.createElement('td'),input=document.createElement('input');input.type='number';input.step='any';input.min='0.001';input.value=rule[field];input.dataset.role=rule.role;input.dataset.field=field;input.setAttribute('aria-label',`${roles[rule.role]} ${field}`);td.append(input);row.append(td);}rows.push(row);}el('site-space-rules').replaceChildren(...rows);}
  el('site-feasibility').hidden=!state.brief_confirmed;
  el('feasibility-result').textContent=state.feasibility?.status==='UNKNOWN'?'UNKNOWN — بررسی لازمِ مساحت اولیه گذشت؛ امکان چیدمان هنوز باید با حل‌گر بررسی شود.':state.feasibility?.status==='INFEASIBLE_IN_TESTED_SCOPE'?'INFEASIBLE_IN_TESTED_SCOPE — مجموع حداقل مساحت‌ها از مساحت زمین بیشتر است.':'NEEDS_INPUT — اطلاعات ضروری را تکمیل کنید.';
  el('site-generate').disabled=!state.brief_confirmed||['NEEDS_INPUT','UNSUPPORTED','INFEASIBLE_IN_TESTED_SCOPE'].includes(state.feasibility?.status);
  const a=document.createElement('a');a.href=`/plan/design/${state.id}/download`;a.download='architectural-brief.json';a.textContent='دانلود Brief نسخه‌دار و منشأ زمین';el('site-downloads').replaceChildren(a);
  if(source.kind==='dxf'){const rawLink=document.createElement('a');rawLink.href=`/plan/design/${state.id}/source.dxf`;rawLink.download='source.dxf';rawLink.textContent='فایل اصلی زمین';el('site-downloads').append(rawLink);}
  el('brief-history').hidden=!(state.history||[]).length;el('brief-diff').textContent=JSON.stringify(state.history||[],null,2);
 }
 async function upload(file){old();if(!file) return;if(file.size>2000000)throw Error('حداکثر حجم فایل دو میلیون بایت است.');const filename=[...new TextEncoder().encode(file.name)].map(v=>v.toString(16).padStart(2,'0')).join('');state=await request('/plan/site',await file.arrayBuffer(),{'Content-Type':'application/octet-stream','X-DXF-Filename':filename});questionIndex=0;render();}
 el('reset-sample').addEventListener('click',()=>guarded(async()=>{
 if(!window.confirm('جلسه فعال با نمونه۱۰×۸ و خواب۱۴ جایگزین شود؟ فایل زمین قبلی مبنای نمونه نیست.'))return;
 old();document.dispatchEvent(new CustomEvent('sample-reset'));
 state=await request('/plan/design',{action:'dimensions',width_m:'10',length_m:'8',request_text:''});
 await act('confirm_site');
 for(const [key,value] of Object.entries({occupancy:'residential',storeys:1,units:1,bedrooms:2,entry_x:'5.5'}))await act('answer',{key,value});
 const spaces=structuredClone(state.brief.spaces);for(const rule of spaces)if(rule.role==='bedroom_a'){rule.min_area_m2='14';rule.target_area_m2='14';}
 await act('review',{spaces});questionIndex=4;render();
 el('site-width').value='10';el('site-length').value='8';el('width').value='10';el('length').value='8';el('entry').value='5.5';el('budget').value=state.brief.solve_seconds_per_family;for(const rule of state.brief.spaces)for(const field of fields){const input=document.getElementById(`${rule.role}-${field}`);if(input)input.value=rule[field];}
 el('sample-note').textContent='نمونه جایگزین شد؛ فایل زمین قبلی مبنای این نمونه نیست. قیود را مرور و تأیید کنید؛ هنوز پلان یا DWG تولید نشده است.';
 }));
 el('site-file').addEventListener('change',e=>guarded(()=>upload(e.target.files[0])));
 const drop=el('drop-site');drop.addEventListener('dragover',e=>{e.preventDefault();drop.classList.add('drag');});drop.addEventListener('dragleave',()=>drop.classList.remove('drag'));drop.addEventListener('drop',e=>{e.preventDefault();drop.classList.remove('drag');guarded(()=>upload(e.dataTransfer.files[0]));});
 el('site-dimensions').addEventListener('click',()=>guarded(async()=>{old();let width=el('site-width').value,length=el('site-length').value;const text=el('request-text').value.replace(/[۰-۹]/g,c=>'۰۱۲۳۴۵۶۷۸۹'.indexOf(c)).replace(/[٠-٩]/g,c=>'٠١٢٣٤٥٦٧٨٩'.indexOf(c));if(!width&&!length){const m=text.match(/(\d+(?:\.\d+)?)\s*(?:در|×|x)\s*(\d+(?:\.\d+)?)/i);if(!m)throw Error('ابعاد را وارد کنید؛ متن فقط الگوی روشن «۱۰ در ۸» را می‌شناسد.');[,width,length]=m;el('site-width').value=width;el('site-length').value=length;}state=await request('/plan/design',{action:'dimensions',width_m:width,length_m:length,request_text:el('request-text').value});questionIndex=0;render();}));
 el('confirm-unit').addEventListener('click',()=>guarded(async()=>{if(!el('site-unit').value)throw Error('واحد را انتخاب کنید.');await act('unit',{value:el('site-unit').value});}));
 el('confirm-site').addEventListener('click',()=>guarded(async()=>{await act('confirm_site');el('requirements').scrollIntoView({block:'center'});}));
 el('answer-next').addEventListener('click',()=>guarded(async()=>{const value=el('question-value').value;if(!value)throw Error('پاسخ ضروری هنوز ثبت نشده است.');await act('answer',{key:questions[questionIndex].key,value:['storeys','units','bedrooms'].includes(questions[questionIndex].key)&&/^\d+$/.test(value)?Number(value):value});if(state.status==='UNSUPPORTED'||value==='unknown')throw Error('نیاز هنوز نامشخص است یا در این نسخه پشتیبانی نمی‌شود؛ پاسخ را اصلاح کنید.');if(questionIndex<questions.length-1)questionIndex++;question();}));
 el('answer-back').addEventListener('click',()=>{questionIndex=Math.max(0,questionIndex-1);question();});el('edit-answers').addEventListener('click',()=>{questionIndex=0;question();el('requirements').scrollIntoView();});
 el('confirm-brief').addEventListener('click',()=>guarded(async()=>{const spaces=structuredClone(state.brief.spaces);for(const input of el('site-space-rules').querySelectorAll('input'))spaces.find(s=>s.role===input.dataset.role)[input.dataset.field]=input.value;await act('review',{spaces});await act('confirm_brief');}));
 el('site-generate').addEventListener('click',()=>guarded(async()=>{old();el('site-generate').disabled=true;const value=await act('generate');let job=value.job;document.dispatchEvent(new CustomEvent('site-job',{detail:job}));while(['QUEUED','RUNNING'].includes(job.state)){await new Promise(r=>setTimeout(r,300));const r=await fetch(`/plan/jobs/${job.id}`,{cache:'no-store'});if(!r.ok)throw Error('دریافت وضعیت Job ناموفق بود.');job=await r.json();document.dispatchEvent(new CustomEvent('site-job',{detail:job}));}if(job.state==='COMPLETED'&&job.options.length){el('previous-result').hidden=true;el('plan-results').scrollIntoView({block:'start'});el('feasibility-result').textContent='FEASIBLE_IN_TESTED_SCOPE — حداقل یک چیدمان هندسی در خانواده‌های محدود و Brief همین اجرا تأیید شد؛ تأیید حرفه‌ای نیست.';el('site-progress').textContent='۵. پلان هندسی از زمین تأییدشده تولید شد؛ کیفیت معماری NEEDS_DESIGN_REVIEW';for(const [file,label]of [['source.json','منشأ و تبدیل مختصات'],['site-validation.json','کنترل مستقل اتصال زمین']]){const a=document.createElement('a');a.href=`/plan/jobs/${job.id}/files/${file}`;a.download=file;a.textContent=label;el('site-downloads').append(a);}}else{el('site-error').textContent=job.error||job.diagnosis?.reasons?.join(' — ')||'پلان پذیرفته نشد؛ گزارش Job را بررسی کنید.';}}));
 el('site-space-rules').addEventListener('input',()=>{dirty=true;old();el('site-generate').disabled=true;el('feasibility-result').textContent='قیود تغییر کرده‌اند؛ دوباره تأیید کنید.';});
 el('brief-load').addEventListener('change',e=>guarded(async()=>{old();const f=e.target.files[0];if(!f||f.size>60000)throw Error('Brief حداکثر ۶۰۰۰۰ بایت.');const envelope=JSON.parse(await f.text());const v=await request('/plan/design',{action:'reload',envelope});state=v;questionIndex=0;render();}));
 el('feedback-save').addEventListener('click',()=>download('building-ai-feedback.json',{mission:'MASTER-ARCH-01',session_id:state?.id||null,revision:state?.revision||null,feedback:el('feedback-text').value,architecture_quality:'NEEDS_DESIGN_REVIEW'}));
})();
