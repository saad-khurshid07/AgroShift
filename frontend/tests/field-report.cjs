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
 await page.goto(root+'#guide?crop=wheat&run=fb0136d8-d3d1-4f1e-8600-a5ebca42ca0a');

 const report=page.locator('.fi');
 await report.locator('.fi-fold').nth(7).waitFor();
 await report.locator('select').first().selectOption('cotton');
 await report.locator('dd').getByText('Cotton',{exact:true}).first().waitFor();
 await report.locator('select').first().selectOption('wheat');
 await report.locator('dd').getByText('Wheat',{exact:true}).first().waitFor();
 await report.locator('.fi-fold').evaluateAll(nodes=>nodes.forEach(n=>n.open=true));
 await page.evaluate(()=>document.fonts.ready);
 console.log((await report.innerText()).slice(0,860));
 await page.evaluate(()=>{window.print=()=>{window.requested=true}});
 await report.locator('.fi-tools button').first().click();
 await page.waitForFunction(()=>window.requested);
 await page.evaluate(()=>document.body.classList.add('print-field'));
 await page.emulateMedia({media:'print'});
 await page.evaluate(()=>document.fonts.ready);
 await page.pdf({path:process.env.REPORT_PDF||undefined,preferCSSPageSize:true,printBackground:true});
 await page.evaluate(()=>document.body.classList.remove('print-field'));
 await page.emulateMedia({media:'screen'});
 await report.locator('.fi-share summary').click();
 await report.locator('.fi-share>button').click();
 const link=await report.locator('input[readonly]').inputValue();
 try{
 const guest=await browser.newPage({reducedMotion:'reduce'});
 await guest.goto(link);
 await guest.locator('.fi-fold').nth(7).waitFor();
 assert(!(await guest.locator('main').innerText()).includes('31.42000'));
 await guest.addScriptTag({path:require.resolve('axe-core/axe.min.js')});
 for(const lang of ['en','ur']){
  if(lang==='ur')await guest.locator('main>.fi-tools select').first().selectOption('ur');
  await guest.locator('.fi-fold').evaluateAll(nodes=>nodes.forEach(n=>n.open=true));
  for(const width of [360,768,1440]){
   await guest.setViewportSize({width,height:850});
   await guest.evaluate(()=>document.fonts.ready);
   assert(await guest.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   console.log(lang,width,await guest.evaluate(async()=> (await axe.run({runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa']}})).violations.map(v=>v.id)));
  }
 }
 }finally{
 const revoke=report.locator('.fi-share .fi-tools button').last();
 await revoke.click();
 await report.locator('input[readonly]').waitFor({state:'hidden'});
 assert.equal((await page.request.post(root+'api/v1/shared-report',{data:{token:link.split('/').pop()}})).status(),404);
 }
 assert.deepEqual(errors,[]);
 console.log('revocation passed');
 }finally{await browser.close()}
})().catch(e=>{console.error(e.message.split('http')[0]);process.exitCode=1})
