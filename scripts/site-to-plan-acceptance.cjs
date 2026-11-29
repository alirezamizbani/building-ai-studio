const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const path=require('node:path');
const {chromium}=require(process.env.PLAYWRIGHT_PATH);
const base=process.env.PLAN_STUDIO_URL||'http://127.0.0.1:8766';
const out=process.env.SITE_EVIDENCE||'site-evidence';
(async()=>{
 await fs.mkdir(path.join(out,'downloads'),{recursive:true});
 const browser=await chromium.launch(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH,headless:true,args:['--disable-gpu','--no-sandbox']}:{channel:'chrome',headless:true,args:['--disable-gpu']});
 try{
  const page=await browser.newPage({viewport:{width:1440,height:1000},acceptDownloads:true});const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto(base+'/plan/');
  const uploaded=page.waitForResponse(r=>r.url()===base+'/plan/site'&&r.request().method()==='POST');
  await page.locator('#site-file').setInputFiles('fixtures/site_to_plan/translated-mm.dxf');
  const initial=await (await uploaded).json();assert.equal(Number(initial.source.width_m),10);assert.equal(Number(initial.source.length_m),8);assert.equal(initial.source.unit,'mm');assert.equal(initial.site_confirmed,false);
  await page.locator('#site-confirm').waitFor({state:'visible'});await page.screenshot({path:path.join(out,'01-confirm-site.png'),fullPage:true});
  await page.locator('#confirm-site').click();await page.locator('#requirements').waitFor({state:'visible'});
  for(const answer of ['residential','1','1','2']){await page.locator('#question-value').selectOption(answer);await page.locator('#answer-next').click();await page.waitForTimeout(120);}
  await page.locator('#question-value').fill('5.5');await page.locator('#answer-next').click();await page.locator('#brief-review').waitFor({state:'visible'});
  await page.screenshot({path:path.join(out,'02-confirm-brief.png'),fullPage:true});
  await page.locator('#confirm-brief').click();await page.locator('#site-feasibility').waitFor({state:'visible'});assert.match(await page.locator('#feasibility-result').textContent(),/UNKNOWN/);
  await page.locator('#technical-rules > summary').click();
  const firstRule=page.locator('#site-space-rules input').first();const originalRule=await firstRule.inputValue();await firstRule.fill('21');assert.ok(await page.locator('#site-generate').isDisabled());await firstRule.fill(originalRule);await page.locator('#confirm-brief').click();await page.locator('#site-generate:not([disabled])').waitFor();
  const generated=page.waitForResponse(r=>r.url()===base+'/plan/design'&&r.request().postDataJSON().action==='generate');
  await page.locator('#site-generate').click();const submitted=await(await generated).json();assert.ok(submitted.job.id);
  await page.locator('#job-status').filter({hasText:/^COMPLETED/}).waitFor({timeout:90000});assert.equal(await page.locator('.plan-card').count(),3);
  for(const img of await page.locator('.plan-card img').all())assert.ok(await img.evaluate(i=>i.complete&&i.naturalWidth>0));
  const job=await(await page.request.get(base+'/plan/jobs/'+submitted.job.id)).json();assert.equal(job.result.three_options_acceptance,'PASS');assert.equal(job.interactive_undo,'DEFERRED');assert.ok(await page.locator('#undo').isDisabled());
  await fs.writeFile(path.join(out,'job.json'),JSON.stringify(job,null,2));await fs.writeFile(path.join(out,'confirmed-session.json'),JSON.stringify(submitted.session,null,2));
  async function save(locator,name){const pending=page.waitForEvent('download');await locator.click();const file=await pending;assert.equal(await file.failure(),null);await file.saveAs(path.join(out,'downloads',name));await page.waitForTimeout(200);}
  for(const option of job.options)for(const file of option.files)await save(page.locator(`.plan-card[data-option="${option.option}"] a[href$="/${file}"]`),file.replaceAll('/','-'));
  for(const file of ['source.json','site-validation.json'])await save(page.locator(`#site-downloads a[href$="/${file}"]`),file);
  await save(page.locator('#site-downloads a[href$="/download"]'),'architectural-brief.json');
  await save(page.locator('#site-downloads a[href$="/source.dxf"]'),'source.dxf');
  await page.screenshot({path:path.join(out,'03-real-plans.png'),fullPage:true});
  assert.equal(job.history.status,'AVAILABLE');await save(page.locator('#version-downloads a[href$="/diff.json"]'),'diff.json');await save(page.locator('#version-downloads a[href$="/undo.json"]'),'undo.json');
  await page.locator('#site-studio details').last().locator('summary').click();await page.locator('#feedback-text').fill('تست واقعی: سه گزینه، ابعاد و DXF دریافت شد؛ کیفیت معماری نیازمند بازبینی است.');await save(page.locator('#feedback-save'),'feedback.json');
  // Revising an explicit answer invalidates confirmation and marks old views.
  await page.locator('#question-value').fill('5.6');await page.locator('#answer-next').click();
  await page.locator('#site-feasibility').waitFor({state:'hidden'});assert.ok(await page.locator('#previous-result').isVisible());assert.equal(await page.locator('.plan-card').count(),3);
  // Invalid replacement must preserve the last accepted output, clearly marked stale.
  const rejected=page.waitForResponse(r=>r.url()===base+'/plan/site');await page.locator('#site-file').setInputFiles({name:'invalid.dxf',mimeType:'application/octet-stream',buffer:Buffer.from('invalid')});assert.equal((await rejected).status(),400);await page.locator('#site-error').filter({hasText:/./}).waitFor();assert.equal(await page.locator('.plan-card').count(),3);assert.ok(await page.locator('#previous-result').isVisible());await page.screenshot({path:path.join(out,'04-rejected-preserves-result.png'),fullPage:true});
  // Portable Brief reload reparses embedded original bytes and requires reconfirmation.
  const reloaded=page.waitForResponse(r=>r.url()===base+'/plan/design'&&r.request().postDataJSON().action==='reload');await page.locator('#brief-load').setInputFiles(path.join(out,'downloads','architectural-brief.json'));assert.equal((await reloaded).status(),200);await page.locator('#confirm-site:not([disabled])').waitFor();assert.equal(await page.locator('#confirm-site').isDisabled(),false);assert.equal(await page.locator('#site-feasibility').isVisible(),false);
  const session=await(await page.request.get(base+'/session')).json();const headers={'Origin':base,'X-CSRF-Token':session.csrf,'Content-Type':'application/json'};
  const bad=await page.request.post(base+'/plan/design',{headers,data:{action:'dimensions',width_m:'abc',length_m:'8'}});assert.equal(bad.status(),400);
  // Unsupported programme never creates a Job; actual server decision, not UI-only.
  let state=await(await page.request.post(base+'/plan/design',{headers,data:{action:'dimensions',width_m:'10',length_m:'8'}})).json();
  state=await(await page.request.post(base+'/plan/design',{headers,data:{action:'answer',session_id:state.id,revision:state.revision,key:'storeys',value:2}})).json();assert.equal(state.status,'UNSUPPORTED');
  const block=await page.request.post(base+'/plan/design',{headers,data:{action:'generate',session_id:state.id,revision:state.revision}});assert.equal(block.status(),409);
  // The UI patch must retain evidence-based Persian failure and explicit sample reset.
  await page.locator('#legacy-mode > summary').click();
  await page.locator('#width').fill('12.3');await page.locator('#length').fill('5');await page.locator('#entry').fill('0.1');
  await page.locator('#generate').click();await page.locator('#job-status').filter({hasText:/با این قیود/}).waitFor({timeout:30000});
  assert.match(await page.locator('#job-error').textContent(),/60.*54.74/);assert.match(await page.locator('#job-meta').textContent(),/INFEASIBLE/);
  assert.equal(await page.locator('.plan-card button:not([disabled])').count(),0);
  page.once('dialog',dialog=>dialog.accept());await page.locator('#reset-sample').click();
  await page.locator('#sample-note').filter({hasText:/نمونه جایگزین شد/}).waitFor();
  assert.equal(await page.locator('#width').inputValue(),'10');assert.equal(await page.locator('#length').inputValue(),'8');
  await page.locator('#confirm-brief').click();await page.locator('#site-generate:not([disabled])').waitFor();await page.locator('#site-generate').click();
  await page.locator('#job-status').filter({hasText:/^COMPLETED/}).waitFor({timeout:90000});
  const resetJobId=(await page.locator('#job-meta').textContent()).match(/Job: ([a-f0-9]+)/)[1];
  const resetJob=await(await page.request.get(base+'/plan/jobs/'+resetJobId)).json();assert.ok(resetJob.options.length>=1);
  const resetModel=await(await page.request.get(base+`/plan/jobs/${resetJobId}/files/option-1/model.json`)).json();
  assert.equal(Number(resetModel.project.site.width_m),10);assert.equal(Number(resetModel.project.site.length_m),8);
  await fs.writeFile(path.join(out,'reset-job.json'),JSON.stringify(resetJob,null,2));
  await page.screenshot({path:path.join(out,'05-reset-and-plan.png'),fullPage:true});
  assert.deepEqual(errors,[]);await fs.writeFile(path.join(out,'browser.json'),JSON.stringify({status:'PASS',browser:browser.version(),source_sha256:initial.source.source.sha256,job_id:job.id,three_options:'PASS',source_binding:'checked separately',persian_failure:'PASS',sample_reset:'PASS',brief_reload:'PASS',invalid_input:'PASS',unsupported:'PASS',retained_previous:'PASS',interactive_undo:'DEFERRED',architectural_quality:'NEEDS_DESIGN_REVIEW',javascript_errors:errors},null,2));
  const imgs=['01-confirm-site','02-confirm-brief','03-real-plans','04-rejected-preserves-result','05-reset-and-plan'];await fs.writeFile(path.join(out,'index.html'),'<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><title>MASTER-ARCH-01 — Evidence</title><h1>زمین واقعی تا پلان؛ گزارش ثابت، نه چت زنده</h1><p>NEEDS_DESIGN_REVIEW · نورگیری، شمال، مبلمان و مقررات UNVERIFIED · Undo تعاملی DEFERRED</p>'+imgs.map(x=>`<h2>${x}</h2><img style="max-width:100%" src="${x}.png">`).join('')+'<p>خروجی‌ها در downloads/؛ اجرای زنده نیازمند راه‌اندازی محلی Studio است.</p></html>');
  console.log(JSON.stringify({status:'PASS',job_id:job.id,browser:browser.version()}));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
