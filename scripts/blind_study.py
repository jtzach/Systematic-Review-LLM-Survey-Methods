"""Create local, method-masked evaluation materials. No network or model calls.

Run this coordinator-only utility from an unmodified trusted checkout.
See docs/qualitative-study.md for scope, scoring and interpretation.
"""
import argparse
import csv
import hashlib
import hmac
import json
from pathlib import Path
import re
import secrets
import subprocess

ROOT = Path(__file__).resolve().parents[1]
ARMS = ('lexical', 'reranked', 'expanded')
REPLAY = """
import {readFileSync} from 'node:fs';
import {retrieve} from './site/retrieval.mjs';
const read = p => JSON.parse(readFileSync(p, 'utf8'));
const records=read('data/evidence.json').records.filter(r=>r.status==='eligible-recommendation');
const graph=read('data/graph.json');
const {questions,k}=JSON.parse(readFileSync(0,'utf8'));
const packets=questions.map(question=>retrieve(records,graph,question,k).prompts);
process.stdout.write(JSON.stringify({n:records.length,packets}));
"""
RATINGS = ['task','answer_code','grounding','coverage','transfer','provenance','failures',
           'supporting_or_missing_fact','source_id_and_location','why_this_matters','possible_unmasking']
CLAIMS = ['task','answer_code','claim_excerpt','report_id_as_cited','location_as_cited',
          'checked_version_and_location','primary_source_verdict','reason_or_correction']
RELEVANCE = ['task','report_id','relevance','version_and_location','reason','availability']
DELIBERATION = ['task','most_useful_or_tie','least_useful_or_tie','specific_useful_connection',
                'specific_misleading_connection','evidence_and_limitations']


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def read(path):
    return path.read_text(encoding='utf-8-sig')


def check(pilot):
    # Reconstruct the exact retrieval evidence, including which passages were seen.
    for name, file in [('retrieval', 'site/retrieval.mjs'), ('evidence', 'data/evidence.json'),
                       ('graph', 'data/graph.json')]:
        text = read(ROOT / file)
        possible = {digest(text), digest(text.replace('\n','\r\n'))}
        require(pilot['inputs'][name] in possible, 'Input mismatch in '+file)
    rows = pilot['questions']
    require(rows and len({r['id'] for r in rows}) == len(rows), 'No questions or repeated ID')
    questions = [r['question'] for r in rows]
    require(len(set(questions)) == len(rows), 'Repeated question')
    require(all(re.fullmatch(r'[A-Za-z0-9_-]+',r['id']) for r in rows),'Unsafe question identifier')
    result = subprocess.run(['node','--input-type=module','-e',REPLAY],cwd=ROOT,
                            input=json.dumps({'questions':questions,'k':pilot['k']}),
                            encoding='utf-8',capture_output=True,check=True)
    data = json.loads(result.stdout)
    require(data['n'] == pilot['n'] and len(rows)==len(data['packets']),'Candidate count mismatch')
    for row, packets in zip(rows,data['packets']):
        instructions = set()
        for arm in ARMS:
            rec = row[arm]
            require(rec['answer'].strip() and digest(rec['answer']) == rec['answerHash'],'Answer mismatch')
            suffix = '\n\n'+pilot['suffix'] if pilot.get('suffix') else ''
            require(digest(packets[arm]+suffix) == rec['promptHash'],'Prompt mismatch. Restore the frozen inputs.')
            header, raw = packets[arm].rsplit('\n',1)
            instructions.add(header)
            packet = json.loads(raw)
            require(packet['question'] == row['question'],'Question mismatch')
            ids = [r['id'] for r in packet['reports']]
            require(ids == rec['ids'] and len(set(ids)) == len(ids), 'Evidence IDs mismatch')
        require(len(instructions) == 1, 'Instruction mismatch')
        require(row['expanded']['ids']==row['reranked']['ids'],'The matched path ablation changed the evidence')
    return data['packets']


def table(dest, header, rows):
    with dest.open('x',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(header)
        for row in rows:
            require(len(row)<=len(header), 'Invalid form width')
            writer.writerow([*row, *(['']*(len(header)-len(row)))])


def put(dest,content):
    with dest.open('x',encoding='utf-8',newline='\n') as f:
        f.write(content)


def build(pilot_path, output, reviewers=2, seed_file=None):
    require(1<=reviewers<=50, 'Select one to fifty reviewer slots')
    require(not output.exists(), 'Choose a new directory. No existing files will be overwritten.')
    require((ROOT/'.tmp').resolve() in output.resolve().parents,
            'Use an unused folder inside this checkout’s .tmp to avoid public build paths.')
    seed = read(seed_file).strip() if seed_file else secrets.token_hex(32)
    require(re.fullmatch('[a-f0-9]{64}',seed), 'Expected a private 64-character hexadecimal seed')
    original = read(pilot_path)
    pilot = json.loads(original)
    packets = check(pilot)
    rows = pilot['questions']
    cases = {r['id']:r for r in rows}
    submitted = {r['id']:p for r,p in zip(rows,packets)}
    def key(*values):
        return hmac.new(bytes.fromhex(seed),json.dumps(values).encode(),hashlib.sha256).hexdigest()
    guide = read(ROOT/'docs/qualitative-study.md').split('<!-- reviewer start -->')[1].split('<!-- reviewer end -->')[0].strip()
    require(len(guide)>500,'Scoring instructions missing')
    output.mkdir(parents=True,exist_ok=False,mode=0o700)
    private = output/'coordinator_only'
    private.mkdir(mode=0o700)
    put(private/'seed.txt',seed+'\n')
    put(private/'pilot.json',original)
    suffix = '\n\n'+pilot['suffix'] if pilot.get('suffix') else ''
    exact = {q:{arm:packet+suffix for arm,packet in arms.items()} for q,arms in submitted.items()}
    put(private/'prompts.json',json.dumps(exact,ensure_ascii=False,indent=2)+'\n')
    put(output/'PRIVATE.txt','Coordinator workspace. Keep this folder and its allocation files private. No human ratings have been recorded.\n')
    codes=set()
    allocation=[]
    for n in range(1,reviewers+1):
        person = f'R{n:02}'
        folder = output/person
        folder.mkdir(mode=0o700)
        put(folder/'READ_FIRST.md',guide+'\n')
        relevant,ratings,claims,choices=[],[],[],[]
        answers,pool=[],[]
        for j,qid in enumerate(sorted(cases,key=lambda q:key(person,'order',q)),1):
            task='T%03d'%j
            row=cases[qid]
            question=row['question']
            answers.append(f'{task}   {question}\n')
            pool.append(f'{task}   {question}\n')
            choices.append([task])
            reports={}
            for arm in ARMS:
                for hit in json.loads(submitted[qid][arm].rsplit('\n',1)[1])['reports']:
                    base={k:v for k,v in hit.items() if k not in ('via','sourceEdge')}
                    require(base==reports.get(hit['id'],base),'Unequal text for a repeated report ID')
                    reports[hit['id']]=base
            for rid in sorted(reports,key=lambda r:key(person,qid,'pool',r)):
                relevant.append([task,rid])
                d=reports[rid]
                pool.append(f"{rid}   {d['title']}\nVersion   {d.get('version') or 'Unknown'}\n"
                            f"Source   {d.get('source') or 'Unavailable'}\n"
                            f"Locator   {d.get('location') or 'Unrecorded'}\n")
            arm_order=sorted(ARMS,key=lambda a:key(person,qid,'arm',a))
            for pos,arm in enumerate(arm_order,1):
                rec=row[arm]
                code='A'+key(person,qid,'code',arm)[:12].upper()
                require(code not in codes,'Code collision')
                codes.add(code)
                duplicate = lambda key: ' '.join(a for a in ARMS if a!=arm and row[a][key]==rec[key])
                allocation.append([person,task,code,pos,qid,arm,rec['promptHash'],rec['answerHash'],
                                   rec['inputTokens'],rec['outputTokens'],rec['truncated'],' '.join(rec['ids']),
                                   duplicate('promptHash'),duplicate('answerHash')])
                ratings.append([task,code])
                claims.append([task,code])
                answers.append(f'----- {code} -----\n'+rec['answer']+'\n')
            pool.append('='*62)
            answers.append('='*62)
        put(folder/'01_sources.txt','\n'.join(pool)+'\n')
        table(folder/'02_relevance.csv',RELEVANCE,relevant)
        put(folder/'03_answers.txt','\n'.join(answers)+'\n')
        table(folder/'04_ratings.csv',RATINGS,ratings)
        table(folder/'05_claims.csv',CLAIMS,claims)
        table(folder/'06_comparisons.csv',DELIBERATION,choices)
    table(private/'allocation.csv',['reviewer','task','answer_code','position','question_id','condition',
          'prompt_hash','answer_hash','input_tokens','output_tokens','truncated','report_ids',
          'same_prompt_as','same_answer_as'],allocation)
    manifest={'pilotSha256Lf':digest(original),'reviewerSlots':reviewers,'questions':len(rows),
              'answersPerReviewer':len(rows)*len(ARMS),'packetFiles':{
                  f.relative_to(output).as_posix():hashlib.sha256(f.read_bytes()).hexdigest()
                  for f in sorted(output.glob('R*/*'))}}
    put(private/'manifest.json',json.dumps(manifest,indent=2)+'\n')
    print(f"Prepared {reviewers} local packets for {len(rows)} questions and {len(codes)} coded answer slots. No scores entered.")


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True,help='Fresh folder under .tmp')
    p.add_argument('--pilot',type=Path,default=ROOT/'data/pilot.json')
    p.add_argument('--reviewers',type=int,default=2)
    p.add_argument('--seed-file',type=Path,help='Previous coordinator seed for exact replay')
    a=p.parse_args()
    build(a.pilot,a.out,a.reviewers,a.seed_file)
