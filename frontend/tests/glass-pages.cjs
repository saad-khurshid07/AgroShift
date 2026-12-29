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
const phase=process.argv[2]||'after';
const folder='docs/screenshots/round3/glass/'+phase+'/';
await page.route('https://tile.openstreetmap.org/**',r=>r.fulfill({status:204}));
const samples=[];
async function measure(key,width){
 const info=await page.evaluate(()=>{
  const root=document.querySelector('dialog[open]')||document.body;
  const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
  const results=[];
  for(let n=walker.nextNode();n;n=walker.nextNode()){
   const el=n.parentElement;
   if(!n.textContent.trim()||el.closest('script,style,svg,option,.sr-number,:disabled,.leaflet-container'))continue;
   const range=document.createRange();range.selectNodeContents(n);
   const css=getComputedStyle(el);
   if(css.visibility!=='visible')continue;
   for(const r of range.getClientRects()){
    if(r.width<3||r.height<3||r.bottom<=0||r.top>=innerHeight)continue;
    const points=[];
    for(const dx of [.1,.5,.9])for(const dy of [.25,.5,.75]){
     const x=Math.floor(r.x+r.width*dx),y=Math.floor(r.y+r.height*dy);
     if(el===document.elementFromPoint(x,y))points.push([x,y]);
    }
    if(points.length)results.push({points,color:css.color,large:parseFloat(css.fontSize)>=(Number(css.fontWeight)>=700?18.67:24),text:n.textContent.trim().slice(0,22)});
   }
  }
  for(const node of root.querySelectorAll('[data-glass]')){
   const css=getComputedStyle(node);
   if(node.hasAttribute('data-nested')&&css.backdropFilter!=='none')throw Error('Stacked blur '+node.className);
   if(css.backgroundColor.startsWith('rgb('))throw Error('Solid '+node.className);
  }
  return results;
 });
 const shot=await page.screenshot({style:'*{-webkit-text-fill-color:transparent!important;text-shadow:none!important;caret-color:transparent!important}'});
 const result=await page.evaluate(async({info,data})=>{
  const img=new Image();img.src='data:image/png;base64,'+data;await img.decode();
  const ctx=Object.assign(document.createElement('canvas'),{width:innerWidth,height:innerHeight}).getContext('2d',{willReadFrequently:true});
  ctx.drawImage(img,0,0);
  const pixels=ctx.getImageData(0,0,innerWidth,innerHeight).data;
  const lum=rgb=>[.2126,.7152,.0722].reduce((s,w,i)=>{const c=rgb[i]/255;return s+w*(c<=.04045?c/12.92:((c+.055)/1.055)**2.4)},.05);
  return info.map(({points,color,large,text})=>{
   const ink=lum(color.match(/\d+/g));
   const ratios=points.map(([x,y])=>{const i=(y*innerWidth+x)*4,bg=lum(pixels.subarray(i,i+3));return Math.max(ink/bg,bg/ink)});
   return {ratio:Math.min(...ratios),limit:large?3:4.5,text,color};
  });
 },{info,data:shot.toString('base64')});
 samples.push(...result);
 for(const s of result.filter(s=>s.ratio<s.limit).slice(0,4))console.log('contrast',key,width,s.text,s.color,s.ratio.toFixed(2));
}
async function capture(key){
 await page.evaluate(()=>document.fonts.ready);
 for(const width of [1440,768,360]){
  await page.setViewportSize({width,height:width===360?840:1000});
  await page.evaluate(()=>scrollTo(0,0));
  await page.waitForTimeout(260);
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),key+width);
  if(phase==='after')await measure(key,width);
  await page.screenshot({path:folder+key+'-'+width+'.png'});
 }
}
await page.locator('.auth-card').waitFor();
await capture('login');
await page.locator('.auth-card>button.quiet').click();await capture('signup');
await page.locator('.auth-card>button.quiet').click();
 for(const key of ['Email','Password']) await page.getByLabel(key,{exact:true}).fill(process.env['DEMO_'+key.toUpperCase()]);
 await page.getByRole('button',{name:'Sign in',exact:true}).click();
 await page.getByLabel('Farm',{exact:true}).selectOption({label:'NASA verification'});
 await page.getByLabel('Field',{exact:true}).selectOption({label:'Faisalabad'});
 await page.getByRole('heading',{name:'Faisalabad',exact:true}).waitFor();
await page.locator('.drawer-toggle').click();await page.locator('.drawer-panel').waitFor();
const routes=await page.locator('.drawer-panel nav a').evaluateAll(a=>a.map(n=>n.hash));
await capture('drawer');await page.keyboard.press('Escape');
await page.locator('.route-menu').waitFor({state:'hidden'});
await page.locator('.toolbar-button').click();await page.locator('dialog[open] input').waitFor();
await capture('search');await page.keyboard.press('Escape');
for(const hash of routes){
 await page.goto(root+hash);
 await page.locator('[data-route="'+hash.slice(1)+'"] h1').first().waitFor();
 await page.waitForTimeout(400);
 await page.locator('main .loading').first().waitFor({state:'hidden'});
 await capture(hash.slice(1));
 if(phase==='after'&&['#records','#market'].includes(hash)){
   await page.locator('.page-heading button').first().click();
   await page.locator('.entry-dialog[open]').waitFor();
   await capture(hash.slice(1)+'-dialog');
   await page.keyboard.press('Escape');
   await page.locator('.entry-dialog').waitFor({state:'hidden'});
 }
 console.log(hash);
}
await page.goto(root+'#guide?run=fb0136d8-d3d1-4f1e-8600-a5ebca42ca0a&crop=wheat');
await page.locator('.fi-fold').first().waitFor();await capture('report');
if(phase==='after'){
 const client=await page.context().newCDPSession(page);
 await client.send('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-transparency',value:'reduce'}]});
 const opaque=()=>page.locator('.fi .liquid').evaluateAll(ns=>ns.length>3&&ns.every(n=>{
  const s=getComputedStyle(n);return s.backdropFilter==='none'&&s.backgroundColor.startsWith('rgb(')
 }));
 assert(await opaque(),'reduced transparency');
 await client.send('Emulation.setEmulatedMedia',{features:[]});
 await page.evaluate(()=>{
  function strip(sheet){
   for(let i=sheet.cssRules.length-1;i>=0;i--){
    const rule=sheet.cssRules[i];
    if(rule instanceof CSSSupportsRule&&rule.conditionText.includes('backdrop-filter'))sheet.deleteRule(i);
    else if(rule.cssRules)strip(rule);
   }
  }
  for(const sheet of document.styleSheets)strip(sheet);
 });
 assert(await opaque(),'no backdrop support');
 await page.addInitScript(()=>Object.defineProperty(navigator,'hardwareConcurrency',{get:()=>2}));
 await page.reload();
 await page.locator('.fi[data-simple]').waitFor();
 assert.equal(await page.locator('.fi').evaluate(el=>getComputedStyle(el).backdropFilter),'blur(6px)');
 assert.equal(await page.locator('[data-live]').count(),0);
 console.log('low power, unsupported and reduced transparency passed');
}
if(samples.length){
 console.log('runs',samples.length,'min',...[3,4.5].map(l=>Math.min(...samples.filter(s=>s.limit===l).map(s=>s.ratio))));
 assert.equal(samples.filter(s=>s.ratio<s.limit).length,0);
}
assert.deepEqual(errors,[]);
}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});