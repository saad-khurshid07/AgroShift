import test from 'node:test';
import assert from 'node:assert/strict';
import {createElement} from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
import {createServer} from 'vite';
import {fileURLToPath} from 'node:url';

test('NASA archive and analogous-season coverage remain distinct in every locale', async () => {
  const vite = await createServer({
    root:fileURLToPath(new URL('../', import.meta.url)),
    server:{middlewareMode:true, hmr:false, watch:null},
    optimizeDeps:{noDiscovery:true, include:[]},
    appType:'custom'
  });
  try {
    const {Source,Language}=await vite.ssrLoadModule('/src/shared.jsx');
    const {translateKey,languages}=await vite.ssrLoadModule('/src/i18n.js');
    for(const locale of Object.keys(languages)){
      const render = analog_confidence => renderToStaticMarkup(
        createElement(Language.Provider,{value:{locale}},
          createElement(Source,{value:{source:'NASA POWER',status:'ready',confidence:'complete',analog_confidence}})));
      const html=render('partial');
      assert.ok(html.includes(translateKey(locale,'Complete coverage')));
      assert.ok(html.includes('KNN · '+translateKey(locale,'Partial')));
      assert.ok(render('unavailable').includes('KNN · '+translateKey(locale,'Unavailable')));
      assert.ok(!render(undefined).includes('KNN ·'));
      for(const key of ['Usable days','KNN · requested through','Shared days through observation date']){
        if(locale!=='en') assert.notEqual(translateKey(locale,key),key);
      }
    }
  } finally {
    await vite.close();
  }
});
