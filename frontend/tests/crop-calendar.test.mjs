import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync, existsSync} from 'node:fs';
import {calendarAt, seasonAt} from '../src/cropCalendar.mjs';

const read=file=>JSON.parse(readFileSync(new URL(file,import.meta.url),'utf8'));
const catalog=read('../../data/seeds/v1/crops.json');
const library=read('../src/assets/crops/crop-stages.json');
test('split Rabi and continuous Kharif',()=>{
  assert.equal(Array.from({length:12},(_,i)=>seasonAt(i+1)[0]).join(''),'RRRKKKKKKRRR');
});
test('all numbered Android resources credited once',()=>{
  const photos=Object.values(library).flatMap(s=>s.photos);
  assert.equal(photos.length,61);
  assert.equal(new Set(photos.map(p=>p.original)).size,61);
  const credits=readFileSync(new URL('../../docs/CREDITS.md',import.meta.url),'utf8');
  for(const photo of photos){
    assert(credits.includes(photo.original)&&credits.includes(photo.author)&&credits.includes(photo.source));
    assert.match(photo.licenseUrl,/^https:\/\/creativecommons.org\//);
  }
});
for(const crop of catalog)test(crop.slug+' calendar and image order',()=>{
  const record=library[crop.slug];
  const {length,at}=calendarAt(crop,crop.sow_month);
  assert.equal(record.months.length,length);
  assert.equal(at(length),crop.harvest_month);
  for(let i=0;i<12;i++){
    const {key,start,end}=calendarAt(crop,at(i));
    if(i>=length){assert.equal(key,i===length?'harvest':null);continue}
    const row=record.months[i];
    assert.equal(row.month,at(i));
    assert.equal(row.stage,key);
    assert.equal(row.photo,Math.round((i+1)/length*(record.photos.length-1)));
    assert((row.month-start+12)%12<=(end-start+12)%12);
  }
  record.photos.forEach((p,i)=>{
    assert.equal(p.original,'crop_'+crop.slug+'_'+i+'.webp');
    for(const f of [p.small,p.large])assert(existsSync(new URL('../src/assets/crops/'+crop.slug+'/'+f,import.meta.url)));
    assert(p.stages.includes(calendarAt(crop,p.startMonth).key));
  });
});
