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
const cycle=page.locator('.guide-grid .crop-cycle');
const slider=cycle.locator('input');
const picker=page.locator('.toolbar .language-switch select');
async function setLanguage(code){
 if(await picker.inputValue()===code)return;
 const save=page.waitForResponse(r=>r.request().method()==='PATCH'&&r.url().endsWith('/auth/me'));
 await picker.selectOption(code);assert((await save).ok());
}
try{
 await page.goto(root+'#guide?crop=cotton');
 await cycle.waitFor();
 for(const [slug,month] of [['cotton',7],['rice',11],['wheat',1],['wheat',8],['alfalfa',6]]){
  await page.locator('.guide-list button').filter({hasText:new RegExp(slug,'i')}).first().click();
  await slider.press('Home');
  for(let i=1;i<month;i++)await slider.press('ArrowRight');
  await cycle.evaluate(n=>n.scrollIntoView({block:'center'}));
  if(await cycle.locator('figure img').count())await cycle.locator('figure img').evaluate(n=>n.decode());
  await page.waitForTimeout(220);
  await cycle.screenshot({path:'docs/screenshots/round3/timeline-'+slug+'-'+month+'.png'});
 }
 for(const code of ['en','ur','pa','sd','ps','skr','bal']){
  await setLanguage(code);
  for(const width of [360,768,1440]){
   await page.setViewportSize({width,height:960});
   await page.evaluate(()=>document.fonts.ready);
   await cycle.evaluate(n=>n.scrollIntoView({block:'center'}));
   await page.waitForTimeout(200);
   assert(await cycle.evaluate(el=>el.scrollWidth<=el.clientWidth+1&&document.documentElement.scrollWidth<=innerWidth+1),code+width);
   if(code!=='en')assert.match(await slider.getAttribute('aria-valuetext'),/^[\u0600-\u06ff]+,/);
   if(width===360)await cycle.screenshot({path:'docs/screenshots/round3/timeline-forage-'+code+'.png'});
  }
  console.log(code,'forage layout passed');
 }
 assert.deepEqual(errors,[]);
}finally{await setLanguage('en')}
}finally{await browser.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1});