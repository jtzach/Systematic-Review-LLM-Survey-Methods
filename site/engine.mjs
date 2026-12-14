export const PAGE_SIZE = 12;
export const VIEWS = new Set(['explore','methods','map','about']);
const GUIDE_PANELS = new Set(['overview','workflow','conditioning','validation','network']);
const BRANCH_IDS = new Set(['sources','conditioning','design','travel','road','validation']);

export function libraryRoute(filters={}) {
  return {view:'explore',q:'',domain:'',persona:'',scope:'',sort:'relevance',methods:[],
    status:'eligible-recommendation',page:1,paper:'',mapMethod:'',panel:'overview',branch:'',...filters};
}

const STATUS_ORDER = {'eligible-recommendation':0,contextual:1,uncertain:2,'awaiting-fulltext':3,'excluded-recommendation':4};
export function normalize(value){return String(value??'').normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toLowerCase();}
export function safeUrl(value){try{const u=new URL(String(value));return ['https:','http:'].includes(u.protocol)?u.href:null;}catch{return null;}}
export function searchText(record){return normalize([record.id,record.title,record.summary,record.version,record.domain,...(record.methods||[]),...(record.personaSources||[]),...(record.models||[]),...(record.assessmentNotes||[]),...(record.appraisal?.notes||[])].join(' '));}
export function filterRecords(records,state={}){
  const terms=normalize(state.q||'').trim().split(/\s+/).filter(Boolean);
  const methods=state.methods||[];
  return records.filter(r=>!state.domain||r.domain===state.domain)
    .filter(r=>!state.status||r.status===state.status)
    .filter(r=>!state.scope||r.scope===state.scope)
    .filter(r=>!state.persona||(r.personaSources||[]).includes(state.persona))
    .filter(r=>!methods.length||methods.some(m=>(r.methods||[]).includes(m)))
    .filter(r=>!terms.length||terms.every(t=>searchText(r).includes(t)))
    .sort((a,b)=>{
      if(state.sort==='title')return a.title.localeCompare(b.title);
      if(state.sort==='newest')return (b.year??-Infinity)-(a.year??-Infinity)||a.title.localeCompare(b.title);
      if(terms.length){const score=r=>terms.reduce((s,t)=>s+(normalize(r.title).includes(t)?3:0)+(normalize(r.id).includes(t)?4:0),0);const d=score(b)-score(a);if(d)return d;}
      return (STATUS_ORDER[a.status]??5)-(STATUS_ORDER[b.status]??5)||0;
    });
}
export function parseState(hash,records=[],taxonomy={}){
 const p=new URLSearchParams(String(hash||'').replace(/^#/,''));
 const valid=(key,value)=>value&&(taxonomy[key]||[]).some(t=>t.id===value)?value:'';
 const ids=new Set(records.map(r=>r.id));
 const mapMethod=valid('methods',p.get('map'));
 const panel=GUIDE_PANELS.has(p.get('panel'))?p.get('panel'):(mapMethod?'network':'overview');
 const branch=BRANCH_IDS.has(p.get('branch'))?p.get('branch'):'';

 return {view:VIEWS.has(p.get('view'))?p.get('view'):'explore',q:(p.get('q')||'').slice(0,400),domain:valid('domains',p.get('domain')),status:valid('statuses',p.get('status')),scope:valid('scopes',p.get('scope')),persona:valid('personaSources',p.get('persona')),methods:[...new Set((p.get('methods')||'').split(',').filter(x=>valid('methods',x)))],sort:['newest','title'].includes(p.get('sort'))?p.get('sort'):'relevance',page:Math.max(1,Math.min(999,Number.parseInt(p.get('page'),10)||1)),mapMethod,panel,branch,paper:ids.has(p.get('paper'))?p.get('paper'):'',compare:[...new Set((p.get('compare')||'').split(',').filter(x=>ids.has(x)))].slice(0,3)};
}
export function serializeState(s){const p=new URLSearchParams();p.set('view',s.view||'explore');for(const key of ['q','domain','status','scope','persona'])if(s[key])p.set(key,s[key]);if(s.methods?.length)p.set('methods',s.methods.join(','));if(s.sort&&s.sort!=='relevance')p.set('sort',s.sort);if(s.page>1)p.set('page',String(s.page));if(s.panel&&s.panel!=='overview')p.set('panel',s.panel);if(s.branch)p.set('branch',s.branch);if(s.mapMethod&&s.panel==='network')p.set('map',s.mapMethod);if(s.paper)p.set('paper',s.paper);if(s.compare?.length)p.set('compare',s.compare.join(','));return '#'+p.toString();}
export function toggleComparison(ids,id){if(ids.includes(id))return {ids:ids.filter(x=>x!==id),limit:false};if(ids.length>=3)return {ids:[...ids],limit:true};return {ids:[...ids,id],limit:false};}
export function csvCell(value){let text=String(value??'').replace(/\r?\n/g,' ');if(/^[=+@\-\t\r]/.test(text))text="'"+text;return '"'+text.replace(/"/g,'""')+'"';}
export function graphCapacity(width){return width<620?6:width<950?8:12;}
export function graphGeometry(containerWidth,reportCount,methodCount){
 const width=Math.max(280,Math.round(containerWidth)),compact=width<620,wide=width>=950;
 const margin=compact?8:24,methodWidth=compact?Math.min(145,Math.round(width*.43)):wide?220:200,gapX=compact?16:56;
 const columns=wide?2:1,reportX=margin+methodWidth+gapX,columnGap=wide?20:0;
 const reportWidth=(width-reportX-margin-columnGap*(columns-1))/columns;
 const reportHeight=compact?84:64,methodHeight=compact?70:60,rowGap=compact?16:18;
 const rows=Math.ceil(reportCount/columns),reportSpan=rows?rows*reportHeight+(rows-1)*rowGap:0;
 const methodSpan=methodCount?methodCount*methodHeight+(methodCount-1)*20:0;
 const height=Math.max(180,reportSpan,methodSpan)+48;
 return {width,height,compact,columns,margin,methodWidth,methodHeight,reportX,reportWidth,reportHeight,rowGap,columnGap,fontSize:14};
}
export function toCsv(records,label=(kind,id)=>id){const columns=['id','title','year','assessment_status','scope','domain','methods','persona_sources','models','source_url','assessed_version','summary'];return '\uFEFF'+[columns,...records.map(r=>[r.id,r.title,r.year??'',label('statuses',r.status),label('scopes',r.scope),label('domains',r.domain),(r.methods||[]).map(x=>label('methods',x)).join('; '),(r.personaSources||[]).map(x=>label('personaSources',x)).join('; '),(r.models||[]).join('; '),safeUrl(r.sourceUrl)||'',r.version||'',r.summary||''])].map(row=>row.map(csvCell).join(',')).join('\r\n');}
