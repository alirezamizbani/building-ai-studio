const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const path = require("node:path");
const { chromium } = require(process.env.PLAYWRIGHT_PATH);
const base = process.env.PLAN_STUDIO_URL || "http://127.0.0.1:8766";
const out = process.env.STUDIO_EVIDENCE || "studio-evidence";
(async()=>{
 const browser=await chromium.launch(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH,headless:true,args:["--no-sandbox"]}:{channel:"chrome",headless:true,args:["--no-sandbox"]});
 try {
  const page=await browser.newPage({viewport:{width:1366,height:768}});
  const errors=[];page.on("pageerror",e=>errors.push(e.message));
  await page.goto(base+"/plan/");
  await page.locator("#generate:not([disabled])").waitFor();
  assert.equal(await page.locator("#engineering-inspector").isVisible(),false);
  assert.equal(await page.locator("#design-controls").isVisible(),false);
  const raw=["0","SECTION","2","HEADER","9","$ACADVER","1","AC1015","9","$INSUNITS","70","1","0","ENDSEC","0","SECTION","2","ENTITIES","0","LWPOLYLINE","100","AcDbEntity","8","SITE","100","AcDbPolyline","90","4","70","1","10","0","20","0","10","10","20","0","10","10","20","8","10","0","20","8","0","ENDSEC","0","EOF",""].join("\n");
  const file=process.env.STUDIO_TEST_DWG;
  // Observe the report the real app consumes rather than asking Chrome's
  // DevTools network cache to retain a potentially large DWG response body.
  await page.evaluate(()=>document.addEventListener("studio-input",event=>{
   window.__studioAcceptanceReport=event.detail;
  },{once:true}));
  const response=page.waitForResponse(r=>r.url()===base+"/plan/inputs");
  await page.locator("#file").setInputFiles(file||{name:"land.dxf",mimeType:"application/octet-stream",buffer:Buffer.from(raw)});
  assert.equal(await page.locator("#generate").isDisabled(),true);
  const http=await response;assert.equal(http.status(),200);
  await page.waitForFunction(()=>Boolean(window.__studioAcceptanceReport));
  let report=await page.evaluate(()=>window.__studioAcceptanceReport);
  assert.equal(report.site_candidate,null);
  assert.equal(report.evidence.drawing_units.insunits_code,1);
  assert.equal(await page.locator("#generate").isDisabled(),true);
  assert.equal(await page.locator('#site-unit button[data-unit="6"]').isEnabled(),true);
  await page.evaluate(()=>document.addEventListener("studio-input",event=>{
   window.__studioAcceptanceReport=event.detail;
  },{once:true}));
  const scaled=page.waitForResponse(r=>r.url()===base+"/plan/inputs"&&r.request().headers()["x-site-units"]==="6");
  await page.locator('#site-unit button[data-unit="6"]').click();
  assert.equal((await scaled).status(),200);
  await page.waitForFunction(()=>Boolean(window.__studioAcceptanceReport.site_candidate?.site_ref));
  report=await page.evaluate(()=>window.__studioAcceptanceReport);
  assert.equal(report.evidence.site_scale_witness.declared_insunits,1);
  assert.equal(report.evidence.site_scale_witness.insunits,6);
  assert.equal(report.evidence.site_scale_witness.unit_basis,"USER_CONFIRMED");
  const bytes=file?await fs.readFile(file):Buffer.from(raw);
  assert.equal(report.source.sha256,require("node:crypto").createHash("sha256").update(bytes).digest("hex"));
  assert.equal(report.source.extension,file?".dwg":".dxf");
  assert.ok(report.site_candidate.site_ref);
  assert.deepEqual([Number(report.site_candidate.width_m),Number(report.site_candidate.length_m)],[10,8]);
  // Horizontal/vertical SVG lines can have zero bounding-box height/width,
  // so Playwright does not classify each line as visible. Assert the visible
  // SVG and geometry/stroke of all four actual rendered edges instead.
  await page.locator("#preview").waitFor({state:"visible"});
  assert.equal(await page.locator("#preview line").count(),4);
  const edges=await page.locator("#preview line").evaluateAll(lines=>lines.map(line=>{
   const style=getComputedStyle(line);
   return {length:line.getTotalLength(),stroke:style.stroke,width:parseFloat(style.strokeWidth),visibility:style.visibility};
  }));
  assert.ok(edges.every(e=>e.length>0&&e.stroke!=="none"&&e.width>0&&e.visibility==="visible"));
  const extent=await page.locator("#preview").evaluate(svg=>{const box=svg.getBBox();return [box.width,box.height];});
  assert.ok(extent.every(n=>n>0));
  assert.equal(await page.locator("#input-review-details").evaluate(el=>el.open),false);
  assert.equal(await page.locator("#design-controls").isVisible(),false);
  await page.locator("#apply-input").click();
  assert.equal(await page.locator("#entry").isVisible(),true);
  assert.equal(Number(await page.locator("#entry").inputValue()),5);
  await page.locator("#entry").fill("0.6");
  assert.equal(await page.locator("#generate").isDisabled(),true);
  assert.match(await page.locator("#design-gate").innerText(),/0\.7/);
  await page.locator("#center-entry").click();
  assert.equal(Number(await page.locator("#entry").inputValue()),5);
  await page.locator("#entry-marker").waitFor({state:"attached"});
  await page.locator("#generate:not([disabled])").waitFor();
  const placement=await page.locator("#drawing-surface").evaluate(el=>{
   const box=el.getBoundingClientRect();
   return {top:box.top+window.scrollY,height:box.height,vh:innerHeight};
  });
  assert.ok(placement.top<placement.vh*.60,"Map must start in first laptop viewport");
  assert.ok(placement.height>=280,"Map must retain substantial drawing space");
  await fs.mkdir(out,{recursive:true});
  await page.screenshot({path:path.join(out,file?"simple-dwg.png":"simple-dxf.png"),fullPage:true});
  const run=page.waitForResponse(r=>r.url()===base+"/plan/jobs"&&r.request().method()==="POST");
  const poll=page.waitForResponse(r=>r.url().startsWith(base+"/plan/jobs/")&&/\/plan\/jobs\/[a-f0-9]{32}$/.test(r.url())&&r.request().method()==="GET");
  await page.locator("#generate").click();
  const started=await run;assert.equal(started.status(),202);
  const jobURL=(await poll).url();
  await page.locator("#simple-job-state").filter({hasText:"طرح آماده است"}).waitFor({timeout:60000});
  const job=await page.request.get(jobURL);
  const result=await job.json();
  assert.equal(result.site_binding.source_sha256,report.source.sha256);
  assert.equal(result.publication.status,"PASS");
  assert.equal(result.site_scale_witness.unit_basis,"USER_CONFIRMED");
  await page.locator("#focused-image").waitFor();
  await page.locator("#site-overlay").waitFor({state:"visible"});
  assert.equal(await page.locator("#site-overlay-rect").getAttribute("width"),"10");
  assert.equal(await page.locator("#site-overlay-rect").getAttribute("height"),"8");
  await page.locator("#workspace-view").click();
  assert.equal(await page.locator("#engineering-inspector").isVisible(),true);
  assert.equal(await page.locator("#design-controls").isVisible(),true);
  await page.locator("#workspace-view").click();
  await page.setViewportSize({width:390,height:844});
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+2));
  assert.deepEqual(errors,[]);
  console.log("SIMPLE_SITE_PASS");
 }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exit(1);});
