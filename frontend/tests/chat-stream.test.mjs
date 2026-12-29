import test from 'node:test';
import assert from 'node:assert/strict';
import {readTurn} from '../src/chatStream.mjs';

const terminal = {request_id:'a', language:'ur', answer:'پانی', citations:[], status:'ready'};
function bytes(text){
  return new ReadableStream({start(c){
    for(const b of new TextEncoder().encode(text)) c.enqueue(Uint8Array.of(b));
    c.close();
  }});
}
test('fragmented Unicode, CRLF, keepalive, final frame without newline',async()=>{
  let text='';
  const reply=await readTurn(bytes(': keepalive\r\n\r\nevent: delta\r\ndata: "پانی"\r\n\r\nevent: done\r\ndata: '+JSON.stringify(terminal)), 'a', f=>{text=f(text)});
  assert.deepEqual(reply, terminal);
  assert.equal(text,terminal.answer);
});
for(const [name,value] of Object.entries({empty:'',truncated:'event: delta\ndata: "partial"\n\n',
  malformed:'event: done\ndata: {',blank:'event: done\ndata: '+JSON.stringify({...terminal,answer:'  '}),
  mismatch:'event: done\ndata: '+JSON.stringify({...terminal,request_id:'b'})})){
  test('reject '+name,()=>assert.rejects(readTurn(bytes(value),'a',()=>{})));
}