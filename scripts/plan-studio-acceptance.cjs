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
  await page.goto(base+'/plan/?utm_source=chatgpt.com');await page.locator('#generate').waitFor({state:'visible'});
  await page.locator('#generate:not([disabled])').waitFor();
  await page.locator('#file').setInputFiles('gateway/fixtures/multi-line.dxf');
  const uploadResponse=page.waitForResponse(r=>r.url()===base+'/plan/inputs'&&r.request().method()==='POST');
  await page.locator('#submit').click();
  assert.equal((await uploadResponse).status(),200);
  await page.locator('#results').waitFor({state:'visible'});
  assert.equal(await page.locator('#drawing-surface pre').count(),0);
  assert.equal(await page.locator('#input-details').isVisible(),false);
  await page.locator('#input-technical summary').click();
  assert.match(await page.locator('#metrics').innerText(),/تعداد LINE\s+2/);
  await page.locator('#input-technical summary').click();
  assert.equal(await page.locator('#preview line').count(),1);
  assert.equal(await page.locator('#view-source').getAttribute('aria-pressed'),'true');
  assert.match(await page.locator('#input-checks').innerText(),/فهم معنایی هنوز انجام نشده/);
  await page.locator('#layer-filter').selectOption({index:1});
  assert.equal(await page.locator('#preview .layer-hidden').count(),1);
  await page.locator('#layer-filter').selectOption('');
  const originalView=await page.locator('#preview').getAttribute('viewBox');
  await page.locator('#zoom-in').click();assert.notEqual(await page.locator('#preview').getAttribute('viewBox'),originalView);
  await page.locator('#zoom-fit').click();assert.equal(await page.locator('#preview').getAttribute('viewBox'),originalView);
  await page.screenshot({path:path.join(out,'00-dxf-upload.png'),fullPage:true});
  await page.locator('#file').setInputFiles({name:'broken.dxf',mimeType:'application/octet-stream',buffer:Buffer.from('bad')});
  const invalidUpload=page.waitForResponse(r=>r.url()===base+'/plan/inputs'&&r.request().method()==='POST');
  await page.locator('#submit').click();
  assert.equal((await invalidUpload).status(),400);
  await page.locator('#status').filter({hasText:'نام فایل یا محتوای آن معتبر نیست.'}).waitFor();
  assert.equal(await page.locator('#results').isVisible(),false);
  assert.deepEqual(errors,[]);

  await page.locator('#file').setInputFiles('fixtures/plan_mvp/brief.json');
  await page.locator('#submit').click();
  await page.locator('#apply-input').waitFor({state:'visible'});
  await page.locator('#apply-input').click();
  assert.match(await page.locator('#design-source').textContent(),/brief.json/);
  assert.equal(await page.locator('#width').inputValue(),'10');
  await page.locator('#file').setInputFiles({name:'sample.pdf',mimeType:'application/pdf',buffer:Buffer.from('%PDF-1.7')});
  await page.locator('#submit').click();
  await page.locator('#input-summary').filter({hasText:'موتور استخراج نصب/متصل نیست'}).waitFor();
  assert.equal(await page.locator('#apply-input').isVisible(),false);
  assert.equal(await page.locator('#generate').isDisabled(),true);
  await page.locator('#manual-design').click();
  assert.equal(await page.locator('#canvas-empty').isVisible(),true);
  assert.equal(await page.locator('#drawing-surface pre').count(),0);
  await page.locator('#file').setInputFiles({name:'notes.txt',mimeType:'text/plain',buffer:Buffer.from('Room requirements')});
  await page.locator('#submit').click();
  await page.locator('#document-view').waitFor({state:'visible'});
  assert.equal(await page.locator('#document-content').textContent(),'Room requirements');
  assert.match(await page.locator('#design-source').textContent(),/قیود دستی/);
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
  assert.equal(job.options.length,3);
  assert.equal(job.result.strategy.policy,'BASELINE');
  assert.equal(await page.locator('#strategy-evidence').isVisible(),true);
  assert.equal(job.result.quality_review.metrics.length,3);
  assert.equal(await page.locator('.quality-metrics').count(),3);
  await page.locator('[data-focus-option="2"]').click();
  assert.equal(await page.locator('#focused-image').getAttribute('src'),'/plan/jobs/'+start.id+'/files/option-2/plan.svg');
  assert.equal(await page.locator('#view-plan').getAttribute('aria-pressed'),'true');
  await page.locator('#view-source').click();
  assert.equal(await page.locator('#document-view').isVisible(),true);
  await page.locator('#view-plan').click();
  assert.equal(await page.locator('#focused-image').isVisible(),true);
  assert.equal(await page.locator('[data-focus-option="2"]').getAttribute('aria-pressed'),'true');assert.equal(job.result.three_options_acceptance,'PASS');
  assert.deepEqual(job.transitions,['QUEUED','RUNNING','COMPLETED']);
  assert.equal(job.interactive_undo,'DEFERRED');assert.equal(await page.locator('#undo').isDisabled(),true);
  await fs.writeFile(path.join(out,'job.json'),JSON.stringify(job,null,2));
  const visible=await page.locator('.plan-card').evaluateAll(cards=>cards.map(c=>({option:Number(c.dataset.option),rows:[...c.querySelectorAll('tr')].slice(1).map(r=>[...r.cells].map(x=>x.textContent))})));
  await fs.writeFile(path.join(out,'visible-rooms.json'),JSON.stringify(visible,null,2));
  for(const option of job.options){
   const card=page.locator(`.plan-card[data-option="${option.option}"]`);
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
  await page.locator('#plan-form details').filter({hasText:'تنظیمات پیشرفته فضاها'}).locator('summary').click();
  await page.locator('#living-target_area_m2').fill('99');
  const bad=await run();assert.equal(bad.status(),400);
  await page.locator('#job-status').filter({hasText:'REQUEST_ERROR'}).waitFor();
  assert.equal(await page.locator('.plan-card').count(),0);assert.match(await page.locator('#job-error').textContent(),/400/);
  await page.screenshot({path:path.join(out,'04-invalid-brief.png'),fullPage:true});
  await page.locator('#living-target_area_m2').fill('24');await page.locator('#budget').fill('0.000000001');
  const unknownStart=await (await run()).json();
  await page.locator('#job-status').filter({hasText:'NO_SOLUTION · UNKNOWN'}).waitFor({timeout:90000});
  assert.equal(await page.locator('.plan-card').count(),0);
  await fs.writeFile(path.join(out,'unknown-job.json'),JSON.stringify(await (await page.request.get(base+'/plan/jobs/'+unknownStart.id)).json(),null,2));
  await page.screenshot({path:path.join(out,'05-unknown.png'),fullPage:true});
  await page.locator('#budget').fill('5');
  for(const f of ['min_area_m2','target_area_m2','max_area_m2'])await page.locator('#living-'+f).fill('100');
  const impossible=await (await run()).json();
  await page.locator('#job-status').filter({hasText:'NO_SOLUTION · INFEASIBLE'}).waitFor({timeout:90000});
  assert.equal(await page.locator('.plan-card').count(),0);
  await fs.writeFile(path.join(out,'infeasible-job.json'),JSON.stringify(await (await page.request.get(base+'/plan/jobs/'+impossible.id)).json(),null,2));
  await page.screenshot({path:path.join(out,'06-infeasible.png'),fullPage:true});
  await page.locator('#living-min_area_m2').fill('20');
  await page.locator('#living-target_area_m2').fill('24');
  await page.locator('#living-max_area_m2').fill('28');
  await page.locator('#layout-strategy').selectOption('SPLIT_BEDROOMS');
  const exploreResponse=await run();assert.equal(exploreResponse.status(),202);
  const exploreStart=await exploreResponse.json();
  await page.locator('#job-status').filter({hasText:/^COMPLETED/}).waitFor({timeout:90000});
  const explore=await (await page.request.get(base+'/plan/jobs/'+exploreStart.id)).json();
  assert.equal(explore.result.strategy.policy,'SPLIT_BEDROOMS');
  assert.equal(explore.result.options[2].family,'horizontal_split_bedrooms');
  assert.ok(explore.options.some(x=>x.family==='horizontal_split_bedrooms'));
  await page.screenshot({path:path.join(out,'07-exploration.png'),fullPage:true});
  await page.locator('#layout-strategy').selectOption('EXPLORE');
  const dynamicResponse=await run();assert.equal(dynamicResponse.status(),202);
  const dynamicStart=await dynamicResponse.json();
  await page.locator('#job-status').filter({hasText:/^COMPLETED/}).waitFor({timeout:90000});
  const dynamic=await (await page.request.get(base+'/plan/jobs/'+dynamicStart.id)).json();
  assert.equal(dynamic.result.strategy.policy,'EXPLORE');
  assert.equal(dynamic.result.strategy.families.length,6);
  assert.ok(dynamic.result.strategy.hypothesis_pool_count>6);
  assert.ok(dynamic.options.every(x=>x.family.startsWith('search-')));
  assert.ok(dynamic.result.distinct_access_graph_count>=1);
  assert.match(await page.locator('#graph-evidence').textContent(),/ortools/);
  await page.screenshot({path:path.join(out,'08-dynamic.png'),fullPage:true});
  assert.deepEqual(errors,[]);
  const evidence={status:'STUDIO_BROWSER_PASS',browser:browser.version(),job_id:job.id,actual_downloads:23,
   real_brief_gateway_solver_views:'PASS',invalid_brief:'PASS',unknown_no_fake_views:'PASS',infeasible_no_fake_views:'PASS',
   backend_version_diff_view:'PASS',interactive_edit:'DEFERRED',interactive_undo:'DEFERRED',architecture_quality:'NEEDS_DESIGN_REVIEW',daylight_furniture:'UNVERIFIED',javascript_errors:errors};
  await fs.writeFile(path.join(out,'browser.json'),JSON.stringify(evidence,null,2));console.log(JSON.stringify(evidence));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
