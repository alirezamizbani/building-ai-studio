const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_PATH);
const base = process.env.PLAN_STUDIO_URL || 'http://127.0.0.1:8766';
const out = process.env.STUDIO_EVIDENCE || 'studio-evidence';
(async()=>{
 await fs.mkdir(path.join(out,'downloads'),{recursive:true});
 const browser=await chromium.launch(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH,headless:true,args:['--disable-gpu','--no-sandbox']}:{channel:'chrome',headless:true,args:['--disable-gpu']});
 try{
  const page=await browser.newPage({viewport:{width:1440,height:1000},acceptDownloads:true});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto(base+'/plan/');
  const chat=await browser.newPage();
  await chat.goto(base+'/plan/');await chat.locator('#assistant-reply').fill('۱۰ در ۸');await chat.locator('#assistant-send').click();await chat.locator('#assistant-message').filter({hasText:'10 × 8'}).waitFor();
  await chat.locator('#assistant-reply').fill('بله');await chat.locator('#assistant-send').click();await chat.locator('#assistant-message').filter({hasText:'کاربری'}).waitFor();
  await chat.locator('#assistant-reply').fill('مسکونی');await chat.locator('#assistant-send').click();await chat.locator('#assistant-message').filter({hasText:'چند طبقه'}).waitFor();await chat.close();
  await page.locator('#legacy-mode > summary').click();await page.locator('#generate').waitFor({state:'visible'});
  await page.locator('#generate:not([disabled])').waitFor();
  await page.screenshot({path:path.join(out,'01-brief.png'),fullPage:true});
  assert.equal(await page.locator('#width').inputValue(),'10');assert.equal(await page.locator('#length').inputValue(),'8');
  async function run(){
   const pending=page.waitForResponse(r=>r.url()===base+'/plan/jobs'&&r.request().method()==='POST');
   await page.locator('#generate').click();const response=await pending;
   return response;
  }
  const response=await run();assert.equal(response.status(),202);const start=await response.json();
  await fs.writeFile(path.join(out,'submitted-brief.json'),response.request().postData());
  await page.locator('#job-status').filter({hasText:/^COMPLETED/}).waitFor({timeout:90000});
  for(const img of await page.locator('.plan-card img').all()){await img.waitFor({state:'visible'});assert.ok(await img.evaluate(i=>i.complete&&i.naturalWidth>0));}
  const job=await (await page.request.get(base+'/plan/jobs/'+start.id)).json();
  assert.equal(job.id,start.id);
  assert.equal(job.options.length,3);assert.equal(job.result.three_options_acceptance,'PASS');
  assert.deepEqual(job.transitions,['QUEUED','RUNNING','COMPLETED']);
  assert.equal(job.interactive_undo,'DEFERRED');assert.equal(await page.locator('#undo').isDisabled(),true);
  await fs.writeFile(path.join(out,'job.json'),JSON.stringify(job,null,2));
  const visible=await page.locator('.plan-card').evaluateAll(cards=>cards.map(c=>({option:Number(c.dataset.option),rows:[...c.querySelectorAll('tr')].slice(1).map(r=>[...r.cells].map(x=>x.textContent))})));
  await fs.writeFile(path.join(out,'visible-rooms.json'),JSON.stringify(visible,null,2));
  for(const option of job.options){
   const card=page.locator(`.plan-card[data-option="${option.option}"]`);
   await card.locator("details > summary").click();
   for(const file of option.files){
    const pending=page.waitForEvent('download');await card.locator(`a[href$="/${file}"]`).click();const download=await pending;
    assert.equal(await download.failure(),null);await download.saveAs(path.join(out,'downloads',file.replaceAll('/','-')));
    // Keep real clicks below Chromium's automatic-download flood threshold.
    await new Promise(r=>setTimeout(r,200));
   }
  }
  await page.screenshot({path:path.join(out,'02-three-plans.png'),fullPage:true});
  assert.equal(job.history.status,'AVAILABLE');assert.ok(job.history.diff.length>0);
  await page.locator('#versions summary').click();
  await page.locator('#versions').screenshot({path:path.join(out,'03-version-diff.png')});
  for(const file of ['version-2/model.json','version-2/plan.dxf','diff.json','changeset.json','undo.json']){
   const pending=page.waitForEvent('download');await page.locator(`#version-downloads a[href$="/${file}"]`).click();const download=await pending;
   assert.equal(await download.failure(),null);await download.saveAs(path.join(out,'downloads',file.replaceAll('/','-')));
    // Keep real clicks below Chromium's automatic-download flood threshold.
    await new Promise(r=>setTimeout(r,200));
  }
  await page.locator('#living-target_area_m2').fill('99');
  const bad=await run();assert.equal(bad.status(),400);
  await page.locator('#job-status').filter({hasText:'REQUEST_ERROR'}).waitFor();
  assert.equal(await page.locator('.plan-card').count(),0);assert.match(await page.locator('#job-error').textContent(),/400/);
  await page.screenshot({path:path.join(out,'04-invalid-brief.png'),fullPage:true});
  async function noSolution(submitted,expected){
   assert.match(submitted.id,/^[a-f0-9]{32}$/);
   const deadline=Date.now()+90000;let current;
   do{
    const response=await page.request.get(base+'/plan/jobs/'+submitted.id);assert.equal(response.status(),200);
    current=await response.json();assert.equal(current.id,submitted.id);
    if(!['QUEUED','RUNNING'].includes(current.state))break;
    await page.waitForTimeout(100);
   }while(Date.now()<deadline);
   assert.equal(current.state,'NO_SOLUTION');assert.equal(current.result.status,expected);
   assert.equal(current.options.length,0);assert.equal(current.result.accepted_plan_count,0);
   const statuses=current.result.options.map(o=>o.solver.status);assert.equal(statuses.length,3);
   assert.ok(statuses.every(s=>s==='UNKNOWN'||s==='INFEASIBLE'));
   if(expected==='UNKNOWN')assert.ok(statuses.includes('UNKNOWN'));
   else assert.ok(statuses.every(s=>s==='INFEASIBLE'));
   // Wait for the terminal rendering of THIS Job, never a previous Job's message.
   await page.locator('#job-meta').filter({hasText:submitted.id}).filter({hasText:'NO_SOLUTION'}).waitFor({timeout:15000});
   assert.match(await page.locator('#job-status').textContent(),/[\u0600-\u06ff]/);
   const explanation=await page.locator('#job-error').textContent();assert.match(explanation,/[\u0600-\u06ff]/);
   assert.ok(current.diagnosis.reasons.length>0);
   for(const reason of current.diagnosis.reasons)assert.ok(explanation.includes(reason));
   assert.deepEqual(current.diagnosis.families.map(f=>f.status),statuses);
   assert.equal(await page.locator('.plan-card').count(),0);assert.ok(await page.locator('#plan-results').isHidden());
   assert.equal(await page.locator('.plan-card button:not([disabled])').count(),0);
   assert.equal(await page.locator('.plan-card img').count(),0);
   return current;
  }
  await page.locator('#living-target_area_m2').fill('24');await page.locator('#budget').fill('0.000000001');
  const unknownStart=await (await run()).json();
  assert.notEqual(unknownStart.id,start.id);
  const unknown=await noSolution(unknownStart,'UNKNOWN');
  await fs.writeFile(path.join(out,'unknown-job.json'),JSON.stringify(unknown,null,2));
  await page.screenshot({path:path.join(out,'05-unknown.png'),fullPage:true});
  await page.locator('#budget').fill('5');
  for(const f of ['min_area_m2','target_area_m2','max_area_m2'])await page.locator('#living-'+f).fill('100');
  const impossible=await (await run()).json();
  assert.notEqual(impossible.id,unknownStart.id);assert.notEqual(impossible.id,start.id);
  const infeasible=await noSolution(impossible,'INFEASIBLE');
  await fs.writeFile(path.join(out,'infeasible-job.json'),JSON.stringify(infeasible,null,2));
  await page.screenshot({path:path.join(out,'06-infeasible.png'),fullPage:true});
  assert.deepEqual(errors,[]);
  const evidence={status:'STUDIO_BROWSER_PASS',browser:browser.version(),job_id:job.id,actual_downloads:23,
   real_brief_gateway_solver_views:'PASS',invalid_brief:'PASS',unknown_no_fake_views:'PASS',infeasible_no_fake_views:'PASS',
   backend_version_diff_view:'PASS',interactive_edit:'DEFERRED',interactive_undo:'DEFERRED',architecture_quality:'NEEDS_DESIGN_REVIEW',daylight_furniture:'UNVERIFIED',javascript_errors:errors};
  await fs.writeFile(path.join(out,'browser.json'),JSON.stringify(evidence,null,2));console.log(JSON.stringify(evidence));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
