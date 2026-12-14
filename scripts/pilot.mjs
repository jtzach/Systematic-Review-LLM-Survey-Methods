// Run from the repository root with Node 20+ and the local, already-installed Ollama model.
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { deepStrictEqual, ok } from 'node:assert/strict';
import { retrieve } from '../site/retrieval.mjs';

const questions = [
  'Compare observed histories in road users and human mobility.',
  'How do driving style and past behavior guide predictions?',
  'Which experiments prove that lower fares caused passengers to switch from cars to buses?',
  'How do observed travel histories differ from driving agents’ own memories?'
];
const arms = ['lexical','reranked','expanded'];
const model='qwen3.5:2b';
const digest='53a3cb30c58c8971d650fd15e50fabe4e72bd40dcbf25fa08371460e49ee0b05';
const settings={think:false,stream:false,options:{temperature:0,seed:7062,num_ctx:4096,num_predict:300}};
const hash=v=>createHash('sha256').update(v).digest('hex');
const root=new URL('../',import.meta.url);
const read=name=>readFileSync(new URL(name,root),'utf8').replace(/\r\n/g,'\n');
const source=read('data/evidence.json'), graphBuffer=read('data/graph.json');
const {metadata,records}=JSON.parse(source);
const graph=JSON.parse(graphBuffer);
const subset=records.filter(r=>r.status==='eligible-recommendation');
const scope='Unenriched assessment records with eligible-recommendation status, all scopes';
const notice='Illustrative local model outputs from provisional catalogue notes. No human evaluation or proof of retrieval quality. Verify every claim in the source.';
const file=new URL('data/pilot.json',root);
const inputs={evidence:hash(source),graph:hash(graphBuffer),retrieval:hash(read('site/retrieval.mjs'))};
const suffix='Answer directly in one plain English paragraph of 60–85 words. NO JSON, headings or lists. Place source IDs in square brackets after each claim. State when the data are insufficient. Do not copy the question or prompt.';
const shared={model,modelDigest:digest,settings,scope,sourceCutoff:metadata.sourceCutoff,k:5,n:subset.length,notice,inputs,suffix};
function diagnose(answer,ids) {
  // Any ID-like token is checked, including those outside brackets. No entailment is implied.
  const cited=[...new Set(answer.toUpperCase().match(/\b[A-Z]{2,12}\d{2,8}\b/g)||[])];
  const invalid=cited.filter(id=>!ids.includes(id));
  const uncited=ids.filter(id=>!cited.includes(id));
  const bracketed=[...new Set([...answer.toUpperCase().matchAll(/\[([^\]]+)\]/g)]
    .flatMap(m=>m[1].match(/\b[A-Z]{2,12}\d{2,8}\b/g)||[]))];
  // Surface possible broken IDs for review without silently treating them as correctly cited.
  const possibleMalformed=[...new Set(answer.match(/\b(?:(?:road|travel|root|new|rec|traveler)[ -]+\d{2,8}|[a-z]{3,30}[ -]+0\d{3,7})\b/gi)||[])];
  return {cited,invalid,uncited,bracketed,possibleMalformed};
}
async function local(path,body) {
  const res=await fetch('http://127.0.0.1:11434/api/'+path,{
    redirect:'error',signal:AbortSignal.timeout(240000),
    ...(body ? {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})
  });
  if(!res.ok) throw Error('Local Ollama HTTP '+res.status);
  const json=await res.json();
  if(json.error) throw Error(json.error);
  return json;
}
function prepare(question,i) {
  const r=retrieve(subset,graph,question,shared.k);
  const plan={id:'Q'+(i+1),question,bridges:r.bridges};
  for(const name of arms){
    const hits=name==='lexical'?r.lexical:r.expanded;
    ok(hits.length===shared.k);
    const prompt=r.prompts[name]+'\n\n'+suffix;
    plan[name]={ids:hits.map(h=>h.id),prompt,promptHash:hash(prompt)};
  }
  return plan;
}
function validate(saved,finished=false) {
  for(const [key,val] of Object.entries(shared)) deepStrictEqual(saved[key],val,key);
  ok(saved.questions.length && saved.questions.length<=questions.length);
  if(finished) deepStrictEqual(saved.questions.length,questions.length);
  for(const [i,row] of saved.questions.entries()){
    const expected=prepare(questions[i],i);
    for(const key of ['id','question','bridges']) deepStrictEqual(row[key],expected[key]);
    for(const name of arms) {
      const arm=row[name];
      for(const key of ['ids','promptHash']) deepStrictEqual(arm[key],expected[name][key]);
      ok(arm.answer?.length && !arm.answer.includes('<think>') && arm.answerHash===hash(arm.answer));
      ok(arm.inputTokens>0 && arm.outputTokens>0 && arm.inputTokens+arm.outputTokens<=settings.options.num_ctx);
      for(const [k,v] of Object.entries(diagnose(arm.answer,arm.ids))) deepStrictEqual(arm[k],v);
    }
  }
  console.log('Checked',saved.questions.length,'questions across',arms.length,'conditions.');
}
async function run(){
  const localModel=(await local('tags')).models.find(m=>m.name===model);
  if(localModel?.digest!==digest) throw Error('The required local model is absent or different. No pull attempted.');
  const saved={...shared,modelDigest:localModel.digest,ollamaVersion:(await local('version')).version,questions:[]};
  if(process.argv.includes('--resume') && existsSync(file)){
    const old=JSON.parse(readFileSync(file));
    validate(old);
    deepStrictEqual(old.modelDigest,saved.modelDigest);
    deepStrictEqual(old.ollamaVersion,saved.ollamaVersion);
    saved.questions=old.questions;
  }
  for(const [i,question] of questions.entries()){
    if(i<saved.questions.length) continue;
    const plan=prepare(question,i);
    const row={id:plan.id,question,bridges:plan.bridges};
    for (const name of arms) {
      const {prompt,promptHash,ids}=plan[name];
      const result=await local('generate',{model,...settings,prompt});
      const answer=result.response?.trim();
      ok(answer && result.done && result.model===model && !result.thinking,'Local generation incomplete or unexpected thinking output');
      const arm={ids,answer,...diagnose(answer,ids),inputTokens:result.prompt_eval_count,
        outputTokens:result.eval_count,truncated:result.done_reason==='length',promptHash,answerHash:hash(answer)};
      row[name]=arm;
      console.log(plan.id,name,arm.inputTokens,arm.outputTokens,'tokens,',(result.total_duration/1e9).toFixed(2),
        's. Invalid IDs:',arm.invalid,'Uncited IDs:',arm.uncited,'Truncated:',arm.truncated);
    }
    saved.questions.push(row);
    validate(saved);
    writeFileSync(file,JSON.stringify(saved,null,2)+'\n');
  }
}
if(process.argv.includes('--run')) await run();
else {
  const saved=JSON.parse(readFileSync(file));
  if(process.argv.includes('--refresh-diagnostics')){
    for(const row of saved.questions) for(const key of arms){
      Object.assign(row[key],diagnose(row[key].answer,row[key].ids));
    }
    validate(saved,true);
    writeFileSync(file,JSON.stringify(saved,null,2)+'\n');
  } else validate(saved,true);
}
