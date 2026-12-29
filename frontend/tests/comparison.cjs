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
const picker=page.locator('.toolbar .language-switch select');
const select=async code=>{
 if(await picker.inputValue()===code)return;
 const patch=page.waitForResponse(r=>r.request().method()==='PATCH'&&r.url().endsWith('/auth/me'));
 await picker.selectOption(code);assert((await patch).ok());
};
try {
 await page.goto(root+'#planner?run=fb0136d8-d3d1-4f1e-8600-a5ebca42ca0a');
 const box=page.locator('.cmp');
 const verdict=box.locator('.cmp-verdict');
 const dir='docs/screenshots/round3/comparison-';
 await verdict.waitFor();
 await page.addScriptTag({path:require.resolve('axe-core/axe.min.js')});
 const shot=async(name,width)=>{
   await page.setViewportSize({width,height:1040});
   await page.evaluate(()=>document.fonts.ready);
   await box.scrollIntoViewIfNeeded();
   await page.waitForTimeout(260);
   assert(await box.evaluate(el=>el.scrollWidth<=el.clientWidth+1 && document.documentElement.scrollWidth<=innerWidth+1),name);
   await box.screenshot({path:dir+name+'.png',animations:'disabled'});
 };
 assert.equal(await box.locator('.cmp-row').count(),18);
 assert((await verdict.innerText()).includes('Regional soil'));
 await shot('default',1440);
 await verdict.locator('button').click();
 await box.locator('.cmp-winner').waitFor();
 assert.match(await verdict.innerText(),/Water-saving[\s\S]*1\.92/);
 assert.equal(await box.locator('.cmp-winner').count(),1);
 for(const lang of ['en','ur','pa','sd','ps','skr','bal']){
   await select(lang);
   await page.waitForFunction(l=>document.documentElement.lang.startsWith(l),lang);
   assert.equal((await verdict.locator('h3').innerText()).includes('Best choice'),lang==='en');
   for(const width of [1440,768,360])await shot(lang+'-'+width,width);
   if(lang==='ur'){
     await verdict.screenshot({path:dir+'ur-verdict.png'});
   }
   if(['en','ur'].includes(lang)){
     const issues=await page.evaluate(async()=> (await axe.run(document.querySelector('.cmp'),{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa']}})).violations.map(i=>[i.id,i.nodes[0].failureSummary]));
     console.log(lang,issues);
     if(issues.length)errors.push(lang);
   }
 }
 await select('en');
 await verdict.locator('button').click();
 await box.locator('.cmp-winner').filter({hasText:'Soil-building'}).waitFor();
 await shot('switch',1440);
 await box.locator('.cmp-winner summary').click();
 assert.match(await box.locator('.cmp-winner details').innerText(),/KNN.*20[0-9][0-9]/);
 await box.locator('.cmp-winner').screenshot({path:dir+'evidence.png'});
 await box.locator('[data-axis=erosion]').press('Home');
 await verdict.getByText('Choose a positive weight').waitFor();
 await box.locator('.cmp-head button').click();
 await verdict.getByText('Missing scores with positive weights').waitFor();
 assert.deepEqual(errors,[]);
 console.log('comparison passed');
}finally{await select('en')}
}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
