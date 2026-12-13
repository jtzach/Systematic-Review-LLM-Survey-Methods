import test from 'node:test';
import assert from 'node:assert/strict';
import {libraryRoute,filterRecords,parseState,serializeState,safeUrl,toggleComparison,toCsv,graphCapacity,graphGeometry} from './engine.mjs';
const records=[{id:'a',title:'Observed mobility histories',year:2025,domain:'travel',methods:['history'],personaSources:['observed'],status:'eligible-recommendation',scope:'core',summary:'GPT-4 predicts held-out travel',models:['GPT-4']},{id:'b',title:'Authored road personas',year:null,domain:'road',methods:['profile'],personaSources:['authored'],status:'uncertain',scope:'unresolved',summary:'Human validation unavailable'},{id:'c',title:'Combined profile and history',year:2026,domain:'travel',methods:['profile','history'],personaSources:['observed'],status:'eligible-recommendation',scope:'core',summary:'Calibration comparison'}];
const taxonomy={domains:[{id:'travel'},{id:'road'}],methods:[{id:'history'},{id:'profile'}],personaSources:[{id:'observed'},{id:'authored'}],statuses:[{id:'eligible-recommendation'},{id:'uncertain'}],scopes:[{id:'core'},{id:'unresolved'}]};
test('facets combine across dimensions while methods use OR',()=>{assert.deepEqual(filterRecords(records,{domain:'travel',methods:['history','profile'],persona:'observed'}).map(r=>r.id),['a','c']);assert.deepEqual(filterRecords(records,{domain:'travel',status:'uncertain'}),[]);});
test('all search terms must match and model mentions are searchable',()=>{assert.deepEqual(filterRecords(records,{q:'GPT-4 held-out'}).map(r=>r.id),['a']);assert.equal(filterRecords(records,{q:'GPT-4 unavailable'}).length,0);});
test('unknown years sort last and are not invented',()=>assert.deepEqual(filterRecords(records,{sort:'newest'}).map(r=>r.id),['c','a','b']));
test('shared URL filters round-trip and invalid values are discarded',()=>{const state=parseState('#view=map&domain=travel&methods=history,profile&compare=a,b&paper=c&sort=newest',records,taxonomy);assert.deepEqual(parseState(serializeState(state),records,taxonomy),state);assert.equal(parseState('#view=evil&domain=missing&paper=secret&page=-3',records,taxonomy).view,'explore');assert.equal(parseState('#page=-3',records,taxonomy).page,1);});
test('comparison cannot silently exceed three or duplicate a report',()=>{assert.deepEqual(toggleComparison(['a','b','c'],'d'),{ids:['a','b','c'],limit:true});assert.deepEqual(toggleComparison(['a','b'],'a'),{ids:['b'],limit:false});});
test('only safe external protocols become source links',()=>{assert.equal(safeUrl('javascript:alert(1)'),null);assert.equal(safeUrl('file:///secret'),null);assert.equal(safeUrl('https://doi.org/10.1/test'),'https://doi.org/10.1/test');});
test('CSV escapes quotes and formula-like text without losing rows',()=>{const csv=toCsv([{...records[0],title:'=SUM(1,2)',summary:'A "quoted" claim'}]);assert.match(csv,/"'=SUM\(1,2\)"/);assert.match(csv,/"A ""quoted"" claim"/);assert.equal(csv.split('\r\n').length,2);});
test('tablet graph uses actual available width and readable labels',()=>{const g=graphGeometry(678,6,1);assert.equal(g.width,678);assert.equal(g.fontSize,14);assert.equal(g.columns,1);assert.ok(g.height<550);assert.ok(g.reportX+g.reportWidth<=g.width);assert.equal(graphCapacity(678),8);});
test('graph capacity and bounds adapt to phone and desktop',()=>{for(const width of[280,333,678,1100]){const n=graphCapacity(width),g=graphGeometry(width,n,6);assert.ok(g.reportWidth>80);assert.ok(g.reportX+g.reportWidth*g.columns+g.columnGap*(g.columns-1)<=g.width);const lastRow=Math.ceil(n/g.columns)-1;assert.ok(24+lastRow*(g.reportHeight+g.rowGap)+g.reportHeight<=g.height);}assert.equal(graphCapacity(333),6);assert.equal(graphCapacity(1100),12);});
test('research map deep links preserve the topic, the illustrated example and existing network links',()=>{
  const read=hash=>parseState(hash,records,taxonomy);
  const old=read('#view=map&map=history');
  assert.equal(old.panel,'network');
  assert.equal(old.mapMethod,'history');
  for(const hash of ['#view=map&branch=road','#view=map&panel=validation','#view=map&panel=workflow','#view=map&panel=conditioning','#view=map&panel=network&map=profile']){
    const route=read(hash);
    assert.deepEqual(read(serializeState(route)),route);
  }
  assert.equal(read('#view=map&panel=unknown&branch=unknown').panel,'overview');
  assert.equal(read('#view=map&branch=unknown').branch,'');
});
test('browsing a topic clears incompatible filters but keeps the comparison tray',()=>{
  const previous=parseState('#view=map&panel=network&map=profile&q=other&domain=road&methods=profile&status=uncertain&scope=unresolved&compare=a,b&page=2',records,taxonomy);
  const route={...previous,...libraryRoute({methods:['history']})};
  const restored=parseState(serializeState(route),records,taxonomy);
  assert.deepEqual(filterRecords(records,restored).map(r=>r.id),['a','c']);
  assert.deepEqual(restored.compare,['a','b']);
  assert.equal(restored.page,1);
  assert.equal(restored.view,'explore');
  assert.equal(restored.mapMethod,'');
});
