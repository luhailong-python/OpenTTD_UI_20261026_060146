/* Check only the local art-review route; never write production art or approvals. */
const {chromium}=require('C:/Users/luyua/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const {pathToFileURL,fileURLToPath}=require('url');
const root=path.resolve(__dirname,'..');
const sha=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
(async()=>{
  const checks=[],pageErrors=[],failedRequests=[];
  const check=(name,passed,detail)=>checks.push({name,passed:!!passed,...(detail===undefined?{}:{detail})});
  const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',args:['--no-first-run']});
  const page=await browser.newPage({viewport:{width:1920,height:1080}});
  page.on('pageerror',e=>pageErrors.push(e.message));
  page.on('requestfailed',r=>failedRequests.push(r.url()));
  const entry='previews/art-review/index.html';
  await page.goto(pathToFileURL(path.join(root,entry)).href,{waitUntil:'networkidle'});
  check('formal review title',await page.title()==='云途万里 · 整款美术审阅');
  check('user art approval explicitly pending',await page.locator('[data-user-approval="pending"]').textContent()==='用户审美待确认');
  check('three short review sections',await page.locator('#overall,#view,#states').count()===3);
  check('all three navigation anchors present',await page.locator('nav a[href="#overall"],nav a[href="#view"],nav a[href="#states"]').count()===3);
  check('ten existing review plates',await page.locator('figure.plate').count()===10);
  const links=await page.locator('a[href]').evaluateAll(es=>es.map(e=>e.href));
  const missing=[];const deferred=[];
  for(const value of links){
    const u=new URL(value);if(u.protocol!=='file:'){missing.push(value);continue;}
    const p=fileURLToPath(u);
    if(!fs.existsSync(p)){
      // This record is produced after the actual visual/browser review finishes.
      if(p===path.join(root,'records/current-art-review.json'))deferred.push('records/current-art-review.json');
      else missing.push(p);
    }
  }
  check('local image and handoff links exist',missing.length===0,{missing,deferredSelfOutput:[...new Set(deferred)]});
  check('actual reference report linked',await page.locator('a[href="../../docs/IMAGE_REFERENCE_REVIEW.md"]').count()===1);
  check('full interface and world galleries linked',await page.locator('a[href="../../index.html"]').count()>0&&await page.locator('a[href="../world/index.html"]').count()===1);
  check('eight installed industry clips linked',await page.locator('a[href="../world/industry-assembly/index.html"]').count()===1);
  const body=await page.locator('body').innerText();
  check('release and master-library follow-up held for confirmation',body.includes('确认后再统一核对整款正式发布和母库引用'));
  check('offline scope and no new formal images disclosed',body.includes('没有新生成或修改正式图片')&&body.includes('未进行Unity装配'));
  await page.locator('details').evaluateAll(es=>es.forEach(e=>e.open=true));
  await page.locator('img').evaluateAll(es=>es.forEach(e=>{e.loading='eager';}));
  await page.waitForFunction(()=>[...document.images].every(e=>e.complete&&e.naturalWidth>0));
  const images=await page.locator('img').evaluateAll(es=>es.map(e=>({source:e.getAttribute('src'),width:e.naturalWidth,height:e.naturalHeight})));
  check('all actual preview images decode',images.length===11&&images.every(i=>i.width>0&&i.height>0),images);
  check('desktop viewport fits',await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  const moving=page.locator('img[src="../../previews/world/industry-assembly/pumpjack-beam.gif"]');
  await moving.scrollIntoViewIfNeeded();
  const motionHashes=[];
  for(const phase of ['a','b','c']){
    const bytes=await moving.screenshot({path:path.join(root,'records/art-review-pumpjack-'+phase+'.png')});
    motionHashes.push(crypto.createHash('sha256').update(bytes).digest('hex'));
    await page.waitForTimeout(260);
  }
  check('installed industry sample actually animates in browser',new Set(motionHashes).size>1,{observedFrames:3,distinctRenders:new Set(motionHashes).size});
  await page.locator('nav a[href="#view"]').click();
  check('review navigation works',new URL(page.url()).hash==='#view');
  await page.locator('details').evaluateAll(es=>es.forEach(e=>e.open=false));
  await page.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}));
  await page.screenshot({path:path.join(root,'records/art-review-desktop.png')});
  await page.setViewportSize({width:390,height:844});
  await page.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}));
  await page.screenshot({path:path.join(root,'records/art-review-mobile.png')});
  check('mobile viewport fits',await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  check('mobile review navigation visible',await page.locator('nav').isVisible());
  await browser.close();
  const inputFiles=[entry,'tools/build_art_review.py','docs/USER_ART_REVIEW.md','docs/IMAGE_REFERENCE_REVIEW.md','docs/IMAGE_REFERENCE_REVIEW.json','records/art-review-page-inputs.json'];
  const report={schema:'cloud-route.art-review-browser.v1',checkedAt:new Date().toISOString(),scope:'Existing-art local review page. No Unity or user-approval validation.',checks,pageErrors,failedRequests,
    inputSnapshots:inputFiles.map(file=>({file,sha256:sha(path.join(root,file))})),
    screenshots:['records/art-review-desktop.png','records/art-review-mobile.png','records/art-review-pumpjack-a.png','records/art-review-pumpjack-b.png','records/art-review-pumpjack-c.png'].map(file=>({file,sha256:sha(path.join(root,file))})),
    passed:checks.every(c=>c.passed)&&pageErrors.length===0&&failedRequests.length===0};
  fs.writeFileSync(path.join(root,'records/art-review-browser-validation.json'),JSON.stringify(report,null,2)+'\n');
  console.log(JSON.stringify({passed:report.passed,checks:checks.length,failures:checks.filter(c=>!c.passed),pageErrors,failedRequests}));
  if(!report.passed)process.exitCode=1;
})().catch(e=>{console.error(e);process.exitCode=1;});
