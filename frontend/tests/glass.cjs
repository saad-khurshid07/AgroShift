const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH});
 try {
 const page=await browser.newPage({reducedMotion:'reduce',viewport:{width:1560,height:1050}});
 const root='http://127.0.0.1:5173/';
 page.setDefaultTimeout(12000);
 page.on('pageerror',e=>console.error(e.message));
 await page.goto(root);
 for(const key of ['Email','Password']) await page.getByLabel(key,{exact:true}).fill(process.env['DEMO_'+key.toUpperCase()]);
 await page.getByRole('button',{name:'Sign in',exact:true}).click();
 await page.getByLabel('Farm',{exact:true}).selectOption({label:'NASA verification'});
 await page.getByLabel('Field',{exact:true}).selectOption({label:'Faisalabad'});
 await page.getByRole('heading',{name:'Faisalabad',exact:true}).waitFor();
 const payload=page.waitForResponse(r=>r.url().endsWith('/rotation-runs/fb0136d8-d3d1-4f1e-8600-a5ebca42ca0a') && r.ok());
 await page.goto(root+'#planner?run=fb0136d8-d3d1-4f1e-8600-a5ebca42ca0a');
 await page.locator('.rotation-card').nth(2).waitFor();
 const ledger=page.locator('.ledger');
 const scores=(await (await payload).json()).results.variants.map(v=>v.score);
 assert.equal(scores.length,3);
 await page.addScriptTag({path:require.resolve('axe-core/axe.min.js')});
 const issues=[];
 for(const lang of ['en','ur']){
 if(lang==='ur') await page.locator('.toolbar .language-switch select').selectOption('ur');
 await page.waitForFunction(l=>document.documentElement.lang===l,lang);
 for(const width of [1560,360,768,1920]){
 await page.setViewportSize({width,height:1050});
 await ledger.scrollIntoViewIfNeeded();
 await page.evaluate(()=>document.fonts.ready);
 await page.waitForTimeout(200);
 assert(await ledger.locator('.fi-brief').evaluate(n=>parseFloat(getComputedStyle(n).paddingInlineStart)>=16));
 const data=await ledger.evaluate(async el=>({
   overflow:el.scrollWidth-el.clientWidth,
   page:document.documentElement.scrollWidth-innerWidth,
   layers:document.querySelectorAll('[data-live]').length,
   scores:[...el.querySelectorAll('.metric[dir]')].map(n=>n.innerText),
   axe:(await axe.run(el,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa']}})).violations.map(v=>[v.id,v.nodes[0].failureSummary])
 }));
 if(width===1560){
 const row=ledger.locator('.selected-card');
 await row.hover();
 assert.equal(await row.evaluate(el=>el.style.getPropertyValue('--light')),'');
 await page.mouse.move(0,0);
 console.log(lang,data);
 await ledger.screenshot({path:'docs/screenshots/round3/glass/after/comparison-'+lang+'.png',animations:'disabled'});
 }
 if(data.overflow>1||data.page>1||data.layers>2||data.axe.length||data.scores.length!==3||scores.some((s,i)=>s!=null&&!data.scores[i].includes(new Intl.NumberFormat(lang,{numberingSystem:'latn',maximumFractionDigits:2}).format(s))))issues.push([lang,width,data]);
 }
 }
 await page.locator('.toolbar .language-switch select').selectOption('en');
 await page.waitForTimeout(250);
 assert.deepEqual(issues,[]);
 const row=ledger.locator('.rotation-card').first();
 await page.emulateMedia({reducedMotion:'no-preference'});
 await row.hover();
 assert(await row.evaluate(el=>el.style.getPropertyValue('--light')));
 assert.equal(await row.evaluate(el=>getComputedStyle(el,'::after').animationName),'sweep');
 await row.locator('button').first().click();
 await row.locator('button[aria-pressed=true]').waitFor();
 await page.mouse.move(0,0);
 await page.emulateMedia({reducedMotion:'reduce'});
 const session=await page.context().newCDPSession(page);
 await session.send('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-transparency',value:'reduce'}]});
 assert(await ledger.evaluate(el=>[...el.querySelectorAll('.liquid')].every(n=>getComputedStyle(n).backdropFilter==='none')));
 assert.deepEqual(await ledger.evaluate(async el=>(await axe.run(el,{runOnly:{type:'rule',values:['color-contrast']}})).violations.map(v=>v.nodes[0].failureSummary)),[]);
 console.log('Pointer, sweep, selection and opaque fallback passed');
 } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
