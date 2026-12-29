const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH});
 try{
 const context=await browser.newContext({offline:true});
 const page=await context.newPage();
 await page.goto(pathToFileURL('docs/font-test.html').href);
 await page.evaluate(()=>document.fonts.ready);
 const session=await context.newCDPSession(page);
 await session.send('DOM.enable');await session.send('CSS.enable');
 const {root}=await session.send('DOM.getDocument');
 const {nodeIds}=await session.send('DOM.querySelectorAll',{nodeId:root.nodeId,selector:'section p'});
 assert.equal(nodeIds.length,34);
 const faces=new Set();
 for(const nodeId of nodeIds){
   const {fonts}=await session.send('CSS.getPlatformFontsForNode',{nodeId});
   for(const font of fonts){
     faces.add(font.familyName);
     assert(font.isCustomFont,JSON.stringify(font));
   }
 }
 console.log('Offline rendered faces',Array.from(faces));assert(faces.size>=4);
 for(const width of [360,768,1100]){
   await page.setViewportSize({width,height:900});
   const issues=await page.evaluate(()=>{
     const errors=[];
     for(const el of document.querySelectorAll('section p')){
       if(el.scrollWidth>el.clientWidth+1)errors.push(el.textContent);
       const range=document.createRange();range.selectNodeContents(el);
       const box=el.closest('section').getBoundingClientRect();
       for(const rect of range.getClientRects()){
         if(rect.top<box.top||rect.bottom>box.bottom||rect.left<box.left||rect.right>box.right)errors.push(el.lang+' overflow');
       }
     }
     return errors;
   });
   assert.deepEqual(issues,[]);
   if(width===1100)await page.screenshot({path:'docs/screenshots/round3/type-seven.png',fullPage:true});
 }
 console.log('Offline glyph sheet passed');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});