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
 const menu=page.locator('.drawer-toggle'),modal=page.locator('.route-menu'),links=modal.locator('nav a');
 const close=modal.locator('.drawer-close');
 const shot=async name=>page.screenshot({path:'docs/screenshots/round3/menu-'+name+'.png'});
 const waitClosed=async()=>{
   await modal.waitFor({state:'hidden'});
   assert.equal(await menu.getAttribute('aria-expanded'),'false');
   assert(await menu.evaluate(n=>n===document.activeElement),'restore focus');
 };
 const state=()=>links.evaluateAll(ns=>ns.map(n=>{
   const s=getComputedStyle(n);
   return [+s.opacity,Math.round(new DOMMatrix(s.transform).m41),n.getBoundingClientRect().height]
 }));
 const sample=async reverse=>page.evaluate(reverse=>{
   const start=performance.now(),nodes=Array.from(document.querySelectorAll('.drawer-panel nav a'));
   const times=nodes.map(()=>null);
   function tick(){
     nodes.forEach((n,i)=>{
       const alpha=Number(getComputedStyle(n).opacity);
       if(times[i]===null&&(reverse?alpha<.98:alpha>.02))times[i]=Math.round(performance.now()-start);
     });
     if(times.includes(null)&&performance.now()-start<2600)requestAnimationFrame(tick);
   }
   window.times=times;tick();
 },reverse);
 const order=async reverse=>{
   const times=await page.evaluate(()=>window.times);
   console.log(reverse?'exit':'entry',times);
   if(reverse)times.reverse();
   assert(times.every((n,i)=>n!=null&&(!i||n>times[i-1])),'stagger order');
   assert(Math.abs((times[12]-times[0])/12-120)<20);
 };
 const locale=async i=>{
   await page.locator('.toolbar .language-switch select').selectOption(i ? 'ur':'en');
   await page.waitForFunction(i=>document.documentElement.dir===(i?'rtl':'ltr'),i);
 };
 await page.emulateMedia({reducedMotion:'no-preference'});
 await page.goto(root+'#guide');
 await page.locator('.guide-grid').waitFor();
 await page.evaluate(()=>document.fonts.ready);
 await page.addScriptTag({path:require.resolve('axe-core/axe.min.js')});
 for(const [width,height,rtl] of [[1440,1050,0],[360,800,1]]){
   await page.setViewportSize({width,height});await locale(rtl);
   const name=(rtl?'ur-':'en-')+width;
   await page.waitForTimeout(400);
   assert.equal(await links.count(),0);
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   await shot('closed-'+name);
   const before=await menu.boundingBox();
   await menu.focus();await page.keyboard.press('Enter');
   await close.waitFor();await sample(false);
   await page.waitForTimeout(260);
   const mid=await state();
   assert.equal(mid.length,13);
   assert(mid[0][0]>mid[12][0]);
   assert.equal(mid[12][1],rtl?50:-50);
   assert.equal(await menu.getAttribute('aria-expanded'),'true');
   assert.equal(await modal.locator('nav a[aria-current=page]').getAttribute('href'),'#guide');
   assert(await close.evaluate(n=>n===document.activeElement));
   await shot('stagger-'+name);
   await page.waitForTimeout(1850);
   await order(false);
   assert((await state()).every(([a,x,h])=>a===1&&x===0&&h>=44));
   const panel=await modal.locator('.drawer-panel').boundingBox();
   assert(rtl?Math.abs(panel.x+panel.width-width)<2:panel.x===0);
   assert.equal((await menu.boundingBox()).x,before.x);
   assert.equal(await page.evaluate(()=>getComputedStyle(document.body).overflow),'hidden');
   await shot(name);
   const violations=await page.evaluate(async()=> (await axe.run('.route-menu',{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa']}})).violations.map(v=>v.id));
   console.log(name,violations);assert.deepEqual(violations,[]);
   await page.keyboard.press('Shift+Tab');
   assert(await modal.locator('.drawer-signout').evaluate(n=>n===document.activeElement));
   await page.keyboard.press('Tab');
   assert(await close.evaluate(n=>n===document.activeElement));
   await sample(true);await page.keyboard.press('Escape');
   await waitClosed();await order(true);
 }
 await locale(0);await menu.click();
 await page.waitForTimeout(400);
 await links.nth(1).click({timeout:1000});
 await page.waitForURL('**/#fields',{timeout:1200});await waitClosed();
 await page.emulateMedia({reducedMotion:'reduce'});
 for(const width of [360,768,1440]){
   await page.setViewportSize({width,height:850});
   await menu.click();await close.waitFor();
   assert((await state()).every(([,x])=>x===0));
   await page.waitForTimeout(250);
   assert((await state()).every(([a])=>a===1));
   await shot('reduced-'+width);
   if(width===360)await close.click();else await page.mouse.click(width-20,100);
   await waitClosed();
 }
 assert.deepEqual(errors,[]);
 console.log('Navigation checks passed');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});