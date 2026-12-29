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
 const run='fb0136d8-d3d1-4f1e-8600-a5ebca42ca0a';
 await page.goto(root+'#market?run='+run);
 const box=page.locator('.profit');
 const results=box.locator('.profit-item');
 const next=()=>page.waitForResponse(r=>r.url().endsWith('/estimates')&&r.request().method()==='POST');
 const payload=async p=>{const r=await p;assert.equal(r.status(),200,(await r.text()).slice(0,150));return r.json()};
 const area=box.locator('input[type=number]').first();
 await area.fill('2');
 const names=['Wheat','Cotton','Chickpea','Rice','Maize','Mungbean','Sorghum','Berseem','Mustard'];
 for(const name of names)await box.getByRole('button',{name,exact:true}).click();
 const ready=next();
 for(const group of await box.locator('fieldset').all()){
  const inputs=group.locator('input[type=number]');
  for(const [i,v] of ['100','20','1','1900','1'].entries())await inputs.nth(i).fill(v);
 }
 const original=await payload(ready);
 assert.equal(original.ranking,null);
 await results.nth(8).waitFor();
 const slide=next();
 await box.locator('[type=range]').first().press('Home');
 const zero=await payload(slide);
 assert.equal(zero.results.wheat.cases.expected.break_yield,null);
 assert.equal(zero.results.wheat.cases.expected.field,-3800);
 const reset=next();await box.locator('[type=range]').first().press('End');await payload(reset);
 const adjust=next();await box.locator('[type=range]').first().fill('0');await payload(adjust);
 const change=next();
 await box.locator('[type=checkbox]').nth(0).check();
 assert.notEqual((await payload(change)).results.wheat.factors[1],original.results.wheat.factors[1]);
 const dry=next();await box.locator('[type=checkbox]').nth(1).check(); await payload(dry);
 const selected=next();await box.locator('[type=checkbox]').last().check();
 const data=await payload(selected);
 assert.equal(data.ranking.top.length,3);
 await box.locator('.profit-rank').waitFor();
 console.log(data.climate,data.ranking.eligible);
 for(const lang of ['en','ur']){
  if(lang==='ur')await page.locator('.toolbar .language-switch select').selectOption('ur');
  for(const width of [360,768,1440]){
   await page.setViewportSize({width,height:900});
   await page.evaluate(()=>document.fonts.ready);
   assert.equal(await page.evaluate(()=>document.documentElement.dir),lang==='ur'?'rtl':'ltr');
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),lang+' '+width);
  }
 }
 await page.locator('.toolbar .language-switch select').first().selectOption('en');
 // Only the storage transport is simulated to keep the demo ledger clean.
 const fixture={...data,id:'test-only',created:new Date().toISOString()};
 await page.route('**/estimates',route=>route.fulfill({json:route.request().method()==='GET'?[fixture]:fixture}));
 await box.getByRole('button',{name:'Save estimate'}).click();
 await box.getByText('Saved',{exact:false}).first().waitFor();
 await page.goto(root+'#records');
 await page.locator('details').filter({hasText:'Field report PDF'}).first().locator('summary').first().click();
 await page.getByText('Field report PDF',{exact:true}).click();
 await page.locator('.fi-paper').getByText('Estimated profit',{exact:false}).first().waitFor({state:'attached'});
 assert.equal(await page.locator('.fi-paper article section').count(),18);
 await page.evaluate(()=>document.body.classList.add('print-field'));
 await page.emulateMedia({media:'print'});
 await page.evaluate(()=>document.fonts.ready);
 await page.pdf({path:process.env.PROFIT_PDF||undefined,preferCSSPageSize:true,printBackground:true});
 assert.deepEqual(errors,[]);
 console.log('Profit browser checks passed');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});