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
await page.goto(root+'#guide?crop=wheat');
const box=page.locator('.crop-cycle'),slider=box.locator('input');
await slider.waitFor();
await box.evaluate(n=>n.scrollIntoView({block:'center'}));
await page.emulateMedia({reducedMotion:'no-preference'});
const picker=page.locator('.toolbar .language-switch select');
const setLang=async code=>{
 if(await picker.inputValue()===code)return;
 const patch=page.waitForResponse(r=>r.url().endsWith('/auth/me')&&r.request().method()==='PATCH');
 await picker.selectOption(code);assert((await patch).ok());
};
try{
 for(const lang of ['en','ur']){
  await setLang(lang);
  await slider.press('Home');await page.waitForTimeout(320);
  await box.evaluate(el=>{
   window.offsets=[];
   const observer=new MutationObserver(()=>{
    const fig=el.querySelector('figure');
    if(fig)window.offsets.push(new DOMMatrix(getComputedStyle(fig).transform).m41);
   });
   observer.observe(el.querySelector('.cycle-window'),{childList:true,subtree:true,attributes:true});
  });
  await slider.press(lang==='ur'?'ArrowLeft':'ArrowRight');
  await page.waitForTimeout(330);
  assert.equal(await slider.inputValue(),'2');
  const offsets=await page.evaluate(()=>window.offsets);
  assert(offsets.some(v=>lang==='ur'?v<0:v>0),JSON.stringify(offsets));
  await slider.scrollIntoViewIfNeeded();
  const r=await slider.boundingBox();
  for(const side of [-1,1]){
   const x=r.x+(side===1?r.width-2:2),y=r.y+r.height/2;
   await page.mouse.move(x,y);await page.mouse.down();
   await page.mouse.move(x+side*35,y,{steps:4});
   await page.waitForTimeout(100);
   assert(await slider.evaluate((n,sign)=>parseFloat(n.style.getPropertyValue('--edge-shift'))*sign>0,side));
   await page.mouse.up();await page.waitForTimeout(900);
   assert.equal(await slider.evaluate(n=>parseFloat(n.style.getPropertyValue('--edge-shift'))||0),0);
  }
  console.log(lang,'mirrored slide and two spring returns passed');
 }
 await setLang('en');
 await page.emulateMedia({reducedMotion:'reduce'});
 await slider.press('Home');await slider.press('ArrowRight');
 assert(await box.evaluate(n=>n.getAnimations({subtree:true}).every(a=>a.effect.getComputedTiming().activeDuration<=1)));
 await page.route('**/crop_cotton_*-840.webp*',r=>r.abort());
 await page.locator('.guide-list button').filter({hasText:'Cotton'}).click();
 await box.getByText('Stage photos not available yet',{exact:true}).waitFor();
 console.log('reduced motion and broken asset fallback passed');
 assert.deepEqual(errors,[]);
}finally{await setLang('en')}
}finally{await browser.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1});