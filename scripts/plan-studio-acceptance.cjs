const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_PATH);
const base = process.env.PLAN_STUDIO_URL || 'http://127.0.0.1:8766';
const out = process.env.STUDIO_EVIDENCE || 'studio-evidence';
async function residentialSiteScope(browser) {
 const page=await browser.newPage({viewport:{width:1280,height:900}});
 const errors=[];page.on("pageerror",error=>errors.push(error.message));
 const {createHash}=require("node:crypto");
 try{
  await page.goto(base+"/plan/");
  await page.locator("#workspace-view").click();
  await page.locator("#generate:not([disabled])").waitFor();
  const post=path=>page.waitForResponse(r=>r.url()===base+path&&r.request().method()==="POST");
  async function bind(name,x,y,w,h){
   const points=[[x,y],[x+w,y],[x+w,y+h],[x,y+h]];
   const raw=["0","SECTION","2","HEADER","9","$ACADVER","1","AC1015","9","$INSUNITS","70","6","0","ENDSEC","0","SECTION","2","ENTITIES","0","LWPOLYLINE","100","AcDbEntity","8","SITE","100","AcDbPolyline","90","4","70","1",...points.flatMap(([a,b])=>["10",a,"20",b]),"0","ENDSEC","0","EOF",""].join("\n");
   const sha=createHash("sha256").update(raw).digest("hex");
   await page.locator("#file").setInputFiles({name,mimeType:"application/octet-stream",buffer:Buffer.from(raw)});
   if(name==="lot-b.dxf"){
    await page.locator("#zoning-view").waitFor({state:"hidden"});
    assert.equal(await page.locator("#program-run").isDisabled(),true);
   }
   const response=post("/plan/inputs");
   await page.locator("#submit").click();
   const http=await response;assert.equal(http.status(),200);
   const report=await http.json();
   assert.equal(report.source.sha256,sha);
   assert.deepEqual(report.site_candidate.origin_raw.map(Number),[x,y]);
   assert.deepEqual([report.site_candidate.width_m,report.site_candidate.length_m].map(Number),[w,h]);
   assert.equal(report.evidence.site_scale_witness.status,"PASS");
   await page.locator("#apply-input").click();
   await page.locator("#program-run:not([disabled])").waitFor({state:"attached"});
   if(!(await page.locator("#program-edit").evaluate(el=>el.open)))await page.locator("#program-edit > summary").click();
   assert.equal(await page.locator("#program-site").inputValue(),"600");
   return sha;
  }
  async function allocate(sha){
   await page.locator("#program-example").click();
   const response=post("/plan/program");
   await page.locator("#program-run").click();
   const http=await response;assert.equal(http.status(),200);
   const result=await http.json();
   assert.equal(result.status,"AREA_STUDY_ONLY");
   assert.equal(result.geometry_status,"NOT_RUN");
   assert.equal(result.program.source_sha256,sha);
   assert.equal(Number(result.program.site_area_m2),600);
   assert.equal(Number(result.program.gross_total_limit_m2),3000);
   assert.equal(result.program.floors.length,5);
   const [unit]=result.program.groups;assert.equal(unit.count,26);
   assert.ok(result.results.length>0&&result.results.every(r=>r.status==="ALLOCATION_PASS"&&r.verification.totals[unit.group_id]===26));
   await page.locator("#zoning-run:not([disabled])").waitFor();
   return result.study_ref;
  }
  async function zone(study){
   await page.locator("#zoning-strategy").selectOption("BALANCED");
   await page.locator("#zoning-width").fill("30");
   await page.locator("#zoning-length").fill("20");
   const response=post("/plan/program/zoning");
   await page.locator("#zoning-run").click();
   const http=await response;assert.equal(http.request().postDataJSON().study_ref,study);
   return [http.status(),await http.json()];
  }
  const a=await bind("lot-a.dxf",100,200,30,20),studyA=await allocate(a);
  const [statusA,resultA]=await zone(studyA);
  assert.equal(statusA,200);
  assert.equal(resultA.status,"ZONING_PASS");
  assert.equal(resultA.site_scope,"LOCAL_RECTANGLE_SIZE_ONLY");
  await page.locator("#zoning-view").waitFor({state:"visible"});
  const visibleScope=await page.locator("#zoning-status").innerText();
  const b=await bind("lot-b.dxf",400,500,40,15);assert.notEqual(b,a);
  assert.equal(await page.locator("#zoning-view").isVisible(),false);
  assert.match(await page.locator("#program-status").innerText(),/نتایج قبلی/);
  const studyB=await allocate(b);assert.notEqual(studyA,studyB);
  const [statusB,resultB]=await zone(studyB);
  assert.equal(statusB,400);assert.equal(resultB.zoning_ref,undefined);
  await page.locator("#zoning-status").filter({hasText:"محدوده از ابعاد زمین تأییدشده بزرگ‌تر است."}).waitFor();
  assert.equal(await page.locator("#zoning-view").isVisible(),false);
  assert.deepEqual(errors,[]);
  assert.match(visibleScope,/فقط ابعاد مستطیلی زمین/);
  assert.match(visibleScope,/مختصات فایل ورودی/);
  return "PASS";
 }finally{await page.close();}
}

(async()=>{
 await fs.mkdir(path.join(out,'downloads'),{recursive:true});
 const browser=await chromium.launch(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH,headless:true,args:['--disable-gpu','--no-sandbox']}:{channel:'chrome',headless:true,args:['--disable-gpu']});
 try{
  const page=await browser.newPage({viewport:{width:1440,height:1000},acceptDownloads:true});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto(base+'/plan/?utm_source=chatgpt.com');await page.locator('#workspace-view').click();await page.locator('#generate').waitFor({state:'visible'});
  await page.locator('#generate:not([disabled])').waitFor();
  // Synthetic view-only fixture: concave L polygon, nonzero origin, north-up.
  // Does not assert solver/Verifier support for irregular building geometry.
  const concave=await page.evaluate(()=>{
   const polygon={vertices:[{x:10,y:20},{x:14,y:20},{x:14,y:22},{x:12,y:22},{x:12,y:24},{x:10,y:24}]};
   const bounds=StudioSpatialView.metrics(polygon);
   return {area:bounds.area,boxArea:bounds.w*bounds.h,points:StudioSpatialView.points(polygon,bounds)};
  });
  assert.deepEqual(concave,{area:12,boxArea:16,points:"0,4 4,4 4,2 2,2 2,0 0,0"});

  await page.locator('#study-history summary').click();
  await page.locator('#study-history-status').filter({hasText:/ذخیره دائمی فعال نیست|هنوز مطالعه‌ای ذخیره نشده|مطالعه ذخیره‌شده/}).waitFor();
  await page.locator('#study-history summary').click();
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
  // A failed source upload must never silently fall back to manual design.
  assert.equal(await page.locator("#generate").isDisabled(),true);
  assert.equal(await page.locator("#source-recovery").isVisible(),true);
  assert.equal(await page.locator("#reselect-file").isEnabled(),true);
  await page.locator("#manual-design").click();
  assert.equal(await page.locator("#generate").isEnabled(),true);
  await page.locator('#strategy-settings summary').click();
  await page.locator('#layout-strategy').selectOption('GRAPH_SEARCH');
  const graphResponse=await run();assert.equal(graphResponse.status(),202);
  const graphStart=await graphResponse.json();
  await page.locator('#job-status').filter({hasText:/^COMPLETED/}).waitFor({timeout:90000});
  const graphJob=await (await page.request.get(base+'/plan/jobs/'+graphStart.id)).json();
  assert.equal(graphJob.result.strategy.generated_candidate_count,240);
  assert.equal(graphJob.result.options.length,6);
  assert.ok(graphJob.options.length<=3);
  assert.ok(graphJob.result.diversity_pairs.every(p=>p.distinct));
  assert.ok(graphJob.options.some(x=>x.family.startsWith('graph_h__')));
  assert.match(await page.locator('#strategy-note').textContent(),/240/);
  assert.equal(await page.locator('#design-progress [aria-current=step]').getAttribute('data-stage'),'verify');
  await page.screenshot({path:path.join(out,'08-graph-search.png'),fullPage:true});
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
  // QA-03/07: all source types invalidate previous manual authorization.
  await page.locator('#file').setInputFiles({name:'notes.txt',mimeType:'text/plain',buffer:Buffer.from('Room requirements')});
  assert.equal(await page.locator('#generate').isDisabled(),true);
  assert.equal(await page.locator('#program-run').isDisabled(),true);
  await page.locator('#submit').click();
  await page.locator('#document-view').waitFor({state:'visible'});
  assert.equal(await page.locator('#document-content').textContent(),'Room requirements');
  assert.equal(await page.locator('#apply-input').isVisible(),false);
  assert.equal(await page.locator('#generate').isDisabled(),true);
  assert.equal(await page.locator('#program-run').isDisabled(),true);
  assert.match(await page.locator('#design-source').textContent(),/هنوز تأیید نشده/);
  await page.locator('#manual-design').click();
  assert.equal(await page.locator('#generate').isEnabled(),true);
  assert.match(await page.locator('#design-source').textContent(),/قیود دستی/);
  // Rechecking the same file is a new source decision, not a stale opt-in.
  await page.locator('#submit').click();
  await page.locator('#document-view').waitFor({state:'visible'});
  assert.equal(await page.locator('#generate').isDisabled(),true);
  assert.equal(await page.locator('#program-run').isDisabled(),true);
  await page.locator('#manual-design').click();
  assert.equal(await page.locator('#generate').isEnabled(),true);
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
  assert.equal(job.publication.status,"PASS");
  assert.equal(job.publication.accepted_count,3);
  assert.match(await page.locator("#publication-status").textContent(),/بازخوانی مستقل سرور موفق/);
  const elements=job.options[0].spatial_snapshot.levels[0].spaces;
  assert.equal(await page.locator("#space-overlay .space-hit").count(),elements.length);
  const living=elements.find(n=>n.source_key==="living");
  await page.locator("#element-select").selectOption(living.node_id);
  assert.match(await page.locator("#element-properties").innerText(),/پذیرایی/);
  assert.equal(await page.locator("#space-overlay .selected").getAttribute("data-node-id"),living.node_id);
  await page.locator("#element-edit").click();
  assert.equal(await page.evaluate(()=>document.activeElement.id),"living-target_area_m2");
  assert.equal(await page.locator("#element-edit").isEnabled(),true);

  assert.equal(job.result.strategy.policy,'BASELINE');
  assert.equal(await page.locator('#strategy-evidence').isVisible(),true);
  assert.equal(job.result.quality_review.metrics.length,3);
  assert.equal(await page.locator('.quality-metrics').count(),3);
  assert.equal(await page.locator("#result-context").getAttribute("data-stale"),"false");
  await page.locator("#living-target_area_m2").fill("25");
  assert.equal(await page.locator("#result-context").getAttribute("data-stale"),"true");
  assert.equal(await page.locator("#element-edit").isDisabled(),true);
  await page.locator("#living-target_area_m2").fill("24");
  assert.equal(await page.locator("#result-context").getAttribute("data-stale"),"false");
  assert.equal(await page.locator("#diagnostics").isVisible(),true);
  assert.ok(job.result.options.every(x=>x.verification.status==="GEOMETRY_PASS"));
  // Actual backend results: the Studio displays, rather than invents, decisions.
  assert.ok(job.result.options.every(x=>x.verdict_bundle.status==="PASS"&&x.decision.action==="VERIFY_EXPORT"));
  assert.equal(await page.locator("#decision-overview").isVisible(),true);
  assert.deepEqual(await page.locator("#decision-counts dd").allTextContents(),["3","0","0","0"]);
  assert.equal(await page.locator("#strategy-attempts [data-action=VERIFY_EXPORT][data-verdict=PASS]").count(),3);
  await page.locator('[data-focus-option="2"]').click();
  assert.equal(await page.locator('#focused-image').getAttribute('src'),'/plan/jobs/'+start.id+'/files/option-2/plan-cad.svg');
  assert.equal(await page.locator('#view-plan').getAttribute('aria-pressed'),'true');
  assert.equal(await page.locator("#site-overlay-toggle").isVisible(),false);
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
  assert.equal(job.history.status,'DEFERRED');assert.equal(job.result.acceptance_demo,false);
  assert.equal(job.result.undo_acceptance,'DEFERRED');
  assert.equal(await page.locator('#versions').isVisible(),false);
  assert.equal((await page.request.get(base+'/plan/jobs/'+start.id+'/files/version-2/model.json')).status(),404);
  await page.locator('#engineering-inspector').screenshot({path:path.join(out,'03-version-diff.png')});
  const storage=await (await page.request.get(base+"/plan/studies")).json();
  let savedRevisionCheck="STORE_DISABLED",releasedRevisionCheck="STORE_DISABLED",savedArchiveId=null;
  if(storage.status==="READY"){
   // Explicit save of two selections, then actual persisted parent/child restoration.
   async function saveSelected(){
    const pending=page.waitForResponse(r=>r.url()===base+"/plan/revisions/save"&&r.request().method()==="POST");
    await page.locator("#save-revision").click();const response=await pending;
    assert.equal(response.status(),201);const data=await response.json();
    await page.locator("#revision-status").filter({hasText:"ذخیره شدند"}).waitFor();
    return data;
   }
   const parent=await saveSelected();savedArchiveId=parent.id;
   await page.locator('[data-focus-option="3"]').click();
   const child=await saveSelected();assert.equal(child.parent_id,parent.id);
   await page.locator("#study-history summary").click();
   async function reopen(button,id,selected){
    const pending=page.waitForResponse(r=>r.url()===base+"/plan/revisions/restore"&&r.request().method()==="POST");
    await page.locator(button).click();const response=await pending;assert.equal(response.status(),200);
    const restored=await response.json();assert.equal(restored.archive_id,id);assert.equal(restored.selected,selected);
    await page.locator("#revision-status").filter({hasText:"بدون تولید مجدد باز شد"}).waitFor();
    assert.equal(await page.locator(`[data-focus-option="${selected}"]`).getAttribute("aria-pressed"),"true");
    assert.equal(restored.job.id,job.id);
   }
   await reopen("#revision-undo",parent.id,2);
   await reopen("#revision-redo",child.id,3);
   await page.locator("#study-history summary").click();
   savedRevisionCheck="PASS";
  }
  if(process.env.STUDIO_REQUIRE_REVISION_STORE==="1")assert.equal(savedRevisionCheck,"PASS");

  await page.locator('#living-target_area_m2').fill('99');
  let invalidPosts=0;
  const observeInvalid=r=>{if(r.url()===base+'/plan/jobs'&&r.method()==='POST')invalidPosts++;};
  page.on('request',observeInvalid);
  await page.locator('#generate').click();
  await page.locator('#job-status').filter({hasText:'INPUT_ERROR'}).waitFor();
  assert.equal(invalidPosts,0);page.off('request',observeInvalid);
  assert.equal(await page.locator('.plan-card').count(),0);
  assert.match(await page.locator('#job-error').textContent(),/پذیرایی/);
  assert.equal(await page.evaluate(()=>document.activeElement.id),'living-target_area_m2');
  assert.equal(await page.locator("#decision-overview").isVisible(),false);
  await page.screenshot({path:path.join(out,'04-invalid-brief.png'),fullPage:true});
  await page.locator('#living-target_area_m2').fill('24');await page.locator('#budget').fill('0.000000001');
  // Simulate one interrupted status read, then resume the same real job.
  let interrupted=false;
  await page.route(/\/plan\/jobs\/[0-9a-f]{32}$/,async route=>{
   if(!interrupted&&route.request().method()==="GET"){interrupted=true;await route.abort();}else await route.continue();
  });
  const unknownStart=await (await run()).json();
  await page.locator("#resume-job").waitFor({state:"visible"});
  assert.equal(await page.locator("#generate").isDisabled(),true);
  assert.equal(await page.locator("#mode-program").isDisabled(),true);
  await page.locator("#resume-job").click();
  await page.unroute(/\/plan\/jobs\/[0-9a-f]{32}$/);

  await page.locator('#job-status').filter({hasText:'NO_SOLUTION · UNKNOWN'}).waitFor({timeout:90000});
  assert.equal(await page.locator('.plan-card').count(),0);
  await page.locator("#diagnostics summary").click();
  assert.match(await page.locator("#diagnostic-content").innerText(),/ناممکن بودن اثبات نشده/);
  const unknownJob=await (await page.request.get(base+'/plan/jobs/'+unknownStart.id)).json();
  assert.equal(unknownJob.id,unknownStart.id);
  assert.equal(await page.locator("#resume-job").isVisible(),false);
  assert.ok(unknownJob.result.options.every(x=>x.decision.action==="NEXT_BOUNDED_HYPOTHESIS"));
  assert.equal(await page.locator("#strategy-attempts [data-action=NEXT_BOUNDED_HYPOTHESIS][data-verdict=NOT_RUN]").count(),unknownJob.result.options.length);
  assert.deepEqual(await page.locator("#decision-counts dd").allTextContents(),["0","0","0",String(unknownJob.result.options.length)]);
  await fs.writeFile(path.join(out,'unknown-job.json'),JSON.stringify(unknownJob,null,2));
  await page.screenshot({path:path.join(out,'05-unknown.png'),fullPage:true});
  await page.locator('#budget').fill('5');
  for(const f of ['min_area_m2','target_area_m2','max_area_m2'])await page.locator('#living-'+f).fill('100');
  const impossible=await (await run()).json();
  await page.locator('#job-status').filter({hasText:'NO_SOLUTION · INFEASIBLE'}).waitFor({timeout:90000});
  assert.equal(await page.locator('.plan-card').count(),0);
  await fs.writeFile(path.join(out,'infeasible-job.json'),JSON.stringify(await (await page.request.get(base+'/plan/jobs/'+impossible.id)).json(),null,2));
  await page.screenshot({path:path.join(out,'06-infeasible.png'),fullPage:true});
  // Synthetic presentation fixture only: no solver, repair or engineering acceptance claimed.
  // A separate render exercise preserves the real no-solution screenshots above.
  await page.evaluate(({strategy,baseAttempt})=>{
   clearResults();
   const attempts=[
    {...baseAttempt,accepted:false,decision:{action:"BLOCKED_EVIDENCE"},verdict_bundle:{status:"BLOCKED"},verification:{status:"UNKNOWN",issues:null,dxf_errors:null}},
    {...baseAttempt,accepted:false,decision:{action:"REJECT_UNSUPPORTED_DEFECT"},verdict_bundle:{status:"FAIL"},verification:{status:"INVALID",issues:[{code:"FLOOR_ELEVATION_MISMATCH"}],dxf_errors:[]}},
    {...baseAttempt,accepted:false,decision:{action:"REPAIR_R1_APERTURE"},verdict_bundle:{status:"FAIL"},verification:{status:"GEOMETRY_PASS",issues:[],dxf_errors:["DXF mismatch"]},repair:{status:"SCOPED_REPAIR_PASS",before:{issues:[{code:"ACCESS_CLEAR_WIDTH_INVALID"}]},changed_openings:["synthetic"]}}
   ];
   renderStrategy({result:{strategy,options:attempts,diversity_pairs:[]}});
   $("job-error").textContent=noPlanMessage({status:"UNKNOWN",evidence_blocked_count:1});
  },{strategy:job.result.strategy,baseAttempt:job.result.options[0]});
  assert.deepEqual(await page.locator("#decision-counts dd").allTextContents(),["0","2","1","0"]);
  assert.equal(await page.locator("#strategy-attempts [data-action=BLOCKED_EVIDENCE][data-verdict=BLOCKED]").count(),1);
  assert.equal(await page.locator(".plan-card").count(),0);
  assert.match(await page.locator("#job-error").textContent(),/شواهد.*ناکافی/);
  await page.locator("#diagnostics summary").click();
  assert.match(await page.locator(".diagnostic-attempt[data-action=REPAIR_R1_APERTURE]").innerText(),/پذیرش نهایی این گزینه تأیید نشده/);
  assert.match(await page.locator(".diagnostic-attempt[data-action=REJECT_UNSUPPORTED_DEFECT]").innerText(),/عملگر اصلاح مجاز/);
  await page.setViewportSize({width:390,height:844});
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+2));
  await page.setViewportSize({width:1440,height:1000});
  await page.evaluate(()=>clearResults());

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
  if(savedArchiveId){
   await page.locator("#study-history summary").click();
   const release=page.locator(`[data-release-revision="${savedArchiveId}"]`);
   await release.waitFor();
   const pending=page.waitForResponse(r=>r.url()===base+"/plan/revisions/release"&&r.request().method()==="POST");
   await release.click();const response=await pending;assert.equal(response.status(),200);
   const released=await response.json();assert.equal(released.status,"RELEASED");assert.equal(released.job_id,job.id);
   await page.locator("#study-history-status").filter({hasText:"ظرفیت نشست آزاد شد"}).waitFor();
   assert.equal((await page.request.get(base+"/plan/jobs/"+job.id)).status(),404);
   assert.equal((await page.request.get(base+"/plan/studies/"+savedArchiveId)).status(),200);
   assert.equal((await page.request.get(base+"/plan/jobs/"+explore.id)).status(),200);
   releasedRevisionCheck="PASS";
   await page.locator("#study-history summary").click();
  }
  if(process.env.STUDIO_REQUIRE_REVISION_STORE==="1")assert.equal(releasedRevisionCheck,"PASS");
  // A real geometry edit, not a change to the Brief or a simulated rendering.
  let acceptedEdit=null;
  for(const candidate of explore.options){
   await page.locator(`[data-focus-option="${candidate.option}"]`).click();
   for(const divider of candidate.editable_dividers){
    for(const delta of ["0.1","-0.1"]){
     await page.locator("#divider-select").selectOption(divider.wall_id);
     assert.equal(await page.locator("#space-overlay .selected-divider").getAttribute("data-wall-id"),divider.wall_id);
     await page.locator("#divider-delta").fill(delta);
     const pending=page.waitForResponse(r=>r.url()===base+"/plan/edit/divider"&&r.request().method()==="POST");
     await page.locator("#divider-submit").click();const response=await pending;
     assert.equal(response.status(),200);const data=await response.json();
     if(data.status==="EDIT_ACCEPTED"){
      await page.locator("#divider-status").filter({hasText:"واقعاً تغییر کردند"}).waitFor();
      acceptedEdit=data;assert.equal(data.job.parent_job_id,explore.id);
      assert.equal(data.job.publication.status,"PASS");
      assert.equal(data.job.options[0].spatial_snapshot.problem_hash,candidate.spatial_snapshot.problem_hash);
      assert.notEqual(data.job.options[0].spatial_snapshot.source_digest,candidate.spatial_snapshot.source_digest);
      break;
     }
     assert.equal(data.status,"EDIT_REJECTED");
     await page.locator("#divider-status").filter({hasText:"والد بدون تغییر"}).waitFor();
    }
    if(acceptedEdit)break;
   }
   if(acceptedEdit)break;
  }
  assert.ok(acceptedEdit,"Expected a real feasible divider edit");
  await fs.writeFile(path.join(out,"divider-edit.json"),JSON.stringify(acceptedEdit,null,2));
  await page.screenshot({path:path.join(out,"07b-divider-edit.png"),fullPage:true});
  // Chain the new arrangement operation from the actual accepted divider child.
  const beforeSwap=acceptedEdit.job.options[0],spacesBefore=beforeSwap.spatial_snapshot.levels[0].spaces;
  const firstRoom=spacesBefore.find(n=>n.source_key==="bedroom_a"),secondRoom=spacesBefore.find(n=>n.source_key==="bedroom_b");
  await page.locator("#element-select").selectOption(firstRoom.node_id);
  await page.locator("#assistant-target").selectOption("model");
  await page.locator("#assistant-message").fill("جای خواب A و خواب B را عوض کن");
  const proposedResponse=page.waitForResponse(r=>r.url()===base+"/plan/assistant/tools/propose"&&r.request().method()==="POST");
  await page.locator("#assistant-send").click();
  const proposedReply=await proposedResponse;assert.equal(proposedReply.status(),200);
  const proposed=await proposedReply.json();
  assert.equal(proposed.origin,"EXPLICIT_COMMAND");
  assert.equal(proposed.status,"TOOL_PROPOSED");
  assert.equal(proposed.proposal.tool,"ROOM_SWAP");
  assert.equal(proposed.proposal.parent_digest,beforeSwap.spatial_snapshot.source_digest);
  await page.locator("#assistant-apply").waitFor({state:"visible"});
  assert.match(await page.locator("#assistant-changes").innerText(),/جابه‌جایی موقعیت دو فضا/);
  await page.locator("#tool-preview-overlay").waitFor({state:"visible"});
  const previewFirst=page.locator(`#tool-preview-overlay .tool-preview-after[data-node-id="${firstRoom.node_id}"]`);
  const previewPoints=await previewFirst.getAttribute("points");
  assert.equal(previewPoints,await page.evaluate(snap=>StudioSpatialView.points(
   snap.levels[0].spaces.find(n=>n.source_key==="bedroom_a").polygon,StudioSpatialView.frame(snap,1).boundary),proposed.proposal.preview_snapshot));
  assert.equal(await page.locator("#space-overlay [data-node-id='"+firstRoom.node_id+"']").getAttribute("points"),
   await page.evaluate(snap=>StudioSpatialView.points(
    snap.levels[0].spaces.find(n=>n.source_key==="bedroom_a").polygon,StudioSpatialView.frame(snap,1).boundary),beforeSwap.spatial_snapshot));
  await page.screenshot({path:path.join(out,"07c-tool-preview.png"),fullPage:true});
  // Execute on the actual server, then deliberately lose only the response.
  let lostOutcome=null;
  await page.route(base+"/plan/assistant/tools/apply",async route=>{
   const response=await route.fetch();
   assert.equal(response.status(),200);
   lostOutcome=await response.json();
   await route.abort();
  },{times:1});
  await page.locator("#assistant-apply").click();
  await page.locator("#assistant-recover:not([disabled])").waitFor({state:"visible"});
  assert.ok(lostOutcome);
  const swapResponse=page.waitForResponse(r=>r.url()===base+"/plan/assistant/tools/apply"&&r.request().method()==="POST");
  await page.locator("#assistant-recover").click();const swapReply=await swapResponse;
  assert.equal(swapReply.status(),200);
  const swapped=await swapReply.json();assert.equal(swapped.status,"EDIT_ACCEPTED");
  assert.deepEqual(swapped,lostOutcome);
  assert.equal(swapped.operation.state,"COMMITTED");
  assert.deepEqual(swapped.operation.transitions,["PROPOSED","APPROVED","EXECUTING","VERIFIED","COMMITTED"]);
  assert.equal(await page.locator("#tool-preview-overlay").isVisible(),false);
  await page.locator("#assistant-history").filter({hasText:"ابزار اجرا شد"}).waitFor();
  assert.equal(swapped.job.options[0].spatial_snapshot.source_digest,proposed.proposal.preview_child_digest);
  await fs.writeFile(path.join(out,"assistant-tool-proposal.json"),JSON.stringify(proposed,null,2));
  assert.equal(swapped.job.parent_job_id,acceptedEdit.job.id);
  assert.equal(swapped.job.publication.status,"PASS");
  const afterSwap=swapped.job.options[0].spatial_snapshot;
  assert.equal(afterSwap.problem_hash,beforeSwap.spatial_snapshot.problem_hash);
  assert.notEqual(afterSwap.source_digest,beforeSwap.spatial_snapshot.source_digest);
  const actualFirst=afterSwap.levels[0].spaces.find(n=>n.node_id===firstRoom.node_id);
  assert.deepEqual(actualFirst.polygon,secondRoom.polygon);
  const actualPoints=await page.locator(`#space-overlay [data-node-id="${firstRoom.node_id}"]`).getAttribute("points");
  assert.equal(actualPoints,await page.evaluate(snap=>StudioSpatialView.points(
   snap.levels[0].spaces.find(n=>n.source_key==="bedroom_a").polygon,StudioSpatialView.frame(snap,1).boundary),afterSwap));
  await fs.writeFile(path.join(out,"room-swap.json"),JSON.stringify(swapped,null,2));
  await page.screenshot({path:path.join(out,"07c-room-swap.png"),fullPage:true});
  // Both CI platforms enable the durable store and reclaimed one inactive slot.
  // Use the known real divider and reverse its movement after swapping rooms back.
  let compoundCheck="STORE_DISABLED",jointCheck="STORE_DISABLED";
  if(savedArchiveId){
   const saveSwapPending=page.waitForResponse(r=>r.url()===base+"/plan/revisions/save"&&r.request().method()==="POST");
   await page.locator("#save-revision").click();
   const saveSwapReply=await saveSwapPending;assert.equal(saveSwapReply.status(),201);
   const savedSwap=await saveSwapReply.json();
   await page.locator("#revision-status").filter({hasText:"ذخیره شدند"}).waitFor();
   const divider=beforeSwap.editable_dividers.find(w=>w.wall_id===acceptedEdit.evidence.command.wall_id);
   assert.ok(divider);
   const role=divider.low_role;
   const node=spacesBefore.find(n=>n.source_key===role);
   const orthogonal=divider.axis==="x"?"y":"x";
   const coords=node.polygon.vertices.map(p=>Number(p[orthogonal]));
   const deltaArea=-Number(acceptedEdit.evidence.command.delta_m)*(Math.max(...coords)-Math.min(...coords));
   const roles={living:"پذیرایی",bedroom_a:"خواب A",bedroom_b:"خواب B",kitchen:"آشپزخانه",bathroom:"سرویس",circulation:"گردش"};
   const command="جای خواب A و خواب B را عوض کن؛ سپس مساحت "+roles[role]+" را "+Math.abs(deltaArea).toFixed(4)+" مترمربع "+(deltaArea>0?"افزایش":"کاهش")+" بده";
   await page.locator("#assistant-target").selectOption("model");
   await page.locator("#assistant-message").fill(command);
   const proposalResponse=page.waitForResponse(r=>r.url()===base+"/plan/assistant/tools/propose"&&r.request().method()==="POST");
   await page.locator("#assistant-send").click();
   const reply=await proposalResponse;assert.equal(reply.status(),200);
   const compound=await reply.json();
   assert.equal(compound.status,"TOOL_PROPOSED",JSON.stringify(compound));
   assert.equal(compound.origin,"EXPLICIT_COMMAND");
   assert.equal(compound.proposal.tool,"EDIT_SEQUENCE");
   assert.deepEqual(compound.proposal.command.steps.map(x=>x.tool),["ROOM_SWAP","DIVIDER_MOVE"]);
   assert.equal(compound.proposal.parent_digest,afterSwap.source_digest);
   await page.locator("#assistant-apply").waitFor({state:"visible"});
   assert.match(await page.locator("#assistant-changes").innerText(),/زنجیره 2 عملیات/);
   await page.locator("#tool-preview-overlay").waitFor({state:"visible"});
   await page.screenshot({path:path.join(out,"07d-sequence-preview.png"),fullPage:true});
   const pending=page.waitForResponse(r=>r.url()===base+"/plan/assistant/tools/apply"&&r.request().method()==="POST");
   await page.locator("#assistant-apply").click();const response=await pending;
   assert.equal(response.status(),200);const published=await response.json();
   assert.equal(published.status,"EDIT_ACCEPTED");
   assert.equal(published.job.result.mission,"EDIT-SEQUENCE-01");
   assert.equal(published.job.parent_job_id,swapped.job.id);
   assert.equal(published.job.publication.status,"PASS");
   assert.equal(published.operation.state,"COMMITTED");
   assert.deepEqual(published.job.options[0].spatial_snapshot,compound.proposal.preview_snapshot);
   assert.equal(published.evidence.steps.length,2);
   assert.equal(published.evidence.steps[0].evidence.child_digest,published.evidence.steps[1].evidence.parent_digest);
   await page.locator("#focused-image").waitFor({state:"visible"});
   await page.waitForFunction(id=>document.getElementById("focused-image").getAttribute("src")===`/plan/jobs/${id}/files/option-1/plan-cad.svg`,published.job.id);
   assert.equal(await page.locator("#tool-preview-overlay").isVisible(),false);
   await fs.writeFile(path.join(out,"assistant-sequence-proposal.json"),JSON.stringify(compound,null,2));
   await fs.writeFile(path.join(out,"assistant-sequence.json"),JSON.stringify(published,null,2));
   await page.screenshot({path:path.join(out,"07e-sequence-result.png"),fullPage:true});
   compoundCheck="PASS";
   // Reclaim the now inactive swap snapshot before testing joint goals.
   await page.locator("#study-history summary").click();
   const release=page.locator(`[data-release-revision="${savedSwap.id}"]`);
   await release.waitFor();
   const releasePending=page.waitForResponse(r=>r.url()===base+"/plan/revisions/release"&&r.request().method()==="POST");
   await release.click();const releaseReply=await releasePending;assert.equal(releaseReply.status(),200);
   assert.equal((await releaseReply.json()).status,"RELEASED");
   await page.locator("#study-history-status").filter({hasText:"ظرفیت نشست آزاد شد"}).waitFor();
   await page.locator("#study-history summary").click();
   const jointParent=published.job.options[0],jointSpaces=jointParent.spatial_snapshot.levels[0].spaces;
   let jointProposal=null;
   for(const divider of jointParent.editable_dividers){
    const low=jointSpaces.find(n=>n.source_key===divider.low_role),high=jointSpaces.find(n=>n.source_key===divider.high_role);
    const orthogonal=divider.axis==="x"?"y":"x";
    const coords=low.polygon.vertices.map(p=>Number(p[orthogonal]));
    const span=Math.max(...coords)-Math.min(...coords);
    for(const sign of [1,-1]){
     const delta=sign*span*0.1;
     const phrase=(role,amount)=>"مساحت "+roles[role]+" را "+Math.abs(amount).toFixed(4)+" مترمربع "+(amount>0?"افزایش":"کاهش")+" بده";
     const message="همزمان "+phrase(low.source_key,delta)+"؛ "+phrase(high.source_key,-delta)+"؛ خطای مجاز ۰ مترمربع";
     await page.locator("#assistant-message").fill(message);
     const pending=page.waitForResponse(r=>r.url()===base+"/plan/assistant/tools/propose"&&r.request().method()==="POST");
     await page.locator("#assistant-send").click();const reply=await pending;assert.equal(reply.status(),200);
     const data=await reply.json();
     await page.locator("#assistant-send:not([disabled])").waitFor();
     if(data.status==="TOOL_PROPOSED"){jointProposal=data;break;}
     assert.equal(data.status,"NO_SCOPED_PROPOSAL");
    }
    if(jointProposal)break;
   }
   assert.ok(jointProposal,"Real simultaneous goal witness required");
   assert.equal(jointProposal.proposal.intent.kind,"joint");
   assert.ok(jointProposal.proposal.search.joint_goals.every(goal=>Number(goal.error_m2)===0));
   await page.locator("#assistant-apply").waitFor({state:"visible"});
   assert.match(await page.locator("#assistant-changes").innerText(),/اهداف هم‌زمان/);
   await page.screenshot({path:path.join(out,"07f-joint-preview.png"),fullPage:true});
   const jointPending=page.waitForResponse(r=>r.url()===base+"/plan/assistant/tools/apply"&&r.request().method()==="POST");
   await page.locator("#assistant-apply").click();const jointReply=await jointPending;assert.equal(jointReply.status(),200);
   const joint=await jointReply.json();
   assert.equal(joint.status,"EDIT_ACCEPTED");
   assert.equal(joint.experience_storage,"STORED");
   assert.equal(joint.job.parent_job_id,published.job.id);
   assert.deepEqual(joint.job.options[0].spatial_snapshot,jointProposal.proposal.preview_snapshot);
   await page.waitForFunction(id=>document.getElementById("focused-image").getAttribute("src")===`/plan/jobs/${id}/files/option-1/plan-cad.svg`,joint.job.id);
   await fs.writeFile(path.join(out,"assistant-joint-proposal.json"),JSON.stringify(jointProposal,null,2));
   await fs.writeFile(path.join(out,"assistant-joint.json"),JSON.stringify(joint,null,2));
   jointCheck="PASS";
  }
  if(process.env.STUDIO_REQUIRE_REVISION_STORE==="1"){assert.equal(compoundCheck,"PASS");assert.equal(jointCheck,"PASS");}



  assert.deepEqual(errors,[]);
  // Real translated nonzero-origin rectangular DXF; bound overlay is not a synthetic site.
  const siteDxf=["0","SECTION","2","HEADER","9","$ACADVER","1","AC1015","9","$INSUNITS","70","6","0","ENDSEC","0","SECTION","2","ENTITIES","0","LWPOLYLINE","100","AcDbEntity","8","SITE","100","AcDbPolyline","90","4","70","1","10","100","20","200","10","110","20","200","10","110","20","208","10","100","20","208","0","ENDSEC","0","EOF",""].join("\n");
  const rotatedDxf=siteDxf.replace("10\n100\n20\n200\n10\n110\n20\n200\n10\n110\n20\n208\n10\n100\n20\n208",
   "10\n100\n20\n200\n10\n108\n20\n206\n10\n102\n20\n214\n10\n94\n20\n208");
  assert.notEqual(rotatedDxf,siteDxf);
  await page.locator("#file").setInputFiles({name:"rotated-site.dxf",mimeType:"application/octet-stream",buffer:Buffer.from(rotatedDxf)});
  await page.locator("#submit").click();
  await page.locator("#results").waitFor({state:"visible"});
  // A rotated parcel now has a witnessed, strictly contained axis-aligned
  // proposal, not a rotated-boundary solver. Until explicit confirmation,
  // both detail and capacity generation remain blocked.
  await page.locator("#apply-input").waitFor({state:"visible"});
  assert.match(await page.locator("#site-size").textContent(),/محدوده پیشنهادی داخل مرز/);
  assert.match(await page.locator("#apply-input").textContent(),/تأیید محدوده داخل زمین/);
  assert.equal(await page.locator("#generate").isDisabled(),true);
  assert.equal(await page.locator("#program-run").isDisabled(),true);
  await page.locator("#file").setInputFiles({name:"bound-site.dxf",mimeType:"application/octet-stream",buffer:Buffer.from(siteDxf)});
  const siteResponse=page.waitForResponse(r=>r.url()===base+"/plan/inputs"&&r.request().method()==="POST");
  await page.locator("#submit").click();
  assert.equal((await siteResponse).status(),200);
  await page.locator("#apply-input").click();
  await page.locator("#entry").fill("5.5");
  await page.locator("#layout-strategy").selectOption("BASELINE");
  const boundResponse=await run();assert.equal(boundResponse.status(),202);
  const boundStart=await boundResponse.json();
  await page.locator("#job-status").filter({hasText:/^COMPLETED/}).waitFor({timeout:90000});
  const boundJob=await (await page.request.get(base+"/plan/jobs/"+boundStart.id)).json();
  assert.equal(boundJob.site_binding.filename,"bound-site.dxf");
  assert.deepEqual(boundJob.site_binding.origin_raw.map(Number),[100,200]);
  const northNote=page.locator("#plan-orientation-note");
  await northNote.waitFor({state:"visible"});
  assert.match(await northNote.textContent(),/شمال جغرافیایی تأیید نشده است.*فقط محور محلی \+Y و −Y/);
  assert.equal(await page.locator("#site-overlay-note").isVisible(),false);
  const planPath=`/plan/jobs/${boundJob.id}/files/option-${boundJob.options[0].option}/plan.svg`;
  assert.equal(await page.locator("#focused-image").getAttribute("src"),planPath.replace(/plan\.svg$/,"plan-cad.svg"));
  assert.equal(await page.locator("#focused-image").getAttribute("aria-describedby"),"plan-orientation-note");
  const sharePath=planPath.replace(/plan\.svg$/,"plan-share.svg");
  const boundSvg=page.locator('#plan-cards a[href="'+sharePath+'"]');
  assert.equal(await boundSvg.textContent(),"SVG برای اشتراک‌گذاری");
  const pendingShare=page.waitForEvent("download");
  await boundSvg.click();
  const shareDownload=await pendingShare;
  assert.equal(await shareDownload.failure(),null);
  const shareFile=path.join(out,"bound-plan-share.svg");
  await shareDownload.saveAs(shareFile);
  const [shared, canonical]=await Promise.all([
   fs.readFile(shareFile,"utf8"),
   page.request.get(base+planPath).then(r=>{assert.equal(r.status(),200);return r.text();})
  ]);
  const drawing=await page.evaluate(([share,original])=>{
   const parse=s=>new DOMParser().parseFromString(s,"image/svg+xml");
   const shared=parse(share),canonical=parse(original);
   const getPaths=d=>Array.from(d.querySelectorAll("path"),p=>p.getAttribute("d"));
   const paths=getPaths(shared);
   return {svg:shared.documentElement.localName,
           text:Array.from(shared.querySelectorAll("text"),node=>node.textContent),
           sameGeometry:paths.length>0&&JSON.stringify(paths)===JSON.stringify(getPaths(canonical))};
  },[shared,canonical]);
  assert.equal(drawing.svg,"svg");
  assert.ok(drawing.text.includes("↑ Local +Y · Geographic north unverified"));
  assert.ok(drawing.text.includes("Local −Y ↓"));
  assert.ok(drawing.text.every(t=>!["↑ N · +Y","S · −Y"].includes(t)));
  assert.equal(drawing.sameGeometry,true);
  assert.equal((await page.request.get(base+sharePath.replace(/option-\d+/,"option-999"))).status(),404);
  const boundDxf=page.locator(`#plan-cards a[href="/plan/jobs/${boundJob.id}/files/option-${boundJob.options[0].option}/plan.dxf"]`);
  await boundDxf.waitFor({state:"visible"});
  assert.equal(await boundDxf.textContent(),"DXF (مختصات محلی، متر)");
  const nativeDxf=page.locator('#plan-cards a[href="'+planPath.replace(/plan\.svg$/,"plan-source-xy.dxf")+'"]');
  assert.equal(await nativeDxf.textContent(),"DXF (XY و واحد فایل ورودی)");
  const nativePending=page.waitForEvent("download");
  await nativeDxf.click();
  const nativeDownload=await nativePending;
  assert.equal(await nativeDownload.failure(),null);
  assert.equal(nativeDownload.suggestedFilename(),`option-${boundJob.options[0].option}-plan-source-xy.dxf`);
  await nativeDownload.saveAs(path.join(out,"bound-plan-source-xy.dxf"));
  await page.locator("#site-overlay-toggle").click();
  await page.locator("#site-overlay").waitFor({state:"visible"});
  assert.equal(await page.locator("#site-overlay-toggle").getAttribute("aria-pressed"),"true");
  assert.equal(await page.locator("#site-overlay").getAttribute("hidden"),null);
  assert.equal(await page.locator("#site-overlay-rect").getAttribute("width"),"10");
  assert.equal(await page.locator("#site-overlay-rect").getAttribute("height"),"8");
  await page.screenshot({path:path.join(out,"09-bound-site-overlay.png"),fullPage:true});
  await page.locator("#site-overlay-toggle").click();
  assert.equal(await page.locator("#site-overlay").isVisible(),false);
  await page.locator("#site-overlay-toggle").click();
  await page.locator("#site-overlay").waitFor({state:"visible"});
  await page.setViewportSize({width:390,height:844});
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+2));
  assert.equal(await northNote.isVisible(),true);
  await page.screenshot({path:path.join(out,"10-mobile.png"),fullPage:true});
  await page.setViewportSize({width:1440,height:1000});
  assert.equal(await page.locator("#input-review-details").evaluate(el=>el.open),false);
  await page.locator("#mode-program").click();
  assert.equal(await page.locator("#design-controls").isVisible(),false);
  await page.locator("#program-example").click();
  assert.equal(await page.locator("#program-site").evaluate(el=>el.readOnly),true);
  await page.locator("#program-cap").fill("70");
  await page.locator("#program-reserve").fill("5");
  await page.locator("#program-floor-panel summary").click();
  await page.locator('#program-floor-overrides [data-level="1"] [data-override="cap"]').fill("65");
  assert.equal(await page.locator("#assistant-message").isDisabled(),false);
  assert.equal(await page.locator("#assistant-scope").isVisible(),true);
  await page.locator("#program-groups [data-field=count]").fill("10");
  await page.locator("#program-groups [data-field=area]").fill("20");
  await page.locator("#program-add").click();
  const secondGroup=page.locator("#program-groups .program-group").nth(1);
  await secondGroup.locator("[data-field=label]").fill("Service");await secondGroup.locator("[data-field=count]").fill("5");await secondGroup.locator("[data-field=area]").fill("5");
  await page.locator("#program-relations-panel summary").click();await page.locator("#program-add-relation").click();
  const allocation=page.waitForResponse(r=>r.url()===base+"/plan/program");
  await page.locator("#program-run").click();
  const allocationResponse=await allocation;assert.equal(allocationResponse.status(),200);
  const allocationData=await allocationResponse.json();assert.equal(allocationData.status,"AREA_STUDY_ONLY");
  assert.equal(allocationData.program.relations.length,1);
  assert.equal(Number(allocationData.program.floors[0].gross_limit_m2),65);
  assert.equal(Number(allocationData.program.floors[1].gross_limit_m2),70);
  assert.ok(allocationData.results.every(r=>r.verification.relation_failures.length===0));
  await page.locator("#program-results .program-floor").first().waitFor();
  assert.equal(await page.locator("#program-results .program-floor").count(),10);
  await page.screenshot({path:path.join(out,"11-program-allocation.png"),fullPage:true});
  await page.locator("#program-zoning").waitFor({state:"visible"});
  await page.locator("#zoning-width").fill("8");await page.locator("#zoning-length").fill("8");
  await page.locator("#zoning-form details summary").click();await page.locator("#core-width").fill("2");await page.locator("#core-length").fill("2");
  const zoning=page.waitForResponse(r=>r.url()===base+"/plan/program/zoning");
  await page.locator("#zoning-run").click();const zoningResponse=await zoning;assert.equal(zoningResponse.status(),200);
  const zoningData=await zoningResponse.json();assert.equal(zoningData.status,"ZONING_PASS");assert.equal(zoningData.verification.vertical_alignment_checked,true);assert.ok(zoningData.alternatives.length>=1);
  await page.locator("#zoning-view").waitFor({state:"visible"});
  assert.equal(await page.locator("#zoning-floor option").count(),5);
  if(zoningData.alternatives.length>1){await page.locator("#zoning-alternative").selectOption("1");await page.locator("#zoning-alternative").selectOption("0");}
  await page.locator("#zoning-floor").selectOption("3");assert.equal(await page.locator("#zoning-svg .zone-rect").count(),zoningData.floors[2].zones.length);
  const expectedIds=zoningData.spatial_snapshot.levels[2].spaces.map(n=>n.node_id).sort();
  const drawnIds=await page.locator("#zoning-svg .zone-rect").evaluateAll(nodes=>nodes.map(n=>n.dataset.nodeId).sort());assert.deepEqual(drawnIds,expectedIds);
  assert.equal(await page.locator("#program-edit").evaluate(el=>el.open),false);
  assert.equal(await page.locator("#allocation-review").evaluate(el=>el.open),false);
  assert.equal(await page.locator("#job-status").isVisible(),false);
  await page.screenshot({path:path.join(out,"12-program-zoning.png"),fullPage:true});
  await page.locator("#child-design summary").click();
  await page.locator("#child-groups [data-child=label]").fill("Room");await page.locator("#child-groups [data-child=area]").fill("4");
  const childResponse=page.waitForResponse(r=>r.url()===base+"/plan/program/subdivide");await page.locator("#child-run").click();
  const childData=await (await childResponse).json();assert.equal(childData.status,"ZONING_PASS");
  await page.locator("#child-svg .child-zone").first().waitFor();
  assert.deepEqual(await page.locator("#child-svg .child-zone").evaluateAll(nodes=>nodes.map(n=>n.dataset.nodeId).sort()),childData.spatial_snapshot.levels[0].spaces.map(n=>n.node_id).sort());
  const placement=childData.spatial_snapshot.parent_placement;
  const overlay=page.locator("#zoning-svg .child-placement-overlay");
  assert.equal(await overlay.getAttribute("data-parent-node-id"),placement.parent_zone_id);
  const local=await page.locator("#child-svg .child-zone").evaluateAll(nodes=>nodes.map(n=>({id:n.dataset.nodeId,points:n.getAttribute("points")})));
  const placed=await overlay.locator("polygon").evaluateAll(nodes=>nodes.map(n=>({id:n.dataset.childNodeId,points:n.getAttribute("points")})));
  const zone=childData.parent.zone;
  const parentBoundary=zoningData.spatial_snapshot.levels[2].boundary.vertices;
  const parentHeight=Math.max(...parentBoundary.map(p=>Number(p.y)));
  const floorHeight=Math.max(...childData.spatial_snapshot.levels[0].boundary.vertices.map(p=>Number(p.y)));
  assert.deepEqual(placed,local.map(n=>({id:n.id,points:n.points.split(" ").map(p=>{
   const [x,y]=p.split(",").map(Number);return `${x+Number(placement.origin_x_m)},${y+parentHeight-Number(placement.origin_y_m)-floorHeight}`;
  }).join(" ")})));
  // Compare actual SVG vertices against the Backend snapshot, not bounding boxes.
  const actualVertices=await page.locator("#zoning-svg .zone-rect").evaluateAll(nodes=>nodes.map(n=>({id:n.dataset.nodeId,points:n.getAttribute("points")})));
  assert.deepEqual(actualVertices,zoningData.spatial_snapshot.levels[2].spaces.map(n=>({id:n.node_id,points:n.polygon.vertices.map(p=>`${Number(p.x)},${parentHeight-Number(p.y)}`).join(" ")})));
  assert.equal(Number(placement.origin_x_m),zone.x/2);
  assert.equal(Number(placement.origin_y_m),zone.y/2);

  await page.screenshot({path:path.join(out,"13-child-zoning.png"),fullPage:true});
  await page.locator("#child-reserve").fill("0.25");
  assert.equal(await overlay.count(),0);
  await page.locator("#zoning-edit").click();assert.equal(await page.locator("#program-edit").evaluate(el=>el.open),true);
  await page.locator("#program-total").fill("2999");assert.equal(await page.locator("#program-zoning").isVisible(),false);
  await page.setViewportSize({width:390,height:844});
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+2));
  assert.deepEqual(errors,[]);
  const residentialSiteScopeCheck=await residentialSiteScope(browser);
  const evidence={status:'STUDIO_BROWSER_PASS',browser:browser.version(),job_id:job.id,actual_downloads:18,
   source_recovery:"PASS",bound_site_overlay:"PASS",mobile_width:"PASS",program_zoning:"PASS",matched_area_residential_scope:residentialSiteScopeCheck,decision_real_backend:"PASS",decision_synthetic_presentation:"PASS",child_parent_placement:"PASS",gateway_publication:"PASS",element_selection:"PASS",job_resume:"PASS",saved_revision_navigation:savedRevisionCheck,saved_revision_release:releasedRevisionCheck,physical_divider_edit:"PASS",room_swap:"PASS",assistant_tool_explicit_command:"PASS",assistant_tool_preview:"PASS",assistant_tool_recovery:"PASS",assistant_atomic_sequence:compoundCheck,assistant_joint_goals:jointCheck,polygon_projection:"PASS",real_brief_gateway_solver_views:'PASS',invalid_brief:'PASS',unknown_no_fake_views:'PASS',infeasible_no_fake_views:'PASS',
   backend_version_diff_view:'DEFERRED',no_implicit_sample_edit:'PASS',interactive_edit:'DEFERRED',interactive_undo:'DEFERRED',architecture_quality:'NEEDS_DESIGN_REVIEW',daylight_furniture:'UNVERIFIED',javascript_errors:errors};
  await fs.writeFile(path.join(out,'browser.json'),JSON.stringify(evidence,null,2));console.log(JSON.stringify(evidence));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});


