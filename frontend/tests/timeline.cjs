const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH});
 try {
 const page=await browser.newPage({reducedMotion:'reduce',viewport:{width:1560,height:1050}});
 const root='http://127.0.0.1:5173/';
 page.setDefaultTimeout(12000);
 const errors=[]; page.on('pageerror',e=>{console.error(e.message);errors.push(e.message)});
 await page.goto(root);
 for(const key of ['Email','Password']) await page.getByLabel(key,{exact:true}).fill(process.env['DEMO_'+key.toUpperCase()]);
 await page.getByRole('button',{name:'Sign in',exact:true}).click();
 await page.getByLabel('Farm',{exact:true}).selectOption({label:'NASA verification'});
 await page.getByLabel('Field',{exact:true}).selectOption({label:'Faisalabad'});
 await page.getByRole('heading',{name:'Faisalabad',exact:true}).waitFor();
const dir='docs/screenshots/round3/timeline-';
const catalog=JSON.parse(require('fs').readFileSync('data/seeds/v1/crops.json','utf8'));
const box=page.locator('.crop-cycle').first();
const range=box.locator('input[type=range]');
const stage=box.locator('h3');
const picture=box.locator('figure img');
const picker=page.locator('.toolbar .language-switch select');
const select=async code=>{
 if(await picker.inputValue()===code)return;
 const patch=page.waitForResponse(r=>r.request().method()==='PATCH'&&r.url().endsWith('/auth/me'));
 await picker.selectOption(code);assert((await patch).ok());
};
const decoded=async()=>{
 await picture.scrollIntoViewIfNeeded();
 await picture.evaluate(im=>im.decode());
 assert(await picture.evaluate(im=>im.loading==='lazy'&&im.alt.length>4&&im.naturalWidth>0));
};
const shot=async (where,lang,width)=>{
 await page.setViewportSize({width,height:width===360?900:1050});
 await box.evaluate(el=>el.scrollIntoView({block:'center'}));
 await page.evaluate(()=>document.fonts.ready);
 await decoded();
 await page.waitForTimeout(300);
 assert(await box.evaluate(el=>el.scrollWidth<=el.clientWidth+1&&document.documentElement.scrollWidth<=innerWidth+1),where+lang+width);
 await box.screenshot({path:dir+where+'-'+lang+'-'+width+'.png'});
};
await page.route('https://tile.openstreetmap.org/**',r=>r.fulfill({status:204}));
await page.addScriptTag({path:require.resolve('axe-core/axe.min.js')});
try{
 for(const where of ['planner','guide']){
  await page.goto(root+(where==='planner'?'#planner?run=fb0136d8-d3d1-4f1e-8600-a5ebca42ca0a':'#guide?crop=wheat'));
  if(where==='planner')await page.locator('.fi-brief select').selectOption('wheat');
  await page.locator('[data-route="'+where+'"] .crop-cycle input').waitFor();
  await page.waitForFunction(()=>document.querySelector('.crop-cycle input')?.value==='11');
  assert.equal(await range.inputValue(),'11');
  await box.locator('.cycle-controls button').last().click();
  assert.equal(await range.inputValue(),'12');
  await box.locator('.cycle-controls button').last().click();
  assert.equal(await range.inputValue(),'1');
  await range.press('End');assert.equal(await range.inputValue(),'12');
  await range.press('Home');assert.equal(await range.inputValue(),'1');
  await range.press('ArrowRight');await range.press('ArrowRight');
  assert.match(await range.getAttribute('aria-valuetext'),/March, Rabi, Grain fill/);
  await range.press('ArrowRight');assert.equal(await stage.innerText(),'Harvest');
  await range.press('ArrowRight');assert.equal(await picture.count(),0);
  await range.press('ArrowLeft');await range.press('ArrowLeft');
  for(const code of ['en','ur']){
   await select(code);
   if(code==='ur'){
    await range.press('ArrowLeft');assert.equal(await range.inputValue(),'4');
    await range.press('ArrowRight');assert.match(await range.getAttribute('aria-valuetext'),/ربیع/);
   }
   for(const width of [360,768,1440])await shot(where,code,width);
   const errors=await box.evaluate(async el=>(await axe.run(el,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']}})).violations.map(v=>[v.id,v.nodes[0].failureSummary]));
   assert.deepEqual(errors,[]);
   console.log(where,code,'layout and axe passed');
  }
  await select('en');
 }
 for(const crop of catalog){
  await page.locator('.guide-list button').filter({hasText:new RegExp(crop.slug,'i')}).first().click();
  await page.waitForFunction(slug=>document.querySelector('.cycle-meta strong')?.textContent.toLowerCase()===slug,crop.slug);
  assert.equal(await range.inputValue(),String(crop.sow_month));
  const thumbs=box.locator('.cycle-strip button');
  for(let i=0;i<await thumbs.count();i++){
   await thumbs.nth(i).click();await decoded();
   assert((await picture.getAttribute('src')).includes('crop_'+crop.slug+'_'+i+'-840'));
  }
  console.log(crop.slug,await thumbs.count());
 }
 await page.goto(root+'#planner?builder=1');
 await page.getByLabel('Current crop 1',{exact:true}).selectOption('rice');
 await decoded();
 assert.equal(await range.inputValue(),'7');
 assert.deepEqual(errors,[]);
}finally{await select('en')}
}finally{await browser.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1});