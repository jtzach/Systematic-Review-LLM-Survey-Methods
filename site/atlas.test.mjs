import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {attach,facets,narrow,association,exportRows} from './atlas.mjs';
const read=name=>JSON.parse(readFileSync(new URL('../data/'+name+'.json',import.meta.url)));
const db=read('evidence'), metadata=read('catalogue_metadata');
const rows=attach(db.records,metadata);
test('The catalogue preserves all families and their original identifiers',()=>{
 assert.equal(rows.length,181);
 assert.deepEqual(rows.map(r=>r.id),db.records.map(r=>r.id));
 assert.ok(rows.every(r=>r.title && metadata.records[r.id]));
 assert.equal(narrow(rows,{status:'eligible-recommendation'}).length,64);
 assert.ok(narrow(rows,{status:'eligible-recommendation'}).every(r=>r.eligibleRecommendation));
});
test('Article, publisher and source-host counts have different denominators',()=>{
 assert.equal(narrow(rows,{type:'journal'}).length,23);
 assert.equal(narrow(rows,{type:'preprint'}).length,99);
 assert.equal(narrow(rows,{host:'arXiv'}).length,88);
 assert.equal(narrow(rows,{publisher:'~'}).length,113);
 assert.equal(narrow(rows,{publisher:'Elsevier'}).length,7);
 assert.deepEqual(facets(rows,'publisher').filter(([key])=>key!=='~').reduce((n,[,v])=>n+v,0),68);
 for(const key of ['year','type','publisher','host','author','method','persona']){
  for(const [v,n] of facets(rows,key))assert.equal(narrow(rows,{[key]:v}).length,n,key+' '+v);
 }
});
test('Chronological sorting puts unknown years last in either direction',()=>{
 assert.equal(narrow(rows,{year:'~'}).length,1);
 for(const sort of ['oldest','newest']){
  const ordered=narrow(rows,{sort});
  assert.equal(ordered.at(-1).year,null);
  assert.equal(ordered[0].year,sort==='oldest'?2023:2026);
 }
 assert.equal(narrow(rows,{year:'2026'}).length,99);
});
test('Contributors, free text, year and type intersect without losing the source record',()=>{
 const r=rows.find(r=>r.authors.length && r.type==='journal' && r.year);
 assert.deepEqual(narrow(rows,{q:r.id.toLowerCase(),author:r.authors[0],year:String(r.year),type:r.type}).map(r=>r.id),[r.id]);
 assert.equal(narrow(rows,{q:r.id,type:'preprint'}).length,0);
 assert.equal(narrow(rows,{type:'preprint'},'type').length,rows.length);
 assert.equal(narrow(rows,{q:'DriverDoubles'}).some(x=>x.id==='REC001321'),true);
});
test('Binary associations show correct signs and avoid division by zero',()=>{
 const make=(m,p)=>({methods:m?['m']:[],personaSources:p?['p']:[]});
 const phi=rs=>association(rs,'m','p').phi;
 const a=make(1,1),b=make(1,0),c=make(0,1),d=make(0,0);
 assert.equal(phi([a,d]),1);assert.equal(phi([b,c]),-1);assert.equal(phi([a,b,c,d]),0);
 assert.equal(phi([a,a]),null);assert.equal(phi([]),null);
 assert.deepEqual(association([a,b,c,d,d],'m','p'),{a:1,b:1,c:1,d:2,phi:1/6,method:'m',persona:'p',n:5});
});
test('CSV exports contain the filtered rows and preserve safe cell boundaries',()=>{
 const lines=exportRows(narrow(rows,{type:'journal'})).split('\r\n');
 assert.equal(lines.length,24);
 assert.ok(lines[0].includes('"year_basis"')&&lines[0].includes('"assessment_status"'));
 assert.ok(exportRows([{...rows[0],title:'=BAD("demo")'}]).includes("'=BAD(\"\"demo\"\")"));
});
