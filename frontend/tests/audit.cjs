// Run against a local, populated demo account. See docs/VERIFICATION.md.
const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');
const env = process.env;
const url = env.FINAL_QA ? 'http://127.0.0.1:4173' : 'http://127.0.0.1:5173';
const findings = [];
let scans = 0;

async function audit() {
  assert(env.DEMO_EMAIL && env.DEMO_PASSWORD, 'Supply disposable demo credentials');
  const browser = await chromium.launch({executablePath: env.CHROME_PATH, headless:true});
  try {
    const page = await browser.newPage({reducedMotion:'reduce', viewport:{width:360,height:840}});
    page.setDefaultTimeout(20000);
    page.on('pageerror', error => {console.error(error.stack);findings.push(error.message)});
    page.on('response', r => { if (r.url().startsWith(url+'/api/') && r.status() >= 500) findings.push(r.status()+' '+r.url()); });
    await page.route('https://tile.openstreetmap.org/**', route => route.fulfill({status:204}));
    await page.goto(url);
    await page.getByLabel('Email',{exact:true}).waitFor();
    await page.addScriptTag({path:require.resolve('axe-core/axe.min.js')});
    async function scan(name) {
      const errors = await page.evaluate(async () => (await axe.run({runOnly:{type:'tag',
        values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']}})).violations.map(v=>[v.id,v.nodes.slice(0,2).map(n=>n.target)]));
      scans++;
      if(errors.length) findings.push([name,errors]);
    }
    if(env.PAGE_REVIEW) {
      for(const lang of ['en','ur']) {
        await page.locator('.language-switch select').first().selectOption('ur');
        if(lang==='en')await page.locator('.language-switch select').first().selectOption('en');
        for(const mode of ['login','signup']){
          for(const width of [360,768,1440,1920]){
            await page.setViewportSize({width,height:850});
            await page.evaluate(()=>document.fonts.ready);
            await scan(lang+mode+width);
            if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1)) findings.push([lang,mode,width,'overflow']);
            if(width!==1920)await page.screenshot({path:(env.FINAL_QA?'docs/screenshots/step6/':'docs/screenshots/round3/audit-')+mode+'-'+lang+'-'+width+'.png',fullPage:true});
          }
          await page.locator('.auth-card>button.quiet').click();
        }
      }
      await page.locator('.language-switch select').first().selectOption('en');
      await page.setViewportSize({width:360,height:850});
    }else await scan('login');
    await page.getByLabel('Email',{exact:true}).fill(env.DEMO_EMAIL);
    await page.getByLabel('Password',{exact:true}).fill(env.DEMO_PASSWORD);
    await page.getByRole('button',{name:'Sign in',exact:true}).click();
    await page.locator('main h1').first().waitFor();
    if(env.AUDIT_FARM) {
      await page.getByLabel('Farm',{exact:true}).selectOption({label:env.AUDIT_FARM});
      await page.getByLabel('Field',{exact:true}).selectOption({label:env.AUDIT_FIELD});
      await page.getByRole('heading',{name:env.AUDIT_FIELD,exact:true}).waitFor();
    }
    const menu=page.locator('.drawer-toggle');
    await menu.click();
    const nav = page.locator('.drawer-panel nav a');
    await nav.first().waitFor();
    const routes = await nav.evaluateAll(nodes => nodes.map(n=>n.hash));
    assert(routes.length >= 13);
    await page.keyboard.press('Escape');
    await page.locator('.route-menu').waitFor({state:'hidden'});
    await page.locator('.skip').focus();
    await page.keyboard.press('Enter');
    assert(await page.locator('main:focus').count());
    await page.locator('.toolbar-button').focus();
    await page.keyboard.press('Enter');
    await page.locator('dialog[open] input').waitFor();
    await scan('search');
    await page.keyboard.press('Escape');
    assert(await page.locator('.toolbar-button:focus').count());
    for(const lang of ['en','ur']){
      await page.locator('.toolbar .language-switch select').selectOption(lang);
      await page.waitForFunction(lang=>document.documentElement.lang===lang,lang);
      for(const hash of routes) {
        await menu.click();
        const link = page.locator('nav a[href="'+hash+'"]');
        await link.focus();
        await page.keyboard.press('Enter');
        await page.locator('.route-menu').waitFor({state:'hidden'});
        await page.locator('main [data-route="'+hash.slice(1)+'"] h1').first().waitFor();
        if(hash==='#planner') await page.locator('.risk-scroll tbody tr').first().waitFor();
        await page.evaluate(()=>document.fonts.ready);
        if(env.FINAL_QA) await page.locator('main .loading').first().waitFor({state:'hidden'});
        if(hash==='#fields'){
          const pin = page.locator('.field-map-marker');
          await pin.focus();
          await page.keyboard.press('Enter');
          assert(await page.locator('#field-latitude:focus').count(), 'Marker keyboard activation');
        }
        if(hash==='#planner'){
          for(const fold of await page.locator('details.algorithm > summary').all()) {
            await fold.focus();
            await page.keyboard.press('Enter');
          }
          await page.locator('.chart-frame svg').first().waitFor();
          await page.getByText('Convergence data',{exact:true}).first().click();
          assert(await page.locator('.explanation table').count()>=4);
        }
        if(env.FINAL_QA && hash==='#chat') await page.locator('.chat-controls').hover();
        if(env.PAGE_REVIEW) console.log(lang,hash);
        const tree = await page.locator('main').ariaSnapshot();
        if(!tree.includes('heading')) findings.push([lang,hash,'heading']);
        for(const width of (env.PAGE_REVIEW?[360,768,1440,1920]:[360,768,1440])){
          await page.setViewportSize({width,height:850});
          await page.waitForTimeout(120);
          const motion = await page.evaluate(()=>document.getAnimations().filter(a=>a.playState==='running' &&
            a.effect.getComputedTiming().activeDuration>1).length);
          if(motion) findings.push([lang,hash,width,'motion',motion]);
          const overflow = await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth);
          if(overflow>1) findings.push([lang,hash,width,overflow]);
          if(env.PAGE_REVIEW && (env.FINAL_QA || hash==='#dashboard') && [360,768,1440].includes(width)){
            await page.evaluate(()=>scrollTo(0,0));
            await page.screenshot({path:(env.FINAL_QA?'docs/screenshots/step6/'+hash.slice(1)+'-':'docs/screenshots/round3/audit-dashboard-')+lang+'-'+width+'.png'});
          }
          assert.equal(await page.evaluate(()=>document.documentElement.dir),lang==='ur'?'rtl':'ltr'); await scan(lang+hash+width);
        }
      }
    }
    await page.locator('.toolbar .language-switch select').selectOption('en');
    await page.waitForFunction(()=>document.documentElement.dir==='ltr');
    await menu.click();
    await page.locator('.drawer-signout').click();
    await page.getByLabel('Email',{exact:true}).waitFor();
    console.log(JSON.stringify({routes:routes.length,scans,findings}));
    if(findings.length) process.exitCode=1;
  } finally { await browser.close(); }
}
audit().catch(error=>{console.error(error.stack);process.exitCode=1});
