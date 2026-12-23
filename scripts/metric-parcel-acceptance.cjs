const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const path=require('node:path');
const {chromium}=require(process.env.PLAYWRIGHT_PATH);
const base=process.env.PLAN_STUDIO_URL||'http://127.0.0.1:8767';
const out=process.env.STUDIO_EVIDENCE||'studio-evidence';
(async()=>{
 const browser=await chromium.launch(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH,headless:true,args:['--no-sandbox']}:{channel:'chrome',headless:true,args:['--no-sandbox']});
 try{
  const page=await browser.newPage({viewport:{width:1366,height:768}}),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.goto(base+'/plan/');
  const points=[[100123,200456],[110123,200456],[110123,208456],[108123,209456],[102123,209456],[100123,208456]];
  const raw=['0','SECTION','2','HEADER','9','$ACADVER','1','AC1015','9','$INSUNITS','70','4','0','ENDSEC','0','SECTION','2','ENTITIES','0','LWPOLYLINE','100','AcDbEntity','8','SITE','100','AcDbPolyline','90',String(points.length),'70','1',...points.flatMap(([x,y])=>['10',String(x),'20',String(y)]),'0','ENDSEC','0','EOF',''].join('\n');
  await page.evaluate(()=>document.addEventListener('studio-input',e=>{window.parcelReport=e.detail},{once:true}));
  await page.locator('#file').setInputFiles({name:'chamfered-mm.dxf',mimeType:'application/octet-stream',buffer:Buffer.from(raw)});
  await page.locator('#apply-input').waitFor({state:'visible',timeout:30000});
  const report=await page.evaluate(()=>window.parcelReport);
  assert.equal(report.evidence.site_scale_witness.scope,'INTERIOR_RECTANGLE_ONLY');
  assert.deepEqual([Number(report.site_candidate.width_m),Number(report.site_candidate.length_m)],[10,8]);
  assert.equal(Number(report.evidence.site_scale_witness.parcel_area_m2),88);
  await page.locator('#preview[data-grid-pitch]').waitFor({state:'visible'});
  await fs.mkdir(out,{recursive:true});
  await page.screenshot({path:path.join(out,'parcel-grid.png'),fullPage:true});
  const pitch=Number(await page.locator('#preview').getAttribute('data-grid-pitch'));
  const bottom=await page.locator('#preview line').first().evaluate(e=>Math.hypot(
   Number(e.getAttribute('x2'))-Number(e.getAttribute('x1')),
   Number(e.getAttribute('y2'))-Number(e.getAttribute('y1'))));
  assert.ok(Math.abs(bottom/pitch-10)<1e-6,`10m CAD edge must span 10 grid cells; measured ${bottom/pitch} (edge ${bottom}, pitch ${pitch})`);
  const aligned=await page.evaluate(()=>{
   const pattern=document.querySelector('#metric-source'),rect=document.querySelector('#source-envelope');
   const p=Number(pattern.getAttribute('width'));
   const dx=(Number(rect.getAttribute('x'))-Number(pattern.getAttribute('x')))/p;
   const dy=(Number(rect.getAttribute('y'))+Number(rect.getAttribute('height'))-Number(pattern.getAttribute('y')))/p;
   return Math.max(Math.abs(dx-Math.round(dx)),Math.abs(dy-Math.round(dy)));
  });
  assert.ok(aligned<1e-6,'source grid origin is the design envelope origin');
  await page.locator('#metric-grid').selectOption('0.01');
  assert.ok(Math.abs(Number(await page.locator('#preview').getAttribute('data-grid-pitch'))/pitch-.01)<1e-8);
  await page.locator('#zoom-in').click();
  assert.equal(Number(await page.locator('#preview').getAttribute('data-grid-pitch')),pitch*.01);
  await page.locator('#metric-grid').selectOption('1');await page.locator('#zoom-fit').click();
  await page.locator('#apply-input').click();
  assert.equal(Number(await page.locator('#entry').inputValue()),5);
  await page.locator('#entry').fill('0.6');
  assert.equal(await page.locator('#generate').isDisabled(),true);
  assert.equal(await page.locator('#design-gate').isVisible(),true);
  await page.locator('#entry').fill('5.5');
  await page.locator('#generate:not([disabled])').waitFor();
  await fs.mkdir(out,{recursive:true});await page.screenshot({path:path.join(out,'parcel-before.png'),fullPage:true});
  await page.locator('#generate').click();
  await page.locator('#simple-job-state').filter({hasText:'طرح آماده است'}).waitFor({timeout:60000});
  await page.locator('#source-plan-image').waitFor({state:'attached'});
  assert.equal(await page.locator('#view-source').getAttribute('aria-pressed'),'true');
  assert.equal(await page.locator('#preview [data-metric-grid="source"]').count(),2);
  const pos=await page.locator('#source-plan-image').evaluate(e=>({x:Number(e.getAttribute('x')),y:Number(e.getAttribute('y')),w:Number(e.getAttribute('width')),h:Number(e.getAttribute('height'))}));
  const env=await page.locator('#source-envelope').evaluate(e=>({x:Number(e.getAttribute('x')),y:Number(e.getAttribute('y')),w:Number(e.getAttribute('width')),h:Number(e.getAttribute('height'))}));
  assert.ok(Math.abs(pos.x+.7*pitch-env.x)<1e-6&&Math.abs(pos.y+.8*pitch-env.y)<1e-6&&Math.abs(pos.w-1.4*pitch-env.w)<1e-6&&Math.abs(pos.h-2.1*pitch-env.h)<1e-6);
  await page.screenshot({path:path.join(out,'parcel-overlay.png'),fullPage:true});
  await page.locator('#view-plan').click();await page.locator('#focused-image').waitFor({state:'visible'});
  assert.equal(await page.locator('#plan-grid').getAttribute('data-grid-pitch'),'1');
  // Regression: a declared inch drawing can be measured in metres even
  // when neither source dimension is a multiple of the solver grid.
  const rect=[[0,0],[49.59509,0],[49.59509,19.14714],[0,19.14714]];
  const offGrid=raw.slice(0,raw.indexOf('90\n6\n70')).replace('$INSUNITS\n70\n4','$INSUNITS\n70\n1')+
   ['90','4','70','1',...rect.flatMap(([x,y])=>['10',String(x),'20',String(y)]),'0','ENDSEC','0','EOF',''].join('\n');
  await page.locator('#file').setInputFiles({name:'decimal.dxf',mimeType:'application/octet-stream',buffer:Buffer.from(offGrid)});
  const metre=page.locator('#site-unit button[data-unit="6"]');
  await metre.waitFor({state:'visible'});
  assert.equal(await page.locator('#site-unit button:disabled').count(),0);
  assert.equal(await page.locator('#source-plan-image').count(),0);
  assert.equal(await page.locator('#generate').isDisabled(),true);
  await metre.click();
  await page.locator('#apply-input').click();
  assert.equal(await page.locator('#width').inputValue(),'20');
  assert.equal(await page.locator('#length').inputValue(),'19.1');
  assert.equal(Number(await page.locator('#entry').inputValue()),10);
  assert.equal(await page.locator('#entry-marker').count(),1);
  await page.locator('#generate').click();
  await page.locator('#simple-job-state').filter({hasText:'طرح آماده است'}).waitFor({timeout:60000});
  await page.locator('#source-plan-image').waitFor({state:'attached'});
  await page.screenshot({path:path.join(out,'decimal-site.png'),fullPage:true});
  await page.locator('#unit-summary').click();
  await page.locator('#site-unit button[data-unit="4"]').click();
  await page.locator('#site-unit button[data-unit="4"][aria-pressed=true]').waitFor();
  assert.equal(await page.locator('#source-plan-image').count(),0);
  assert.equal(await page.locator('#generate').isDisabled(),true);
  assert.equal(await page.locator('#apply-input').isVisible(),false);
  assert.equal(await page.locator('#simple-job-state').innerText(),'');
  assert.deepEqual(errors,[]);
  console.log('METRIC_PARCEL_PASS');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exit(1)});
