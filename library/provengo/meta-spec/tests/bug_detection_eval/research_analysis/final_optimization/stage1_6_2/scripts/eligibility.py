"""Reproduce the static Stage 1.6.1 mask without running a SUT.

Pool coordinates and hashes are frozen. This gate checks the archived
input contract, not the behavior of a healthy or faulty replay.
"""
import sys,pathlib,json,hashlib,re,collections as C,itertools,math
from urllib.parse import urlsplit
F=pathlib.Path(__file__).resolve().parents[2];D=F/'stage1_5_fresh_populations/data'
sys.path.insert(0,str(F.parents[2]/'mutation_pilot'))
import replay_driver as rd
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
H=lambda t:hashlib.sha256(json.dumps(t,sort_keys=True).encode()).hexdigest()[:16]
pr=load(D/'fresh_population_provenance.json')
catalog={}; locations=C.defaultdict(list)
for b in range(10):
 for j,t in enumerate(load(D/f'natural_lean/natural_batch{b}.json')):
  catalog[H(t)]=(t,'natural');locations[H(t)].append(f'N{b}:{j}')
P=[]
for p,row in enumerate(pr['pools']):
 members=[]
 for j,(t,o,h) in enumerate(zip(load(D/f'pools_fresh/pool_{p}.json'),row['origins'],row['trace_hashes'],strict=True)):
  assert H(t)==h and (h not in catalog or catalog[h]==(t,o))
  catalog[h]=(t,o);locations[h].append(f'P{p}:{j}');members.append(h)
 P.append(members)
ref=re.compile(r'@\{(USER|BOOK|HOLD)(\d+)\}')
text_id=re.compile(r'^Verify: (User|Book|Hold) (\d+) is (listed|absent) (?:in|from) (users|books|holds|loans)$')
numeric=lambda x: int(x) if isinstance(x,(int,float)) and not isinstance(x,bool) and int(x)==x else None
def value(x,kind):
 n=int(x) if isinstance(x,str) and x.isdecimal() else numeric(x)
 if n is not None:return n
 m=ref.fullmatch(x) if isinstance(x,str) else None
 return int(m[2]) if m and m[1]==kind else None
types={'users':'USER','books':'BOOK','holds':'HOLD'}
def audit(trace):
 out=C.defaultdict(list); binds={}; users=set(); books=set();holds={};loans=set()
 for i,e in enumerate(trace):
  z=e.get('data',{})
  if z.get('lib')=='Ctrl':
   if z.get('verb')!='marker' or not isinstance(z.get('value'),str): out['unknown'].append((i,'unrecognized Ctrl'))
   continue
  if z.get('lib')!='REST':
   out['unknown'].append((i,'unrecognized event'));continue
  m=z.get('method'); u=z.get('url'); codes=z.get('expectedResponseCodes'); args=z.get('parameters')
  if not isinstance(u,str) or not isinstance(args,dict) or not isinstance(codes,list) or len(codes)!=1 or m not in ('GET','POST','DELETE'):
   out['unknown'].append((i,'unsupported REST shape'));continue
  parts=urlsplit(u).path.strip('/').split('/'); route=parts[0]; exp=codes[0]; desc=args.get('description','')
  if route not in ('users','books','loans','holds'):
   out['unknown'].append((i,'unrecognized route'));continue
  try: payload=json.loads(z['body']) if z.get('body') else {}
  except (TypeError,ValueError):out['other'].append((i,'invalid JSON body'));continue
  consumed=[u, payload, *([v for k,v in args.items() if k!='description'] if m=='GET' else [])]
  missing=set()
  for x in consumed:
   try:rd.substitute(x,binds)
   except rd.UnmappedIdError:missing.update(a[0]+a[1] for a in ref.findall(str(x)) if a[0]+a[1] not in binds)
  if missing:out['unbound'].append((i,tuple(sorted(missing)),desc))
  if any('@{' in re.sub(ref,'',str(x)) for x in consumed):out['unknown'].append((i,'unrecognized placeholder syntax'))
  value_u=value(args.get('userId'),'USER');value_b=value(args.get('bookId'),'BOOK')
  if m=='GET':
   if route=='loans' and 'is listed in loans' in desc:
    match=re.fullmatch(r'Verify: Loan (\d+)/(\d+) is listed in loans',desc)
    if not match or (value_u,value_b)!=tuple(map(int,match.groups())):
     out['other'].append((i,'loan read filters disagree with assertion'))
    elif (value_u,value_b) not in loans:
     if value_u!=value_b and (value_b,value_u) in loans:out['reverse'].append((i,(value_u,value_b),bool(missing)))
     else:out['other'].append((i,'listed loan absent from modeled state'))
   if route=='loans' and 'is absent from loans' in desc:
    if any((value_u is None or uu==value_u) and (value_b is None or bb==value_b) for uu,bb in loans):
     out['other'].append((i,'loan absence contradicted'))
   q=text_id.fullmatch(desc)
   if q:
    kind,number,assertion,target=q.groups(); n=int(number)
    if target==route and target!='loans':
     present=(n in users if target=='users' else n in books if target=='books' else n in holds if kind=='Hold'
              else any(n==pair[0 if kind=='User' else 1] for pair in holds.values()))
     if present!=(assertion=='listed'):out['other'].append((i,'typed list assertion contradicted',desc))
   if route=='books' and len(parts)==2 and (value(parts[1],'BOOK') in books)!=(exp==200):
    out['other'].append((i,'book detail existence contradicted'))
   continue
  if m=='POST' and route in ('loans','holds'):
   if (value(payload.get('userId'),'USER'),value(payload.get('bookId'),'BOOK'))!=(value_u,value_b):
    out['other'].append((i,'wire relationship differs from model metadata'))
   if exp==201:
    if value_u not in users or value_b not in books:
     out['other'].append((i,'positive create references inactive entity'))
    if route=='loans':
     if any(uu==value_u or bb==value_b for uu,bb in loans):out['other'].append((i,'positive loan violates exclusivity'))
     loans.add((value_u,value_b))
    else:
     hi=numeric(args.get('id'))
     if hi is None:out['unknown'].append((i,'hold create has no model binding key'))
     elif hi in holds:out['other'].append((i,'duplicate live hold ID'))
     else:holds[hi]=(value_u,value_b);binds[f'HOLD{hi}']=1
   elif exp==400 and route=='loans' and value_u in users and value_b in books and not any(uu==value_u or bb==value_b for uu,bb in loans):
    out['other'].append((i,'rejected loan has no modeled exclusion'))
  elif m=='POST' and route in ('users','books') and exp==201:
   n=numeric(args.get('id')); active=users if route=='users' else books
   if n is None:out['unknown'].append((i,'entity creation missing binding key'))
   elif n in active:out['other'].append((i,'duplicate live entity id'))
   else:active.add(n);binds[types[route]+str(n)]=1
  elif m=='DELETE':
   if route=='loans':
    pair=tuple(value(v,k) for v,k in zip(parts[1:],('USER','BOOK')))
    if pair!=(value_u,value_b):out['other'].append((i,'delete wire relationship differs'))
    if (pair in loans)!=(exp==200):out['other'].append((i,'loan delete expectation contradicted'))
    if exp==200:loans.discard(pair)
   elif len(parts)==2:
    n=value(parts[1],types[route]); active={'users':users,'books':books,'holds':holds}[route]
    if n!=numeric(args.get('id')):out['other'].append((i,'delete target differs from model metadata'))
    blocked= route!='holds' and any(n==pair[0 if route=='users' else 1] for pair in itertools.chain(loans,holds.values()))
    predicted=404 if n not in active else 400 if blocked else 200
    if exp!=predicted:out['other'].append((i,'entity delete expectation contradicted',desc,predicted))
    if exp==200:
     if route=='holds':holds.pop(n,None)
     else:active.discard(n)
   else:out['unknown'].append((i,'unsupported delete shape'))
  else:out['unknown'].append((i,'unmodeled mutating action'))
 return dict(out)
A={h:audit(t) for h,(t,o) in catalog.items()}
label=lambda a:next((l for l in ('unbound','reverse','other','unknown') if a.get(l)),'eligible')

expected=[(0,6,8,9),(1,2,5),(1,),(3,4,5,6,7),(6,),(2,),(8,),(0,5)]
masks=[]
for i,members in enumerate(P):
    excluded=tuple(j for j,h in enumerate(members) if A[h])
    if excluded!=expected[i]:
        raise ValueError(f"Pool {i}: mask disagrees with audited Stage 1.6.1 positions")
    masks.append({"pool_id":f"pool_{i}_fresh_stage15_seed913171",
                  "pool_sha256":hashlib.sha256((D/f"pools_fresh/pool_{i}.json").read_bytes()).hexdigest(),
                  "trace_hashes":members,"origins":pr["pools"][i]["origins"],
                  "included":[j for j in range(len(members)) if j not in excluded],
                  "excluded":{j:A[members[j]] for j in excluded}})
result={"version":"stage1_6_1_static_eligibility_v1","pools":masks,
        "census":{h:{"origin":o,"label":label(A[h]),"flags":A[h]} for h,(_,o) in catalog.items()}}
print(json.dumps(result))

