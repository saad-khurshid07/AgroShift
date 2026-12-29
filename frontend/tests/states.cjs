const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH});
 try{
  for(const lang of ['en','ur']){
   const p=await browser.newPage({viewport:{width:360,height:840},reducedMotion:'reduce'});
   p.setDefaultTimeout(20000);
   const errors=[];
   p.on('pageerror',e=>errors.push(e.message));
   await p.addInitScript(l=>localStorage.setItem('agroshift-locale',l),lang);
   await p.goto('http://127.0.0.1:4173/');
   await p.locator('input[name=email]').fill(process.env.DEMO_EMAIL);
   await p.locator('input[name=password]').fill(process.env.DEMO_PASSWORD);
   await p.locator('.auth-card button[aria-busy]').click();
   await p.locator('.toolbar').waitFor();
   await p.locator('.toolbar .language-switch select').selectOption(lang);
   await p.waitForFunction(l=>document.documentElement.lang===l,lang);
   const go=key=>p.locator('nav a[href="#'+key+'"]').click();
   let release;
   const hold=new Promise(resolve=>release=resolve);
   await p.route('**/api/v1/crops',async r=>{await hold;await r.fulfill({status:503,json:{detail:'Test outage'}})});
   await go('guide');
   await p.locator('main .skeleton').first().waitFor();
   release();
   await p.locator('main [role=alert]').getByText('Test outage').waitFor();
   await go('help');
   await p.unroute('**/api/v1/crops');
   await p.route('**/api/v1/crops',r=>r.fulfill({json:{items:[]}}));
   await go('guide');
   await p.locator('main .notice').first().waitFor();
   await go('help');
   await p.unroute('**/api/v1/crops');
   await go('guide');
   await p.locator('.guide-list button').first().waitFor();
   assert.deepEqual(errors,[]);
   console.log(lang,'loading, unavailable, empty and recovery passed');
   if(lang==='ur')await p.locator('.toolbar .language-switch select').first().selectOption('en');
   await p.waitForTimeout(500);
   await p.close();
  }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})