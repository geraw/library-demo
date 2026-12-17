import collections,hashlib,itertools,json,random,sys
from pathlib import Path
from urllib.parse import urlsplit
p=Path(sys.argv[1]).resolve()
d=p/'stage3_0_replication/data'
sys.path.insert(0,str(p/'stage1_6_13/scripts'))
from population import eligibility,semantic_hash,trace_hash,FAILURE_HASHES
sys.path.insert(0,str(p/'full_15_fault_reassessment/scripts'))
import evaluate_selected_ensemble_v4 as v
from fault_pipeline_adapter import FAULT_SPECS,find_precondition_pairs
sys.path.insert(0,str(p/'stage1_6_recovery/scripts'))
from diagnostic_evaluator import f3_trigger_deletions
def read(x):return json.loads(x.read_text(encoding='utf-8-sig'))
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
def save(x,value):
 with x.open('x',encoding='utf-8') as f:json.dump(value,f,indent=2)
def probe(t):
 rs=[e for e in t if (e.get('data') or {}).get('lib')=='REST']; o=v.sfa.TraceObserver(rs)
 modeled=[e['data'] for e in rs]
 cand={k:fn(o) for k,fn in (v.FINDERS_V4|v.b456.FINDERS).items()}
 counts={k:len(c) for k,c in cand.items()}
 counts['B3']=sum(c['read_idx'] is not None for c in cand['B3'])
 counts.update({k:len(find_precondition_pairs(rs,spec)) for k,spec in FAULT_SPECS.items()})
 exp=[z.get('expectedResponseCodes',[]) for z in modeled]
 g=f3_trigger_deletions(rs,[x[0] if len(x)==1 else None for x in exp])
 counts['F3_strict']=sum(any(i<c['read_idx'] and hold==c['deleted_hold'] and b==c['book'] for i,hold,b in g) for c in cand['F3'])
 def pair(i):return o.write_param_key(i,'userId','USER'),o.write_param_key(i,'bookId','BOOK')
 loans=[(i,*pair(i)) for i in o.find('POST','/loans') if all(pair(i)) and exp[i]==[201]]
 holds=[(i,*pair(i),o.write_param_key(i,'id','HOLD')) for i in o.find('POST','/holds') if all(pair(i)) and exp[i]==[201]]
 returns=[(i,*o.path_keys(i)) for i in o.find('DELETE','') if '/loans/' in modeled[i]['url'] and len(o.path_keys(i))==2 and exp[i]==[200]]
 drops=[(i,*o.path_keys(i)) for i in o.find('DELETE','') if '/holds/' in modeled[i]['url'] and len(o.path_keys(i))==1 and exp[i]==[200]]
 counts['F1']=int(any(j<i and u==hu and b!=hb and h and o.alive_at(h,i) for i,u,b in loans for j,hu,hb,h in holds))
 counts['F6']=int(any(i<j<k and (u,b)==(ru,rb) and hb==b and hu!=u and h and o.alive_at(h,k) for i,u,b in loans for j,hu,hb,h in holds for k,ru,rb in returns))
 counts['B1']=0
 for i,a,b in loans:
  for j,u,b1,h1 in holds:
   if not(i<j and b==b1 and a!=u):continue
   for k,c,b2,h2 in holds:
    if not(i<k and b==b2 and c not in (a,u)):continue
    for r,ar,br in returns:
     if not(max(j,k)<r and (ar,br)==(a,b)):continue
     for s,h in drops:
      if not(r<s and h==h1):continue
      for q,vv,bb in loans:
       if not(s<q and (vv,bb)==(u,b)):continue
       for t0,uv,bv in returns:
        if not(q<t0 and (uv,bv)==(u,b)):continue
        for w,aw,bw in loans:
         if not(t0<w and aw==a and bw!=b):continue
         if any(w<x<y and hx==h2 and by==b and uy not in (a,u,c) for x,hx in drops for y,uy,by in loans):
          counts['B1']=1
 pairs={(u,b) for _,u,b in loans}|{(u,b) for _,u,b,_ in holds}
 behavior={'shared_book':any(u!=v and b==c for u,b in pairs for v,c in pairs),
           'user_multiple_books':any(u==v and b!=c for u,b in pairs for v,c in pairs),
           'return_then_different_book':any(i<j and u==v and b!=c for i,u,b in returns for j,v,c in loans),
           'same_book_reborrow':any(i<j and (u,b)==(v,c) for i,u,b in returns for j,v,c in loans),
           'multiple_hold_cancellations':len(drops)>=2,
           'book_delete_then_create':any(i<j and exp[i]==[200] and '/books/' in modeled[i]['url'] for i in o.find('DELETE','') for j in o.find('POST','/books')),
           'unfiltered_loan_read':any(not set(modeled[i].get('parameters',{}))&{'userId','bookId'} and not urlsplit(modeled[i]['url']).query for i in o.find('GET','/loans')),
           'relationship_release_then_read':any(i<j for i,*_ in returns+drops for j in o.find('GET',''))}
 shape=[(z['method'],urlsplit(z['url']).path.split('/')[1],z.get('expectedResponseCodes')) for z in modeled]
 entities={}
 for route in ('users','books','holds'):
  entities[route]=len({(z.get('parameters') or {}).get('id') for z in modeled
                       if z['method']=='POST' and urlsplit(z['url']).path=='/'+route
                       and z.get('expectedResponseCodes')==[201]}-{None})
 operation_types=len({(method,route) for method,route,_ in shape})
 return counts,behavior,hashlib.sha256(json.dumps(shape).encode()).hexdigest(),entities,operation_types
base=p/'stage1_6_13/data'; m=read(base/'population_manifest.json')
arch=set(read(base/'historical_trace_index.json')['fingerprints'])
arch.update(r['semantic_sha256'] for x in m['pools'] for r in x['trace_provenance'])
arch.update(r['semantic_sha256'] for r in read(p/'stage2_9/data/frozen_pools.json')['proposals'])
audit,label=eligibility()
seen=set(); metadata=[]; proposals=[]; groups={}
rng=random.Random(3005)
pools=[]
for j,depth in enumerate([80,120,120,80,80,120],1):
 name=f'batch_{j:02}_d{depth}'; fp=d/f'{name}.lean.json'; meta=read(d/f'{name}.meta.json')
 assert sha(fp)==meta['lean_sha256']
 metadata.append(meta)
 available=[]
 for i,t in enumerate(read(fp)):
  h=trace_hash(t); sh=semantic_hash(t); flags=audit(t); reasons=[]
  if h in FAILURE_HASHES:reasons.append('known_failure_hash')
  if sh in arch:reasons.append('historical_semantic_duplicate')
  if sh in seen:reasons.append('campaign_semantic_duplicate')
  if flags:reasons.append(label(flags))
  seen.add(sh)
  u={'batch':name,'batch_slot':i,'depth':depth,'trace_hash':h,'semantic_sha256':sh,'reasons':reasons,'eligibility_flags':flags,'length':len(t)}
  proposals.append(u)
  if not reasons:available.append((u,t))
 groups[name]=available
# Preserve acquisition batches as candidate pools, and keep every eligible slot.
for name,available in groups.items():
 if len(available)<5:continue
 pid='stage3_0_'+name
 pool=d/f'{pid}.json'
 save(pool,[t for _,t in available])
 combos=list(itertools.combinations(range(len(available)),5))
 selected=sorted(rng.sample(combos,min(64,len(combos))))
 pools.append(dict(id=pid,path=str(pool),sha256=sha(pool),eligible=len(available),provenance=[u for u,_ in available],candidate_memberships=selected,total_memberships=len(combos)))
save(d/'frozen_pools.json',dict(membership_seed=3005,proposals=proposals,pools=pools,acquisition=metadata))
# Fault-shaped probes run only after eligibility, pools and membership are frozen.
for proposal in proposals:
 trace=read(d/f"{proposal['batch']}.lean.json")[proposal['batch_slot']]
 proposal['opportunity'],proposal['behavior'],proposal['coarse_shape_sha256'],proposal['entities'],proposal['operation_types']=probe(trace)
base_rows=[probe(t) for b in m['pools'] for t in read(base/'pools'/b['file'])]
save(d/'static.json',dict(rows=proposals,baseline_opportunity=dict(collections.Counter(k for counts,_,_,_,_ in base_rows for k,b in counts.items() if b)),baseline_entity_means={k:sum(x[3][k] for x in base_rows)/len(base_rows) for k in ('users','books','holds')},baseline_operation_type_mean=sum(x[4] for x in base_rows)/len(base_rows),baseline_behavior=dict(collections.Counter(k for _,behavior,_,_,_ in base_rows for k,b in behavior.items() if b))))
print('POOLS',[(x['id'],x['eligible'],x['sha256'],len(x['candidate_memberships'])) for x in pools])

