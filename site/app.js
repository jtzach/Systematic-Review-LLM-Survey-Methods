import {normalize,safeUrl,toggleComparison,csvCell} from './engine.mjs';
import {facetFields,attach,facets,narrow,association,exportRows} from './atlas.mjs';
import {retrieve} from './retrieval.mjs';
const $=s=>document.querySelector(s), root=$('main'), dialog=$('#drawer');
const esc=s=>String(s??'').replace(/[&<>"']/g,v=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[v]);
const pick=(v,m,n)=>v===m?n:'';
const nouns=(n,s='report')=>n+' '+s+(n===1?'':'s');
const ext=(url,title)=>safeUrl(url)?`<a class="ext" href="${esc(safeUrl(url))}" target="_blank" rel="noopener noreferrer">${esc(title)}</a>`:'';
let db,graph,meta,pilot,data,positive,tax,state={},toastTimer;
const views={home:'Start here',map:'Research map',explore:'Papers',trends:'Trends',lab:'Graph lab'};
const labels={domain:'Behavior',method:'Method',persona:'Persona source',status:'Assessment',scope:'Scope',model:'Model',type:'Publication type',publisher:'Publisher',year:'Year',author:'Author',host:'Source host'};
const typeLabels={preprint:'Preprint',journal:'Journal article',proceedings:'Conference paper',thesis:'Thesis',chapter:'Book chapter',repository:'Repository entry',other:'Other'};
const cat={domain:'domains',method:'methods',persona:'personaSources',scope:'scopes',status:'statuses'};
const pretty=(k,x)=>x==='~'?(k==='year'?'Undated':'Unassigned'):k==='type'?typeLabels[x]||x:tax[cat[k]]?.find(a=>a.id===x)?.label||x;
const get=id=>data.find(x=>x.id===id);
const pos='eligible-recommendation';
const url=(patch={},base=state)=>'#'+new URLSearchParams(Object.entries({...base,...patch}).filter(([,v])=>v!==undefined&&v!==null&&v!==''&&v!==false)).toString();
const link=(text,patch,cls='',base=state)=>`<a href="${esc(url(patch,base))}" class="${cls}">${esc(text)}</a>`;
const nav=(v,t,cls='',args={})=>link(t,{view:v,...args},cls,{});
const tag=(t,c='')=>`<span class="tag ${c}">${esc(t)}</span>`;
const area=(t,b)=>`<div class="take"><b>${esc(t)}</b><p>${esc(b)}</p></div>`;
const status=r=>tag(pretty('status',r.status),r.eligibleRecommendation?'green':'');
const nonempty=a=>a?.length?a:['Not coded'];
function toast(msg){$('#toast').textContent=msg;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('#toast').textContent='',2900)}
function downloads(name,text,type='text/plain'){
 const u=URL.createObjectURL(new Blob([text],{type:type+';charset=UTF-8'})),a=document.createElement('a');
 a.href=u;a.download=name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),2000)
}
const icons={
 walk:'<circle cx="14" cy="4" r="2"/><path d="m5 12 4-4 5-1 3 6 4 1M13 8l-3 7 6 3 1 4M10 15l-5 7"/>',
 train:'<rect x="4" y="2" width="16" height="17" rx="4"/><path d="M4 10h16M8 19l-3 3m11-3 3 3M8 15h1m6 0h1M12 2v8"/>',
 stars:'<path d="M12 2l2 7 7 3-7 2-2 8-2-8-7-2 7-3zM20 2v4m-2-2h4"/>',
 graph:'<path d="M6 7l12 9M6 17 17 6M6 7v10M17 6l1 10"/><circle cx="6" cy="6" r="3"/><circle cx="18" cy="5" r="3"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="17" r="3"/>',
 book:'<path d="M12 21C9 18 5 18 2 18V4c3-1 7 0 10 2 3-2 7-3 10-2v14c-3 0-7 0-10 3V6"/>',
 search:'<circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/>',
 close:'<path d="M5 5l14 14m0-14L5 19"/>',
 sliders:'<path d="M2 7h6m4 0h10M2 17h12m4 0h4"/><circle cx="10" cy="7" r="2.2"/><circle cx="16" cy="17" r="2.2"/>',
 circle:'<circle cx="12" cy="12" r="9"/><path d="m7 13 3 3 7-8"/>',
 time:'<circle cx="12" cy="12" r="9"/><path d="M12 6v7l4 2"/>'
};
function icon(k){return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${icons[k]}</svg>`}
const authors=r=>r.authors.length>2?r.authors[0]+' et al.':r.authors.join(' & ')||'Contributor unknown';
const byline=r=>esc(authors(r))+' &nbsp;·&nbsp; '+(r.year||'Undated');
const compared=()=>String(state.compare||'').split(',').filter(get);
const entry=(r,small=false)=>`<article class="entry ${small?'mini':''}"><div><div class="byline">${byline(r)} &nbsp;·&nbsp; ${esc(r.venue||r.host||pretty('type',r.type))}</div>
<h3>${link(r.title,{paper:r.id})}</h3>
${small?'':`<div class="tags">${status(r)} ${tag(pretty('domain',r.domain),'blue')} ${r.methods.map(x=>tag(pretty('method',x))).join('')}</div>`}</div>
${small?'':`<button data-compare="${r.id}" class="compare" aria-pressed="${compared().includes(r.id)}">${compared().includes(r.id)?'✓ Selected':'+ Compare'}</button>`}</article>`;
const shortlist=ids=>ids.map(get).filter(Boolean).map(r=>entry(r,true)).join('');
const takeaway=(t)=>area('Takeaway',t);
const journeys=[
 {icon:'train',name:'Travel choices',q:'Who changes travel mode?',intro:'A cycle path closes for a month. Two commuters face the same detour. One has a monthly transit pass, and the other usually drives.',ask:'What would help test whether a persona adds useful information?',options:['Compare predictions with and without each traveler’s history','Check that the simulated city has the right bus share','Ask the model for a convincing explanation'],answer:0,why:'Keep the route options fixed and test both models on later trips by the same people. A citywide share can hide errors for individual travelers.',ids:['TRAVEL01','TRAVEL02','TRAVEL09'],dom:'travel-activity',term:'travel choices and observed history'},
 {icon:'walk',name:'Road interactions',q:'When will a pedestrian cross?',intro:'A driver slows near a crosswalk. A model predicts that the pedestrian will cross, but the simulated pedestrian steps out three seconds too early.',ask:'What observation could expose this error?',options:['A count of crossings per hour','The time of the first step relative to the arriving vehicle','The pedestrian’s description of the street'],answer:1,why:'A crossing is an interaction. The time gap, the pedestrian’s action and the vehicle’s response determine whether a simulation reproduces that interaction.',ids:['ROAD07','ROAD05','ROAD06'],dom:'road-user',term:'pedestrian crossing and driving behavior'},
 {icon:'circle',name:'Model validation',q:'Can the totals be right and both predictions wrong?',intro:'Maya takes the bus and Leo cycles. The model predicts a bicycle for Maya and a bus for Leo.',ask:'How many individual choices are correct?',options:['Both choices','One of the two choices','Neither choice'],answer:2,why:'The model predicts a 50% bus share, exactly matching the observed share. It gets 0 of 2 individual trips right. Evaluate at the level where the decision will be made.',ids:['TRAVEL01','TRAVEL03','ROAD02'],term:'How do models validate individual choices?'}];
const visuals={overview:['research-mind-map.svg','Sources, methods, study designs, behavior and validation'],workflow:['behavior-workflow.svg','A traveler profile and a cycle path closure inform a mode choice'],conditioning:['conditioning-methods.svg','Compare context alone, profile, retrieved history and learned adaptation'],validation:['validation-example.svg','A two-traveler example with correct group shares and incorrect individual trips']};
const figure=k=>`<figure><img alt="${visuals[k][1]}" src="visuals/${visuals[k][0]}"><figcaption>${visuals[k][1]} · <a target="_blank" href="visuals/${visuals[k][0]}">Open full size</a></figcaption></figure>`;
function home(){
 return `<section class="sky"><div class="wrap hero"><div class="intro"><p class="kicker"><span></span> Transportation research</p><h1>Can AI predict<br> how we <em>travel?</em></h1>
 <p class="lead">Explore how researchers give language models a persona to study travel choices and road behavior.</p>
 <div class="actions">${nav('learn','Start the guided tour','primary')} ${nav('explore','Browse papers','secondary')}</div></div>
 <img class="city" src="city.svg" alt="A blue tram, cyclists and pedestrians in Munich, with a smiling AI assistant overhead"></div></section>
 <div class="wrap"><section class="start"><div class="split"><div><p class="kicker">Learn by example</p><h2>Pick a question</h2></div><p class="hint">Three short lessons · About 3 minutes</p></div>
 <div class="choices">${journeys.map((j,i)=>`<a class="choice c${i}" href="#view=learn&step=${i}"><span class="symbol">${icon(j.icon)}</span><div><span class="cat">${j.name}</span><h3>${j.q}</h3></div></a>`).join('')}</div></section>
 <section class="stats"><div><h2>Inside the atlas</h2><p>Working catalogue · 10 November 2026</p></div>
 ${[['explore',data.length,'Report families'],['map',tax.methods.length,'Modeling methods'],['trends',facets(data,'publisher').filter(([x])=>x!=='~').length,'Identified publishers'],['about',positive.length,'Provisional selections']].map(([v,n,t])=>`<a href="#view=${v}"><b>${n}</b>${t}</a>`).join('')}</section>
 <section class="feature"><div><p class="kicker">Research map</p><h2>Where does a persona enter the model?</h2><p>Follow a method from the information it uses to the behavior it predicts. Open a report to see the study design and its limits.</p>${nav('map','Explore the map','primary',{status:pos})}</div>${mapDiagram('profile-prompting',positive,true)}</section>
 <div class="lab-intro"><div><p class="kicker">Graph lab</p><h2>Which papers would a keyword search miss?</h2><p>Trace a link from driving style to route choice. Then check what a language model says about the two studies.</p></div>${nav('lab','Compare three answers','primary',{status:pos,tab:'pilot',case:'Q2'})}</div>
 <section class="latest"><div class="split"><h2>Three studies to start with</h2>${nav('trends','Explore the timeline','textlink')}</div>${shortlist(['TRAVEL01','ROAD06','TRAVEL03'])}</section></div>`;
}
function learn(){
 const i=Math.max(0,Math.min(2,+state.step||0))|0,j=journeys[i],selected=state.answer!==undefined?Number(state.answer):-1;
 return `<div class="wrap narrow"><div class="lessonnav">${journeys.map((t,k)=>nav('learn',t.name,i===k?'on':'',{step:k})).join('')}</div>
 <div class="lesson"><p class="kicker">Lesson ${i+1} of 3 · Hypothetical example</p><h1>${j.q}</h1><p class="lead">${j.intro}</p>
 <h3>${j.ask}</h3>${j.options.map((a,k)=>link(a,{answer:k},'option '+(selected<0?'':k===j.answer?'right':k===selected?'wrong':''))).join('')}
 ${selected>=0?`<div aria-live="polite">${area(selected===j.answer?'Exactly.':'Consider the unit of prediction.',j.why)}
 <div class="actions">${i<2?nav('learn','Next lesson','primary',{step:i+1}):nav('map','Explore the research map','primary')} ${nav('lab','Compare the evidence','secondary',{ask:j.term})}</div>
 ${i===1?'':figure(i===0?'workflow':'validation')}<h2>Read the research</h2><p>Three related reports. The scenarios above are teaching examples.</p>${shortlist(j.ids)}</div>`:''}</div></div>`
}
const color=['#2957d7','#067d72','#b66a12','#7a48bc','#c74d57','#216981'];
function mapDiagram(selected,rows,mini=false){
 const ids=tax.methods.map(x=>x.id), counts=facets(rows,'method');
 const names=['Profile prompting','History','Retrieval','Learned profiles','Agent interaction','Hybrid models'];
 const locations=[[24,24],[76,24],[17.5,50],[82.5,50],[24,76],[76,76]];
 return `<div class="network ${mini?'sm':''}"><svg viewBox="0 0 600 400" preserveAspectRatio="none" aria-hidden="true">
 ${locations.map(([x,y],i)=>`<path d="M300 200 Q${x*6} 200 ${x*6} ${y*4}" stroke="${color[i]}" stroke-width="${selected===ids[i]?4:2.4}" fill="none" stroke-linecap="round"/>`).join('')}</svg>
 <div class="nucleus"><svg viewBox="0 0 64 58" fill="none" stroke="currentColor" stroke-width="3.3"><path d="M32 15V7"/><circle cx="32" cy="6" r="4" fill="#ffca63"/><rect x="2" y="24" width="60" height="15" rx="4" fill="#96b8ff"/><rect x="7" y="14" width="50" height="38" rx="12" fill="white"/><circle cx="21" cy="28" r="2"/><circle cx="43" cy="28" r="2"/><path d="M24 37q8 11 16 0" stroke-linecap="round"/></svg>LLM personas</div>
 ${locations.map(([x,y],i)=>`<a class="stop ${selected===ids[i]?'on':''}" href="${esc(url({view:'map',topic:ids[i],panel:'',method:'',page:''},mini?{status:pos}:state))}" style="--hue:${color[i]};left:${x}%;top:${y}%"><strong>${names[i]}</strong><small>${nouns(counts.find(t=>t[0]===ids[i])?.[1]||0)}</small></a>`).join('')}</div>`
}
const lessonTips=['Give the model the same trip twice. Supply the traveler profile in one version. A difference measures sensitivity to what you added.','Withhold later journeys from the prompt. History supplied after the target trip would leak the answer.','Compare retrieval against the same number of randomly sampled trips. Otherwise a longer prompt might explain a gain.','Fit person-specific parameters on training data. Test how the model behaves with a new traveler and with a returning one.','Replace one agent at a time while preserving household and road constraints. The result can reveal how coordination shapes decisions.','Measure what each component contributes. Check the language model’s output before a simulator enforces feasible actions.'];
function research(){
 const rows=narrow(data,state),i=Math.max(0,tax.methods.findIndex(a=>a.id===(state.topic||state.map))),t=tax.methods[i],hits=rows.filter(r=>r.methods.includes(t.id)),panels={network:'Interactive map',overview:'Field overview',workflow:'Workflow',conditioning:'Methods',validation:'Validation'};
 const panel=Object.hasOwn(panels,state.panel)?state.panel:'network';
 return `<div class="wrap pad">${heading('Research map','How do models use a persona?','Select a branch to see the modeling decision, a test and the linked papers.')}
 <div class="switch">${Object.entries(panels).map(([v,s])=>link(s,{panel:v},panel===v?'on':'')).join('')}</div>
 ${panel==='network'?`<div class="maplayout">${mapDiagram(t.id,rows)}<div class="explain"><p class="kicker">Method · ${nouns(hits.length)}</p><h2>${esc(t.label)}</h2><p>${esc(t.description)}</p>${takeaway(lessonTips[i])}${link('View matching papers',{view:'explore',method:t.id,page:'',panel:''},'primary')}</div></div>
 <div class="split"><h2>Reports on this branch</h2>${link('Compare in graph lab',{view:'lab',ask:t.label,topic:''},'textlink')}</div>
 <p class="note">${nouns(rows.length)} in view. A report can have several inferred method tags. ${link('Select all 181 records',{view:'map',topic:t.id},'textlink',{})}</p>
 ${active()} ${hits.length?hits.slice(0,6).map(r=>entry(r,true)).join(''):empty()}`:`${figure(panel)}${takeaway(({overview:'Start with the behavior to predict, then identify the evidence that would test it.',workflow:'A model should never see the outcome of the trip used to test it.',conditioning:'Keep the available facts fixed when comparing ways to represent the traveler.',validation:'The group shares match even though neither individual prediction is correct.'})[panel])}
 <a class="textlink" href="downloads/persona-atlas-visual-guide.pdf">Get the four illustrated lessons</a>`}</div>`;
}
function heading(over,title,body){return `<div class="page-head"><p class="kicker">${esc(over)}</p><h1>${esc(title)}</h1><p>${esc(body)}</p></div>`}
function chosen(){
 return [...facetFields,'q'].filter(k=>state[k]);
}
function active(){return chosen().length?`<div class="tags current">${chosen().map(k=>link((labels[k]||'Search')+' · '+pretty(k,state[k])+'  ×',{[k]:'',page:''},'tag blue')).join('')}${link('Reset filters',{view:state.view,compare:state.compare,ask:state.ask,topic:state.topic},'clear',{})}</div>`:''}
function empty(){return `<div class="empty"><h3>No matching reports</h3><p>Try a broader question or remove a filter.</p>${nav(state.view,'Clear filters','secondary')}</div>`}
function field(key,rows){
 const list=facets(narrow(data,state,key),key);
 if(key==='year')list.sort((a,b)=>parseInt(b[0])-parseInt(a[0]));
 if(key==='author')list.sort((a,b)=>a[0].localeCompare(b[0]));
 if(state[key]&&!list.find(x=>x[0]===state[key]))list.unshift([state[key],0]);
 return `<label class="field">${labels[key]}<select data-field="${key}"><option value="">All</option>${list.map(([v,n])=>`<option value="${esc(v)}" ${pick(state[key],v,'selected')}>${esc(pretty(key,v))} (${n})</option>`).join('')}</select></label>`
}
function controls(rows){
 return `<div class="controls"><div class="tools"><form class="search" data-form="search">${icon('search')}<input type="search" value="${esc(state.q)}" placeholder="Search title, author, method or model" aria-label="Search reports" maxlength="160"><button>Search</button></form>
 <button class="secondary" data-filter>${icon('sliders')} Filters${chosen().length?' ('+chosen().length+')':''}</button>
 <button data-export="csv" class="secondary">CSV</button><button data-export="json" class="secondary">JSON</button></div>
 <div class="filters" ${state.filters?'':'hidden'}>${['domain','method','persona','model','year','author','publisher','type','status','scope','host'].map(k=>field(k,rows)).join('')}<button class="primary" data-filter>Show ${nouns(rows.length)}</button></div>
 ${active()}<div class="countline"><b>${rows.length} of ${data.length} report families</b> <span>·</span> ${rows.filter(r=>r.eligibleRecommendation).length} provisionally eligible ${state.status?'':link('Show provisional only',{status:pos,page:''},'textlink')}</div></div>`
}
function filtersFor(view,extras={}){
 return {view,...Object.fromEntries(chosen().map(k=>[k,state[k]])),...extras}
}
function papers(){
 const rows=narrow(data,state),pages=Math.ceil(rows.length/10),page=Math.min(pages,Math.max(1,parseInt(state.page)||1)),cmp=compared();
 return `<div class="wrap pad">${heading('Paper library','Who studied what?','Search the working catalogue. Open a title for its evidence notes, source and assessed version. Select up to three reports to compare.')}
 ${controls(rows)}
 <div class="split library"><div class="switch">${link('Reports',{list:'',page:''},!state.list?'on':'')} ${link('Timeline',{list:'timeline',page:'',sort:'oldest'},state.list?'on':'')} ${link('See trends',filtersFor('trends'),'',{})}</div>
 <label>Order <select data-field="sort">${Object.entries({relevance:'Assessment',newest:'Newest first',oldest:'Oldest first',title:'Title',author:'First author'}).map(([v,s])=>`<option value="${v}" ${pick(state.sort,v,'selected')}>${s}</option>`).join('')}</select></label></div>
 <div class="results">${!rows.length?empty():rows.slice((page-1)*10,page*10).map((r,i,rows)=>(state.list&&(i===0||rows[i-1].year!==r.year)?`<h2 class="year">${r.year||'Undated'}</h2>`:'')+entry(r)).join('')}</div>
 ${pages>1?`<nav class="pages" aria-label="Paper pages">${page>1?link('Previous',{page:page-1},'secondary'):''} Page ${page} of ${pages} ${page<pages?link('Next',{page:page+1},'primary'):''}</nav>`:''}
 ${cmp.length?`<aside class="tray"><strong>${cmp.length} of 3 selected</strong> ${cmp.length>1?link('Compare now',{show:'yes'},'primary'):''} ${link('Clear',{compare:''})}</aside>`:''}</div>`;
}
const types=['journal','proceedings','chapter'];
function bars(key,rows,title,desc,limit=8,missing=false){
 const all=facets(rows,key).filter(([x])=>missing||x!=='~');
 const count=all.length,top=Math.max(...all.map(([v,n])=>n),1);
 if(key==='year')all.sort(([x],[y])=>(parseInt(x)||9999)-(parseInt(y)||9999));
 return `<div class="chart"><h3>${title}</h3><p>${desc}</p>
 ${all.length?all.slice(0,state.more===key?count:limit).map(([v,n])=>`<a href="${esc(url(filtersFor('explore',{[key]:v}),{}))}" class="bar"><span>${esc(pretty(key,v))}</span><div><i style="width:${100*n/top}%"></i></div><b>${n}</b></a>`).join(''):'<p>No values recorded in this selection.</p>'}
 ${count>limit?link(state.more===key?'Show fewer':'Show all '+count,{more:state.more===key?'':key},'textlink'):''}</div>`
}
function trends(){
 const rows=narrow(data,state),published=rows.filter(r=>r.publisher),journals=rows.filter(r=>r.type==='journal'),yr=rows.filter(r=>r.year),tot=rows.length;
 const cols=tax.personaSources,methods=tax.methods;
 const cells=methods.flatMap(m=>cols.map(t=>association(rows,m.id,t.id)));
 const chosenCell=cells.find(x=>x.method+'|'+x.persona===state.cell)||cells.filter(x=>x.a>=3&&x.phi!==null).sort((a,b)=>b.phi-a.phi)[0]||cells[0];
 const {a,b,c,d,phi,method,persona}=chosenCell;
 const group=rows.filter(r=>r.methods.includes(method)&&r.personaSources.includes(persona));
 const max=Math.max(...cells.map(c=>c.a),1);
 return `<div class="wrap pad">${heading('Collection trends','When and where was the work published?','Choose a bar to see the records behind it. Counts describe the working catalogue, including preprints, exclusions and pending reports unless filtered.')}
 ${controls(rows)}
 <div class="switch" aria-label="Publication type">${[['','All types'],['journal','Journal articles'],['proceedings','Conference papers'],['preprint','Preprints']].map(([type,t])=>link(t,{type,cell:'',page:''},(state.type||'')===type?'on':'')).join('')}</div>
 ${!tot?empty():`<section class="gridcharts">
 ${bars('year',rows,'Reports by year','Version dates available for '+yr.length+' of '+tot+' records. Multiple reports may describe one study.',8,true)}
 ${bars('type',rows,'Publication types',journals.length+' journal articles in view. Preprints are counted separately.')}
 ${bars('publisher',rows,'Publishers',published.length+' records have a named publisher. '+(tot-published.length)+' have no assigned publisher, including repository copies and preprints.',7)}
 ${bars('host',rows,'Source hosts','Where the record is available. A repository can host work from many publishers.',7)}
 ${bars('author',rows,'Contributors','One count per record and printed name. Initials, name variants and homonyms are unresolved.',7)}
 ${bars('method',rows,'Methods','One report can have several inferred method tags.',7)}
 </section>
 <div class="matrix"><p class="kicker">Co-occurrence</p><h2>Which methods and persona sources appear together?</h2>
 <p>Each cell counts reports carrying both tags. Choose a cell to inspect the overlap.</p>
 <div class="scroll"><table><thead><tr><th>Modeling method</th>${cols.map(t=>`<th scope="col">${esc(t.label)}</th>`).join('')}</tr></thead>
 <tbody>${methods.map(m=>`<tr><th scope="row">${esc(m.label)}</th>${cells.filter(z=>z.method===m.id).map(z=>`<td><a aria-label="${esc(m.label+' and '+pretty('persona',z.persona))}, ${nouns(z.a)}" class="${z===chosenCell?'selected':''}" style="--pct:${Math.round(7+78*Math.sqrt(z.a/max))}%;color:${z.a/max>.3?'white':'#152b61'}" href="${esc(url({cell:z.method+'|'+z.persona}))}">${z.a}</a></td>`).join('')}</tr>`).join('')}</tbody></table></div>
 <div class="analysis"><h3>${esc(pretty('method',method))} × ${esc(pretty('persona',persona))}</h3>
 <p><b>${a} of ${a+b}</b> reports with this method also have this source tag. The corresponding count for reports without the method is <b>${c} of ${c+d}</b>. The phi coefficient for the two binary tags is <b>${phi===null?'undefined':phi.toFixed(2)}</b>.</p>
 <p class="note">Exploratory only. A missing tag counts as absent. The two tags can be inferred from the same words. Neither co-occurrence nor a large coefficient demonstrates better prediction. ${Math.min(a,b,c,d)<5?'At least one cell contains fewer than five reports. Treat this comparison as sparse.':''}</p>
 ${group.length?link('Inspect '+nouns(group.length),filtersFor('explore',{method,persona}),'primary',{}):''} <button class="secondary" data-matrix>Export matrix</button></div></div>`}
 <section class="sources"><h2>Where did the search records come from?</h2><p>These are source-specific counts before cross-source reconciliation. The totals overlap. A title group, a database record and a catalogue family are different units.</p>
 <div class="source-grid">${[['OpenAlex','10,176','Unique IDs across three focused exports'],['TRID','1,162','Distinct records in saved exports'],['arXiv','624','Focused queries only. Broader retrieval was incomplete.'],['Citation searches','772 / 1,257','Unique forward / backward IDs']].map(([n,t,u])=>`<div>${n}<b>${t}</b>${u}</div>`).join('')}</div><p>Across sources, 14,815 title groups were screened and 942 retained for assessment. After linkage, 683 groups still needed an eligibility decision. Publisher counts above cover the catalogue only.</p>${nav('about','Review the search methods','textlink')}</section></div>`
}
const examples=['What can we learn about observed histories in road users and mobility?','How do driving style and past behavior guide predictions?','Which methods use inferred preferences?'];
const labQuery=()=>state.ask||examples[0];
const hit=(h,run)=>`<article class="hit"><div class="byline">${esc(h.id)} · ${byline(h.record)}</div><h3>${link(h.record.title,{paper:h.id})}</h3>
 ${h.via?`<div class="via">Linked to ${link(h.via.from,{paper:h.via.from})} through <strong>${esc(h.via.label)}</strong></div>`:''}
 <p>${esc(h.snippet)}</p><small>${esc(h.location||'Evidence location pending')}</small> ${ext(h.url,'Source')}</article>`;
const readingNotes={
 Q1:['The graph introduces ROAD07 in place of TRAVEL04. The third answer connects travel and crossing histories, then describes a single intersection. ROAD05 distinguishes intersection and midblock crossings. Its note does not establish a single site.',['ROAD07','TRAVEL04','ROAD05']],
 Q2:['Graph ranking adds TRAVEL06 and REC001321. The third answer distinguishes acting out a driving style in a simulator from predicting the behavior of a person left out of training. Does the route-choice comparison help? Check the inaccurate DriverDoubles identifier in the second answer.',['TRAVEL06','REC001321','ROAD02']],
 Q3:['All three answers resist the request for causal proof. Check the third answer’s generalization about mode distributions. REC002500 concerns a decision to purchase a battery-electric vehicle.',['REC002500']],
 Q4:['The third answer separates a person’s history from an agent’s memory. It also calls 6.2 a table. The TRAVEL09 note identifies Section 6.2 and Tables 1, 2 and 4. Check whether ROAD08 supports the prediction claim in the other two answers.',['TRAVEL09','ROAD08']]
};
function pilotView(){
 const arms={lexical:'Keyword retrieval',reranked:'Graph ranking',expanded:'Graph ranking with paths'};
 if(!pilot.questions?.length)return '';
 const q=pilot.questions.find(q=>q.id===state.case)||pilot.questions[0];
 const overlap=q.reranked.ids.filter(id=>q.lexical.ids.includes(id)).length;
 const [tip,records]=readingNotes[q.id]||['Check each claim against the supplied study.',[]];
 return `<section class="pilot"><p class="kicker">Local language model experiment</p><h2>Does a graph help the model explain a connection?</h2>
 <p>Same question, same model, three contexts. These saved responses used ${esc(pilot.model)} on the original ${pilot.n} provisional records without the later bibliography enrichment. Changing live filters leaves the frozen pilot unchanged.</p>
 <div class="switch">${pilot.questions.map((t,i)=>link('Question '+(i+1),{case:t.id},q===t?'on':'')).join('')}</div><h3>${esc(q.question)}</h3>
 <div class="pilot-note"><p class="kicker">${overlap} of 5 papers in common</p>
 <p>${esc(tip)}</p><div class="tags">${records.map(id=>link('Check '+id,{paper:id},'tag blue')).join('')}</div></div>
 <div class="warning">Unverified model outputs. Look for invented details, unsupported comparisons and missing citations. A cited ID only tells you where to check.</div>
 ${Object.entries(arms).map(([key,title])=>{const a=q[key];return `<details class="answer"><summary>${title}<span>${a.cited.length} IDs detected ${a.truncated?' · truncated':''}</span></summary>
 <p class="raw">${esc(a.answer)}</p>
 <div class="tags">${a.ids.map(id=>link(id,{paper:id},'tag blue')).join('')}</div>
 <p>Bracketed IDs · ${a.bracketed.length}<br>Possible reference errors · ${esc(a.possibleMalformed.join(', ')||'none flagged')}<br>IDs outside the supplied set · ${esc(a.invalid.join(', ')||'none detected')}<br>Input / output tokens · ${a.inputTokens} / ${a.outputTokens}</p></details>`}).join('')}
 ${takeaway('The first two answers test the ranking. The last two use the same reports in the same order, with paths shown only in the third. Paths add context and tokens. Four exploratory questions and no human ratings cannot establish a quality advantage.')}
 <div class="actions"><a href="data/pilot.json" download class="secondary">Raw pilot data</a><a href="downloads/qualitative-study.md" class="secondary" download>Evaluation protocol</a><a href="downloads/pilot.md" download class="secondary">Run notes</a></div></section>`
}
function lab(){
 const rows=narrow(data,state),q=labQuery(),run=retrieve(rows,graph,q),path=run.bridges[0];
 return `<div class="wrap pad">${heading('Graph lab','What does the graph add?','Ask a question to compare keyword ranking with graph-assisted retrieval. Both searches start with the same filtered records.')}
 <div class="switch">${link('Try a query',{tab:''},state.tab?'':'on')}${link('GraphRAG pilot',{tab:'pilot'},state.tab?'on':'')}</div>
 ${state.tab?pilotView():`<section class="ask"><form data-form="ask"><input aria-label="Research question" value="${esc(q)}" maxlength="450" required><button class="primary">Compare results</button></form>
 <div class="examples">${examples.filter(x=>x!==q).map(x=>link(x,{ask:x})).join('')}</div></section>
 <div class="split"><div><b>${nouns(rows.length)} in view</b> · Up to 5 per method</div><button data-filter class="secondary">${icon('sliders')} Filter evidence</button></div>
 ${state.filters?`<div class="filters">${['domain','method','persona','year','publisher','type','status','scope','author'].map(k=>field(k,rows)).join('')}</div>`:''}${active()}
 <div class="lab-summary"><h2>${run.stats.overlap} in common · ${run.stats.added} added by the graph</h2>
 ${path?`<div class="path">${link(path.from,{paper:path.from})}<span>${esc(path.label)}</span>${link(path.to,{paper:path.to})}</div>`:''}
 <p>${esc(run.summary)}</p><p class="note">${esc(run.warning)}</p>
 <div class="actions"><button class="secondary" data-packet>Download comparison & prompts</button>${link('See actual model responses',{tab:'pilot'},'primary')}</div></div>
 <p class="note">Live results use a deterministic summary of catalogue notes. The graph follows shared method and persona tags. These edges are inferred, not citations. The pilot runs a language model on saved questions.</p>
 <div class="dual">${[['lexical','Keyword search','BM25 ranks records by matching words.'],['expanded','Graph-assisted search','A shared tag can bring a different report into the top five.']].map(([key,t,d])=>`<section><h2>${t}</h2><p>${d}</p>${run[key].map(h=>hit(h,run)).join('')||'<p>No matching reports. Try a broader query or reset the filters.</p>'}</section>`).join('')}</div>
 <p><a download href="downloads/retrieval.md">Retrieval method</a> · <a href="data/graph.json" download>Source graph</a></p>`}</div>`;
}
function about(){
 return `<div class="wrap narrow pad prose">${heading('Review methods','How the atlas was built','Ioannis Tzachristas and Constantinos Antoniou · Technical University of Munich')}
 <p>We study when information about a particular person changes what a language model predicts about travel or road behavior. A persona might come from an authored profile, an observed trip history or an inferred preference. Identifying which of these was supplied is the first step in interpreting a result.</p>
 ${area('Working review','As of 10 November 2026, 683 retained title groups still required assessment. None of the 181 catalogue entries has been verified by a human. The 64 provisional recommendations include 52 core, eight boundary and four minimal-history entries.')}
 <h2>Search and eligibility</h2><p>We used public OpenAlex, TRID, arXiv, web and citation searches. We omitted Scopus and Web of Science. The broad arXiv search is incomplete, web rankings are bounded and further citation follow-up is pending. We considered English-language primary reports in which a generative language model uses person-specific information to produce or help produce a transportation response.</p>
 <p>The collection records AI-assisted assessments. A family may cover several reports. Two unrelated models can also share a name. Both authors coauthored the LLM-PDM report and an independent assessment of it remains outstanding.</p>
 <h2>Reading the charts</h2>${Object.keys(meta.metadata).filter(k=>['publishers','years','authors','versions','provenance'].includes(k)).map(k=>`<p>${esc(meta.metadata[k])}</p>`).join('')}
 <h2>What the graph can tell us</h2><p>Report nodes link to source URLs and inferred tags for methods and persona sources. These connections support browsing across tasks. There are no verified paper-to-paper citation edges. The local GraphRAG pilot uses this graph to retrieve records before generation. It does not reproduce the community summarization approach described in ${ext('https://arxiv.org/abs/2404.16130','Edge et al. (2024)')}.</p>
 <p>The review itself used no GraphRAG to decide eligibility. The experimental comparison is a later teaching and evaluation tool. No improvement in answer quality has been established.</p>
 <h2>Read and reuse</h2><div class="downloads">${[['downloads/manuscript.pdf','Ten-page review · author draft'],['downloads/search.pdf','Executed searches and screening'],['visuals/graphical-abstract.pdf','Graphical abstract'],['visuals/research-mind-map.pdf','Research map'],['downloads/persona-atlas-visual-guide.pdf','Four illustrated lessons'],['data/evidence.json','Evidence records'],['data/catalogue_metadata.json','Bibliographic metadata'],['data/graph.json','Graph and provenance'],['downloads/qualitative-study.md','Qualitative evaluation design']].map(([u,t])=>`<a href="${u}" target="_blank">${t}</a>`).join('')}</div>
 </div>`
}
function detail(r){
 const src=[...new Set([r.meta.url,r.sourceUrl,...(r.sourceUrls||[])].filter(x=>safeUrl(x)))];
 const assoc=data.filter(v=>v!==r).map(v=>({r:v,x:[...v.methods,...v.personaSources].filter(a=>r.methods.includes(a)||r.personaSources.includes(a))})).filter(v=>v.x.length).sort((a,b)=>b.x.length-a.x.length||Number(b.r.eligibleRecommendation)-Number(a.r.eligibleRecommendation)).slice(0,4);
 return `<p class="kicker">${esc(r.id)} · ${esc(pretty('type',r.type))} · ${r.year||'Undated'}</p><h2>${esc(r.title)}</h2>
 <p>${r.authors.map(a=>link(a,{view:'explore',author:a},'textlink',{})).join(', ')}</p>
 <p class="note">${esc([r.venue,r.publisher,r.host].filter((v,i,a)=>v&&a.indexOf(v)===i).join(' · '))}</p>
 <div class="tags">${status(r)} ${tag(pretty('scope',r.scope))} ${tag(pretty('domain',r.domain))}</div>
 <div class="actions">${src.map((s,i)=>ext(s,i?'Source '+(i+1):'Open source')).join(' ')}
 <button class="secondary" data-compare="${r.id}">${compared().includes(r.id)?'Remove from comparison':'Add to comparison'}</button>
 ${compared().length>1?link('Compare now',{show:'yes',paper:''},'primary'):''}</div>
 <h3>What was assessed?</h3><p>${esc(r.summary||'No assessment summary yet.')}</p>
 <p class="note">AI-assisted assessment · Human verification pending</p>
 ${['methods','personaSources','models'].map((k,i)=>`<h4>${['Inferred methods','Inferred persona sources','Model mentions'][i]}</h4><div class="tags">${(r[k]||[]).map(v=>link(pretty(['method','persona','model'][i],v),{view:'explore',[['method','persona','model'][i]]:v},'tag blue',{})).join('')||'Not coded'}</div>`).join('')}
 <h3>Evidence and limitations</h3>${[...new Set([...(r.appraisal?.notes||[]),...(r.assessmentNotes||[])])].map(a=>`<p>${esc(a)}</p>`).join('')||'Awaiting appraisal.'}
 <p><b>Version</b> · ${esc(r.version||r.meta.version||'Unconfirmed')}</p>
 <p><b>Source location</b> · ${esc(r.evidenceLocations?.join(' · ')||'Pending')}</p>
 <p class="note">${esc(r.meta.provenance)}</p>
 ${r.meta.possiblePublication?`<p>Possible later publication · ${ext(r.meta.possiblePublication.url,r.meta.possiblePublication.title)}. Full-text comparison pending.</p>`:''}
 ${assoc.length?`<h3>Related by shared tags</h3>${assoc.map(({r,x})=>`<p>${link(r.title,{paper:r.id},'textlink')}<br><small>${x.map(v=>esc(pretty('method',v)===v?pretty('persona',v):pretty('method',v))).join(' · ')}</small></p>`).join('')}`:''}`
}
function comparing(){
 return `<p class="kicker">Evidence comparison</p><h2>How do the reports differ?</h2><div class="scroll"><table class="comparison"><tbody>
 ${[['Paper',r=>link(r.title,{paper:r.id,show:''})],['Authors & year',byline],['Outlet',r=>esc(r.venue||r.host)],['Assessment',status],['Methods',r=>r.methods.map(x=>esc(pretty('method',x))).join(', ')],['Persona sources',r=>r.personaSources.map(x=>esc(pretty('persona',x))).join(', ')],['Summary',r=>esc(r.summary)],['Appraisal',r=>esc(r.appraisal?.notes?.join(' '))],['Version',r=>esc(r.version)],['Evidence',r=>ext(r.sourceUrl||r.meta.url,'Source')+' '+esc(r.evidenceLocations?.join(' · '))],['Selected',r=>`<button data-compare="${r.id}">Remove</button>`]].map(([t,f])=>`<tr><th>${t}</th>${compared().map(get).map(r=>`<td>${f(r)||'Not coded'}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`
}
let lastView='',lastFocus;
function show(){
 const q=Object.fromEntries(new URLSearchParams(location.hash.slice(1))),view=q.view==='methods'?'map':q.view==='library'?'explore':q.view||'home';
 if(q.methods&&!q.method)q.method=q.methods.replaceAll(',','|');
 delete q.methods;
 state={...q,view};
 if(state.list==='timeline'&&!['oldest','newest'].includes(state.sort))state.sort='oldest';
 if(state.view==='map'&&state.branch&&!state.panel)state.panel='overview';
 const next=JSON.stringify([view,state.page,state.step,state.panel,state.tab]);
 const open=get(state.paper)||state.show&&compared().length>1;
 $('header nav').innerHTML=Object.entries(views).map(([v,n])=>nav(v,n,(view==='learn'?'home':view)===v?'on':'',v==='map'||v==='lab'?{status:pos}:{})).join('');
 document.title=(views[view]|| (view==='learn'?'Guided tour':'Methods'))+' · Persona Atlas';
 const render=({home,explore:papers,map:research,trends,lab,learn,about})[view];
 root.innerHTML=typeof render==='function'&&Object.hasOwn({home,explore:papers,map:research,trends,lab,learn,about},view)?render():home();
 if(open){
  if(!dialog.open){lastFocus=document.activeElement;dialog.showModal()}
  dialog.classList.toggle('wide',!get(state.paper));
  dialog.innerHTML='<button data-close class="close" aria-label="Close">'+icon('close')+'</button>'+(get(state.paper)?detail(get(state.paper)):comparing());
  dialog.scrollTop=0;dialog.querySelector('button').focus({preventScroll:true});
 }else if(dialog.open){dialog.close();if(lastFocus?.isConnected)lastFocus.focus({preventScroll:true})}
 if(next!==lastView&&!open)window.scrollTo(0,0);
 lastView=next;
}
function set(p){location.hash=url(p)}
document.addEventListener('click',e=>{
 if(e.target.closest('.skip')){e.preventDefault();root.focus();return}
 const b=e.target.closest('button');
 if(e.target===dialog){const a=dialog.getBoundingClientRect();if(e.clientX<a.left||e.clientX>a.right||e.clientY<a.top||e.clientY>a.bottom)set({paper:'',show:''})}
 if(!b)return;
 const x=b.dataset;
 if(x.go)location.hash=url({view:x.go},{});
 if('close' in x)set({paper:'',show:''});
 if('filter' in x)set({filters:state.filters?'':'1'});
 if(x.compare){
  const res=toggleComparison(compared(),x.compare);
  if(res.limit){if(dialog.open)dialog.querySelector('.actions').insertAdjacentHTML('beforeend','<small>Three selected. Remove a report first.</small>');else toast('Compare up to three reports. Remove one first.')}
  else set({compare:res.ids.join(','),show:res.ids.length<2?'':state.show});
 }
 if(x.export){
  const rows=narrow(data,state);
  downloads('atlas-selection.'+x.export,x.export==='csv'?exportRows(rows):JSON.stringify({snapshot:db.metadata.sourceCutoff,warning:db.metadata.verification,filters:filtersFor(state.view),records:rows},null,2),x.export==='csv'?'text/csv':'application/json')
 }
 if('matrix' in x){
  const rows=narrow(data,state),cells=tax.methods.flatMap(m=>tax.personaSources.map(t=>association(rows,m.id,t.id)));
  downloads('method-persona.csv',[[...Object.keys(cells[0])],...cells.map(c=>Object.values(c))].map(row=>row.map(csvCell).join(',')).join('\r\n'),'text/csv');
 }
 if('packet' in x){
  const run=retrieve(narrow(data,state),graph,labQuery());
  downloads('retrieval-comparison.json',JSON.stringify({snapshot:db.metadata.sourceCutoff,filters:filtersFor('lab'),...run},null,2),'application/json')
 }
});
dialog.addEventListener('cancel',e=>{e.preventDefault();set({paper:'',show:''})});
document.addEventListener('change',e=>{const k=e.target.dataset.field;if(k)set({[k]:e.target.value,page:'',cell:'',list:k==='sort'&&!['newest','oldest'].includes(e.target.value)?'':state.list})});
document.addEventListener('submit',e=>{e.preventDefault();const field=e.target.dataset.form==='ask'?'ask':'q';set({[field]:e.target.querySelector('input').value.trim(),page:''})});
async function init(){
 const load=async file=>{const r=await fetch('data/'+file+'.json');if(!r.ok)throw Error(file);return r.json()};
 [db,graph,meta,pilot]=await Promise.all(['evidence','graph','catalogue_metadata','pilot'].map(load));
 tax=db.taxonomy;data=attach(db.records,meta);positive=data.filter(r=>r.eligibleRecommendation);
 window.addEventListener('hashchange',show);show();
}
init().catch(err=>{root.innerHTML='<div class="wrap pad"><h1>The collection could not load</h1><p>Refresh the page or open the portable offline edition.</p></div>';console.error(err)});
