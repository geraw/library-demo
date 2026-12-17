"""Read frozen Stage 1.6 artifacts and emit supplemental observations to stdout.

Request order and HTTP status are reconstructed from server logs. No response
body or runtime exception is inferred from the absence of a server request.
"""
import sys,json,pathlib,re,collections as c,hashlib,types,datetime,os
from urllib.parse import urlsplit,unquote
F=pathlib.Path(__file__).resolve().parents[2]; P=F.parents[1]
sys.path[:0]=[str(F/'full_15_fault_reassessment/scripts')]
sys.modules['sut_launcher']=types.ModuleType('sut_launcher')
import evaluate_selected_ensemble_v4 as ev
import fault_pipeline_adapter as body
import replay_driver as rd
r=lambda p:json.loads(p.read_text(encoding='utf-8'))
j=[json.loads(s) for s in (F/'stage1_6/data/attempts.jsonl').read_text().splitlines()]
rec={x['key']:x for x in j if x['type']=='RESULT'}
la=[x for x in j if x['type']=='LAUNCH']
d=F/'stage1_5_fresh_populations/data'
prov=r(d/'fresh_population_provenance.json')['pools']
pools=[r(d/f'pools_fresh/pool_{i}.json') for i in range(8)]
nat=[t for i in range(10) for t in r(d/f'natural_lean/natural_batch{i}.json')]
h=lambda t:hashlib.sha256(json.dumps(t,sort_keys=True).encode()).hexdigest()[:16]
raw=lambda t:[e for e in t if e.get('data',{}).get('lib')=='REST']
def opts(t):
    o=ev.sfa.TraceObserver(t)
    return {**{f:1 for f in ev.FAULTS},**{f:len(body.find_precondition_pairs(t,body.FAULT_SPECS[f])) for f in ev.BODY_FAULTS},
    **{f:len(ev.FINDERS_V4[f](o)) for f in ev.STATE_FAULTS_V4},
    **{f:len(getattr(ev.b456,'find_'+f.lower()+'_candidates')(o)) for f in ev.B456_FAULTS},'C2':0}
tr={h(t):raw(t) for t in nat+[t for p in pools for t in p]}
op={k:opts(t) for k,t in tr.items()}
poolids={k for p in prov for k in p['trace_hashes']}
origins={k:'natural' for k in map(h,nat)}
origins.update({k:o for p in prov for k,o in zip(p['trace_hashes'],p['origins'])})
selected=set();openc=c.Counter(); focus=c.defaultdict(list)
ansi=re.compile(r'\x1b\[[0-9;]*m'); req=re.compile(r'"([A-Z]+) (\S+) HTTP/[^"]+" (\d{3})')
logdir=P/'reliability_logs'
logs=sorted((s.stat().st_mtime,s) for s in logdir.glob('*pid*_port*.log') if la[0]['time']-2<=s.stat().st_mtime<=j[-1]['time']+2)
def pair(f):
    family=ev.FAULTS[f][0] if f in ev.FAULTS else body.FAULT_SPECS[f]['family'] if f in ev.BODY_FAULTS else ev.FAULT_FAMILY_V4[f] if f in ev.STATE_FAULTS_V4 else 'literature_v003'
    return family+('_baseline' if family=='literature_v003' else '_healthy'),family+'_'+f
def norm(path):
    return re.sub(r'\d+','0',re.sub(r'@\{[A-Z]+\d+\}','0',unquote(path).split('?')[0]))
def reconstruct(t,rows):
    mapping={}; post={}; stopped=None; mismatches=[]
    for i,e in enumerate(t):
        z=e['data']; m=z['method']; u=z['url']; params=z.get('parameters') or {}
        bind=rd.ENTITY_TYPE_BY_PATH.get(urlsplit(u).path)
        ident=bind+str(params['id']) if bind and 'id' in params else None
        try:
            rd.build_full_url(m,u,'http://local',params,mapping)
            if z.get('body'):rd.substitute(json.loads(z['body']),mapping)
        except Exception as ex:
            k=str(ex).rsplit(': ',1)[-1]
            stopped=(i,m,urlsplit(u).path,type(ex).__name__,k,post.get(k),str(ex));break
        if i>=len(rows): break
        method,path,status=rows[i]
        if (method,norm(path))!=(m,norm(urlsplit(u).path)):
            return ('route_mismatch',i,method,path,m,u),mismatches
        expected=z.get('expectedResponseCodes') or []
        if status not in expected:mismatches.append((i,m,urlsplit(u).path,status,expected))
        if ident and m=='POST':
            post[ident]=(i,status,expected)
            if status==201:mapping[ident]=1
    if stopped and stopped[0]==len(rows): return stopped,mismatches
    if len(rows)==len(t) and not stopped:return None,mismatches
    return ('unexplained_prefix',len(rows),len(t),stopped),mismatches

expected=[]
for x in la:
    k=x['key']; p=int(k.split('_')[1]); ix=json.loads(k.split('|')[1]); hs=[prov[p]['trace_hashes'][i] for i in ix]
    selected.update(hs)
    for f in ev.FAULTS:
        for i,hh in zip(ix,hs):
            expected.extend((x['number'],p,i,hh,f,side,variant) for side,variant in enumerate(pair(f)))
    for fs in [ev.BODY_FAULTS,ev.STATE_FAULTS_V4,ev.B456_FAULTS]:
        for i,hh in zip(ix,hs):
            for f in fs:
                if op[hh][f]: expected.extend((x['number'],p,i,hh,f,side,variant) for side,variant in enumerate(pair(f)))
    for f in op[hs[0]]:
        if any(op[hh][f] for hh in hs):openc[f]+=1

bad=c.Counter(); badexamples=[]; emp={}
cursor=0; missing=[]
for pos,slot in enumerate(expected):
    if cursor>=len(logs):break
    ts,path=logs[cursor]
    if path.name.split('_pid')[0]!=slot[-1] and pos+1<len(expected) and path.name.split('_pid')[0]==expected[pos+1][-1] and len(missing)<len(expected)-len(logs):
        missing.append(slot);continue
    cursor+=1
    n,p,i,hh,f,side,variant=slot
    if path.name.split('_pid')[0]!=variant:
        bad['variant']+=1
        if len(badexamples)<8:badexamples.append((n,path.name,variant,ts))
    rows=[(m,u,int(s)) for m,u,s in req.findall(ansi.sub('',path.read_text(encoding='utf-8',errors='replace')))]
    if rows[:3]!=[('GET','/users',200),('POST','/reset',200),('GET','/users',200)]:
        bad['setup']+=1
        if len(badexamples)<8:badexamples.append((n,path.name,'setup',rows[:4]))
    stopped,mm=reconstruct(tr[hh],rows[3:])
    if stopped and not isinstance(stopped[0],int):
        bad[stopped[0]]+=1
        if len(badexamples)<8:badexamples.append((n,path.name,stopped))
    emp[n,f,hh,side]=(stopped,mm,path.name)
if bad or cursor != len(logs) or len(missing) != len(expected)-len(logs):
    raise RuntimeError((bad,badexamples,missing))

supplemental=[]; failures=[]; original_detections=0
for x in la:
    n=x['number']; key=x['key']; p=int(key.split('_')[1])
    indices=json.loads(key.split('|')[1])
    record=rec[key]['result']
    saved=r(pathlib.Path(x['output_path']))
    for field in ('status_by_fault','fault_evidence','notes'):
        if saved[field]!=record[field]:
            raise RuntimeError(f"Journal/output mismatch: {n}, {field}")
    original_detections+=sum(v=='DETECTED' for v in record['status_by_fault'].values())
    for f, status in record['status_by_fault'].items():
        observed=0
        for i in indices:
            digest=prov[p]['trace_hashes'][i]
            healthy=emp.get((n,f,digest,0)); faulty=emp.get((n,f,digest,1))
            if healthy and not faulty and (n,p,i,digest,f,1,pair(f)[1]) in missing:
                failures.append(dict(launch=n,pool=p,index=i,trace_hash=digest,fault=f,
                                     healthy=healthy[0],faulty_log_missing=True,status=status))
                observed+=1
            if not healthy or not faulty or not (healthy[0] or faulty[0]):
                continue
            observed+=1
            failures.append(dict(launch=n,pool=p,index=i,trace_hash=digest,fault=f,
                                 healthy=healthy[0],faulty=faulty[0],logs=[healthy[2],faulty[2]],status=status))
            if status!='REPLAY_ERROR':
                continue
            if f in ('F1','F6'):
                end=min(arm[0][0] if arm[0] else len(tr[digest]) for arm in (healthy,faulty))
                hm={row[0] for row in healthy[1]}
                matches=[row for row in faulty[1] if row[0]<end and row[0] not in hm and (
                    (f=='F1' and row[1:]==('POST','/loans',400,[201])) or
                    (f=='F6' and row[1]=='DELETE' and row[2].startswith('/loans/') and row[3:]==(500,[200])))]
                if matches:
                    supplemental.append(dict(launch=n,pool=p,index=i,trace_hash=digest,fault=f,
                                             kind='common_prefix_status_differential',observations=matches,
                                             healthy_log=healthy[2],faulty_log=faulty[2]))
            if f=='C3' and not healthy[0] and faulty[0] and faulty[0][5]:
                bodytext=(logdir/faulty[2]).read_text(encoding='utf-8',errors='replace')
                created=re.findall(r"Added new book: \{'id': (\d+), 'title': '([^']*)'",bodytext)
                repeated={book:sorted({title for i,title in created if i==book}) for book,_ in created}
                collision={i:titles for i,titles in repeated.items() if len(titles)>1}
                supplemental.append(dict(launch=n,pool=p,index=i,trace_hash=digest,fault=f,
                                         kind='faulty_only_abort',colliding_book_ids=collision,
                                         healthy_log=healthy[2],faulty_log=faulty[2]))
        if observed!=record['fault_evidence'][f]['trace_status_counts'].get('REPLAY_ERROR',0):
            raise RuntimeError(f"Failure count mismatch: {n} {f}")
assert original_detections==434
print(json.dumps(dict(original_confirmed_detections=original_detections,expected_logs=len(expected),
                       matched_logs=cursor,missing_logs=missing,failures=failures,supplemental=supplemental)))

