import {normalize,csvCell,filterRecords} from './engine.mjs';
export const facetFields = ['domain','status','scope','persona','method','model','year','type','publisher','host','author'];
const fields={method:'methods',persona:'personaSources',model:'models',author:'authors'};
export function attach(records,db){
 return records.map(r=>{
  const m=db.records[r.id]||{};
  return {...r,alias:r.title,title:m.title||r.title,year:m.year??r.year??null,authors:m.authors||[],publisher:m.publisher||null,venue:m.venue||null,host:m.host||null,type:m.type||'other',meta:m};
 });
}
export function facets(records,key){
 const counts=new Map();
 for(const r of records){
  const v=r[fields[key]||key];
  for(const entry of new Set(Array.isArray(v)?v:[v])) {
   const k=String(entry??'~');
   counts.set(k,(counts.get(k)||0)+1);
  }
 }
 return [...counts].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]));
}
export function narrow(records,filters={},ignore=''){
 const terms=normalize(filters.q).trim().split(/\s+/).filter(Boolean);
 const result=records.filter(r=>facetFields.every(key=>{
  if(!filters[key]||ignore===key)return true;
  const f=r[fields[key]||key];
  return Array.isArray(f)?filters[key].split('|').some(v=>f.includes(v)):String(f??'~')===filters[key];
 })).filter(r=>!terms.length||terms.every(t=>normalize([r.title,r.alias,r.id,r.summary,r.meta?.doi,...r.authors,r.year,r.venue,r.publisher,r.host,...r.methods,...r.models,...r.personaSources,...(r.appraisal?.notes||[]),...(r.assessmentNotes||[])].join(' ')).includes(t)));
 if(filters.sort==='oldest')return result.sort((a,b)=>(a.year||9999)-(b.year||9999)||a.title.localeCompare(b.title));
 if(filters.sort==='author')return result.sort((a,b)=>a.authors.join().localeCompare(b.authors.join()));
 return filterRecords(result,{sort:filters.sort});
}
export function association(records,method,persona){
 let a=0,b=0,c=0,d=0;
 for(const r of records){
  const m=r.methods.includes(method),p=r.personaSources.includes(persona);
  if(m&&p)a++;else if(m)b++;else if(p)c++;else d++;
 }
 const den=Math.sqrt((a+b)*(a+c)*(b+d)*(c+d));
 return {method,persona,a,b,c,d,phi:den?(a*d-b*c)/den:null,n:records.length};
}
export function exportRows(records){
 const rows=[['id','title','authors','year','year_basis','type','venue','publisher','source_host','doi','domain','method_tags','persona_tags','model_mentions','scope','assessment_status','source','version','verification','metadata_source','assessment']];
 for(const r of records)rows.push([r.id,r.title,r.authors.join(' | '),r.year,r.meta?.yearBasis,r.type,r.venue,r.publisher,r.host,r.meta?.doi,r.domain,r.methods.join(' | '),r.personaSources.join(' | '),r.models.join(' | '),r.scope,r.status,r.sourceUrl||r.meta?.url,r.version,r.verificationStatus,r.meta?.provenance,r.summary]);
 return '\ufeff'+rows.map(row=>row.map(csvCell).join(',')).join('\r\n');
}
