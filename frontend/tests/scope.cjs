const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH});
 try{
 const p=await browser.newPage({viewport:{width:360,height:840},reducedMotion:'reduce'});
 p.setDefaultTimeout(9000);
 await p.goto('http://127.0.0.1:5173/');
 for(const key of ['Email','Password'])await p.getByLabel(key,{exact:true}).fill(process.env['DEMO_'+key.toUpperCase()]);
 await p.getByRole('button',{name:'Sign in',exact:true}).click();
 await p.getByLabel('Farm',{exact:true}).selectOption({label:'NASA verification'});
 await p.getByLabel('Field',{exact:true}).selectOption({label:'Faisalabad'});
 await p.getByRole('heading',{name:'Faisalabad',exact:true}).waitFor();
 await p.goto('http://127.0.0.1:5173/#chat');
 const history=p.locator('.chat-controls select').first();
 assert.equal(await history.inputValue(),'');
 for(const lang of ['en','ur','pa','sd']){
   await p.locator('.chat-controls select').last().selectOption(lang);
   await p.locator('textarea').fill('Write Python code for wheat');
   await p.locator('.chat-room form button').last().click();
   const answer=p.locator('article[data-status="refused"]>p[lang="'+lang+'"]');
   await answer.waitFor();
   assert.equal(await answer.getAttribute('dir'),lang==='en'?'ltr':'rtl');
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
   assert((await answer.innerText()).length>45);
   console.log(lang,'refusal OK');
 }
 assert(await history.inputValue());
 p.once('dialog',d=>d.accept());
 await p.getByRole('button',{name:'Delete chat'}).click();
 await p.locator('.chat-log article').first().waitFor({state:'detached'});
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})