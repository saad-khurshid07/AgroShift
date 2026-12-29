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
page.setDefaultTimeout(35000);
const health=await page.request.get(root+'api/v1/chat/health');
assert.equal(health.status(),200);
const diagnostic=await health.json();
console.log('health',diagnostic.configured,diagnostic.success);
assert(diagnostic.success);
await page.goto(root+'#chat');
const history=page.locator('.chat-controls select').first();
assert.equal(await history.inputValue(),'');
let thread;
try{
 for(const [lang,q] of [['en','What is my water source?'],['ur','میرے پانی کا ذریعہ کیا ہے؟']]){
  await page.locator('.chat-controls select').last().selectOption(lang);
  await page.locator('textarea').fill(q);
  const sent=page.waitForResponse(r=>r.url().endsWith('/messages'));
  await page.locator('.chat-room form button').last().click();
  const r=await sent;
  thread=r.url().split('/').at(-2);
  assert.equal(r.status(),200);
  assert.match(r.headers()['content-type'],/text\/event-stream/);
  const saved=await page.request.get(root+'api/v1/conversations/'+thread);
  const reply=(await saved.json()).messages.at(-1);
  console.log(lang,reply.status,reply.citations.map(c=>c.id));
  assert.equal(reply.status,'ready');
  assert(reply.citations.some(c=>c.id==='water'&&c.source==='Field'));
  await page.locator('.chat-log article p[lang="'+lang+'"]').waitFor();
  await page.locator('.chat-log article').last().evaluate(n=>n.scrollIntoView({block:'center'}));
  const article=page.locator('.chat-log article').last();
  assert.equal(await article.locator('p').textContent(),reply.answer);
  assert.match(await article.locator('small').first().innerText(),/Field/);
  await page.waitForTimeout(350);
  await page.screenshot({path:'docs/screenshots/round3/chat-live-'+lang+'.png'});
 }
 assert.deepEqual(errors,[]);
}finally{
 if(thread&&await history.inputValue()===thread){
  page.once('dialog',d=>d.accept());
  await page.locator('.chat-controls button.quiet').click();
  await page.locator('.chat-log article').first().waitFor({state:'detached'});
 }
}
}finally{await browser.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1});