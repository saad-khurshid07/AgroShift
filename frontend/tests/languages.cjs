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
 await page.locator('.auth-top select').waitFor();
 assert.equal(await page.locator('.auth-top option').count(),7);
 for(const c of ['ur','pa','sd','ps','skr','bal','en']){
  await page.locator('.auth-top select').selectOption(c);
  await page.waitForFunction(code=>Math.sign(new DOMMatrix(getComputedStyle(document.querySelector('.auth-card .lucide-arrow-right')).transform).a)===(code==='en'?1:-1),c);
 }
 for(const key of ['Email','Password']) await page.getByLabel(key,{exact:true}).fill(process.env['DEMO_'+key.toUpperCase()]);
 await page.getByRole('button',{name:'Sign in',exact:true}).click();
 await page.getByLabel('Farm',{exact:true}).selectOption({label:'NASA verification'});
 await page.getByLabel('Field',{exact:true}).selectOption({label:'Faisalabad'});
 await page.getByRole('heading',{name:'Faisalabad',exact:true}).waitFor();
 const codes=['en','ur','pa','sd','ps','skr','bal'];
 const picker=page.locator('.toolbar .language-switch select');
 const route='guide?run=fb0136d8-d3d1-4f1e-8600-a5ebca42ca0a&crop=wheat';
 async function choose(code){
 if(await picker.inputValue()===code)return;
 const saving=page.waitForResponse(r=>r.url().includes('/auth/me')&&r.request().method()==='PATCH');
 await picker.selectOption(code);assert.equal((await saving).status(),200);
 }
 async function shot(code,target,selector,width){
 await page.setViewportSize({width,height:width===360?820:990});
 await page.locator(selector).first().evaluate(e=>e.scrollIntoView({block:'center'}));
 await page.evaluate(()=>document.fonts.ready);await page.waitForTimeout(260);
 assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),code+target+width);
 await page.screenshot({path:'docs/screenshots/round3/lang-'+code+'-'+target+'-'+width+'.png'});
 }
 try{
 for(const code of codes){
 console.log(code);
 await page.goto(root+'#'+route);await page.locator('.fi-head').waitFor();
 await choose(code);
 const rtl=code!=='en';
 assert.equal(await page.locator('html').getAttribute('dir'),rtl?'rtl':'ltr');
 await page.locator('.fi-fold').nth(7).waitFor();
 if(rtl)assert.match(await page.locator('.fi-head h2').first().textContent(),/[\u0600-\u06ff]/);
 assert.equal(await page.locator('.fi-paper article').last().getAttribute('lang'),code==='pa'?'pa-Arab':rtl?code:'ur');
 for(const width of [1440,768,360])await shot(code,'report','.fi-head',width);
 await page.evaluate(()=>document.body.classList.add('print-field'));
 assert((await page.pdf({preferCSSPageSize:true})).length>10000);
 await page.evaluate(()=>document.body.classList.remove('print-field'));
  const slider=page.locator('.guide-grid input[type=range]');
 assert.equal(await slider.evaluate(e=>getComputedStyle(e).direction),rtl?'rtl':'ltr');
 await slider.press('Home');await slider.press(rtl?'ArrowLeft':'ArrowRight');
 assert.equal(await slider.inputValue(),'2');
 await page.goto(root+'#planner?run='+route.split('=')[1].split('&')[0]);
 const summary=page.locator('details.algorithm>summary').filter({hasText:'Genetic algorithm'});
 await page.setViewportSize({width:1440,height:990});
 await summary.click();
 const chart=page.locator('.algorithm .chart-frame');
 await chart.scrollIntoViewIfNeeded();
 await page.waitForTimeout(550);
 console.log(await chart.locator('text').evaluateAll(nodes=>nodes.map(n=>n.textContent).join(',')));
 const ticks=page.locator('.algorithm .chart-frame text');
 await ticks.nth(1).waitFor();
 const xs=await ticks.evaluateAll(els=>els.map(e=>[Number(e.textContent),Number(e.getAttribute('x'))]).filter(([n])=>n<=50).sort((a,b)=>a[0]-b[0]));
 assert(xs.length>=2);assert.equal(xs[0][1]>xs.at(-1)[1],rtl,JSON.stringify(xs));
 await page.goto(root+'#chat');
 await page.locator('.chat-controls').waitFor();
 assert.equal(await page.locator('.chat-controls select').last().inputValue(),code);
 await shot(code,'chat','.chat-controls',360);
 await shot(code,'chat','.chat-controls',1440);
 await page.locator('.drawer-toggle').click();
 await page.locator('.drawer-panel').waitFor();
 const panel=await page.locator('.drawer-panel').boundingBox();
 assert.equal(panel.x>720,rtl);
 await page.keyboard.press('Escape');
 await page.locator('.route-menu').waitFor({state:'hidden'});
 if(['pa','sd','ps','skr','bal'].includes(code)){
  assert.equal(await page.locator('.chat-controls select').first().inputValue(),'');
  await page.locator('.chat-room textarea').fill('AgroShift help');
  await page.locator('.chat-room form button').last().click();
  const answer=page.locator('.chat-log article p');
  await answer.waitFor();
  assert.match(await answer.textContent(),/[\u0600-\u06ff]/);
  assert.equal(await answer.getAttribute('lang'),code==='pa'?'pa-Arab':code);
  await shot(code,'answer','.chat-log article',1440);
  page.once('dialog',d=>d.accept());
  await page.locator('.chat-controls button.quiet').click();
  await answer.waitFor({state:'detached'});
 }
 }
 await page.goto(root+'#settings');
 await page.getByLabel('Display digits').selectOption('arabext');
 await page.reload();await page.getByLabel('Display digits').waitFor();
 assert.equal(await picker.inputValue(),'bal');
 assert.equal(await page.getByLabel('Display digits').inputValue(),'arabext');
 await page.goto(root+'#'+route);
 await page.locator('.fi-fold dd').nth(1).waitFor();
 assert.match(await page.locator('.fi-fold dd').nth(1).textContent(),/[۰-۹]/);
 await page.goto(root+'#settings');
 await page.getByLabel('Display digits').selectOption('latn');
 assert.deepEqual(errors,[]);
 }finally{await choose('en')}
 console.log('7 locale checks passed');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});