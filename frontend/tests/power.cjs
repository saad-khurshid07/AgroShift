// Run after scripts/verify_nasa.py. Same browser configuration as audit.cjs.
const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');
const root = 'http://127.0.0.1:5173/';
(async () => {
  const browser = await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  try {
    const page = await browser.newPage({reducedMotion:'reduce'});
    const errors = [];
    page.setDefaultTimeout(18000);
    page.on('pageerror', e=>errors.push(e.message));
    await page.goto(root);
    await page.getByLabel('Email',{exact:true}).fill(process.env.DEMO_EMAIL);
    await page.getByLabel('Password',{exact:true}).fill(process.env.DEMO_PASSWORD);
    await page.getByRole('button',{name:'Sign in',exact:true}).click();
    await page.getByLabel('Farm',{exact:true}).selectOption({label:'NASA verification'});
    const go = key=>page.goto(root+'#'+key);
    for(const name of ['Faisalabad','Karachi','Multan']){
      await go('dashboard');
      await page.getByLabel('Field',{exact:true}).selectOption({label:name});
      await page.getByRole('heading',{name,exact:true}).waitFor();
      await page.locator('.forecast-strip article').nth(6).waitFor();
      await go('planner');
      await page.locator('.risk-scroll tbody tr').nth(19).waitFor();
      assert.equal(await page.locator('details.algorithm').count(),5);
      assert.equal(await page.getByLabel('Seasonal water tier 1',{exact:true}).inputValue(),'high');
      assert.equal(await page.getByLabel('Whole-cycle water cap (mm)').inputValue(),'4800');
      assert.equal(await page.locator('.rotation-grid > *').count(),3);
      await go('guide?crop=wheat');
      await page.getByText(/Historical exposure/).waitFor();
      await page.getByRole('slider').press('End');
      await page.getByText(/Stage stress/).waitFor();
      await go('water');
      await page.getByText(/Monthly reference only/).waitFor();
      await go('alerts');
      await page.locator('main h1').waitFor();
      await page.locator('main').getByText(/No forecast thresholds were exceeded|Why was I warned|Acknowledge/).first().waitFor();
      await go('studio');
      await page.getByText('Stress test',{exact:true}).first().click();
      await page.getByLabel(/30% rainfall/).check();
      await page.getByRole('button',{name:'Apply scenario'}).click();
      await page.getByText('Rain data table',{exact:true}).waitFor();
      console.log(name,'passed');
    }
    if (process.env.ARCHIVE_RUN) {
      await page.getByLabel('Farm',{exact:true}).selectOption({label:'Provider smoke'});
      await page.getByLabel('Field',{exact:true}).selectOption({label:'Faisalabad test point'});
      await go('planner?run='+process.env.ARCHIVE_RUN);
      await page.getByText(/Archived comparison/).first().waitFor();
      assert.equal(await page.getByRole('button',{name:'Run comparison'}).count(),0);
      await page.getByRole('link',{name:'New comparison'}).click();
      await page.getByRole('button',{name:'Run comparison'}).waitFor();
      assert.equal(await page.locator('.rotation-grid').count(),0);
      console.log('Archived to new location passed');
    }
    assert.deepEqual(errors,[]);
  } catch(error) {
    console.error(error.message); process.exitCode=1;
  } finally {await browser.close();}
})();
