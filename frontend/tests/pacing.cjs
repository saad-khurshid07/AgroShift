const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH});
 try {
 const page=await browser.newPage({reducedMotion:'no-preference',isMobile:true,hasTouch:true,viewport:{width:390,height:844}});
 const root='http://127.0.0.1:5173/';
 page.setDefaultTimeout(12000);
 page.on('pageerror',e=>console.error(e.message));
 await page.goto(root);
 for(const key of ['Email','Password']) await page.getByLabel(key,{exact:true}).fill(process.env['DEMO_'+key.toUpperCase()]);
 await page.getByRole('button',{name:'Sign in',exact:true}).click();
 await page.getByLabel('Farm',{exact:true}).selectOption({label:'NASA verification'});
 await page.getByLabel('Field',{exact:true}).selectOption({label:'Faisalabad'});
 await page.getByRole('heading',{name:'Faisalabad',exact:true}).waitFor();
 await page.goto(root+'#planner?run=fb0136d8-d3d1-4f1e-8600-a5ebca42ca0a');
 await page.locator('.rotation-card').nth(2).waitFor();
const row=page.locator('.rotation-card').first();
 await row.scrollIntoViewIfNeeded();
 await page.waitForTimeout(850);
 const session=await page.context().newCDPSession(page);
 await session.send('Emulation.setCPUThrottlingRate',{rate:4});
 console.log(await page.evaluate(async()=>{
 const data=[]; let start=performance.now(),prev=start;
 document.querySelector('.rotation-card button').click();
 await new Promise(resolve=>requestAnimationFrame(function tick(now){
 if(now>prev)data.push(now-prev); prev=now;
 if(now-start<1100)requestAnimationFrame(tick);else resolve();
 }));
 data.sort((a,b)=>a-b);
 return {fps:1000*data.length/(prev-start),median:data[Math.floor(data.length/2)],p95:data[Math.floor(.95*data.length)]};
 }));
 await session.send('Emulation.setCPUThrottlingRate',{rate:1});
 await page.locator('details.algorithm>summary').last().click();
 await page.locator('.chart-frame').last().scrollIntoViewIfNeeded();
 await page.locator('.recharts-line-curve').first().waitFor({state:'attached'});
 await page.waitForTimeout(750);
 const curve=page.locator('.recharts-line-curve').first();
 assert(await curve.evaluate(n=>n.getTotalLength()>0 && !n.getAttribute('stroke-dasharray')));
 console.log('Chart drawn');
 } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
