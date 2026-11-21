"""Finite-state BFS allowing revisits, including zero-net-cost sun loops.

Merge identical full resource states, not visited cells. Count distinct successful
pickup orders and terminal states rather than potentially infinite walking routes.
"""
from pathlib import Path
from collections import deque
import json
R=Path(__file__).resolve().parents[1]
old=json.loads((R/'output/design/rover-grid-v3/grid.json').read_text(encoding='utf-8'))
d={k:old[k] for k in ['width','height','cells','start','finish','samples','radiation','sun','slopes','capacity','solution']}
cells={tuple(p) for p in d['cells']};sun={tuple(p) for p in d['sun']};rad={tuple(p) for p in d['radiation']}
samples={tuple(s['cell']):i for i,s in enumerate(d['samples'])};bad_edges={(tuple(b),tuple(a)) for a,b in d['slopes']}
start=tuple(d['start']);finish=tuple(d['finish']);cap=d['capacity']
# State = position, battery, rover exposure, four sample exposure values (-1 means
# not collected), and pickup order. Cargo weight follows from collected samples.
initial=(start,cap,0,(-1,)*4,())
queue=deque([initial]);parents={initial:None};goals=[]
while queue:
 state=queue.popleft();p,battery,rover,exposures,order=state
 if p==finish:
  if len(order)==4:goals.append(state)
  continue
 cost=1+sum(d['samples'][i]['grams']//100 for i,e in enumerate(exposures) if e>=0)
 if battery<cost:continue
 for dx,dy in [(0,1),(0,-1),(1,0),(-1,0)]:
  q=(p[0]+dx,p[1]+dy)
  if q not in cells or (p,q) in bad_edges:continue
  next_rover=rover;ee=list(exposures);oo=order
  if q in rad:
   next_rover+=1;ee=[e+1 if e>=0 else -1 for e in ee]
   if next_rover>2 or any(e>1 for e in ee):continue
  if q in samples and ee[samples[q]]<0:
   i=samples[q];ee[i]=0;oo=order+(i,)
  bb=min(cap,battery-cost+int(q in sun));nxt=(q,bb,next_rover,tuple(ee),oo)
  if nxt not in parents:parents[nxt]=state;queue.append(nxt)
assert goals,'No feasible route after removing no-revisit rule'
codes=sorted({''.join(str(d['samples'][i]['digit']) for i in s[-1]) for s in goals})
examples={}
for state in goals:
 code=''.join(str(d['samples'][i]['digit']) for i in state[-1])
 if code not in examples:
  trace=[];cur=state
  while cur is not None:trace.append(cur[0]);cur=parents[cur]
  examples[code]={'path':list(reversed(trace)),'battery_remaining':state[1]}
validation={'revisits_allowed':True,'reachable_resource_states':len(parents),'successful_terminal_resource_states':len(goals),
 'successful_pickup_codes':codes,'distinct_pickup_orders':len(codes),'example_routes_by_code':examples,
 'scope':'Exhaustive finite-state BFS; no move limit. Identical resource states merged, so route walks are not counted. Zero-cost sun cycles may produce arbitrarily many walks.',
 'single_pickup_per_sample':True,'exposure_not_reset_by_revisit':True}
d['revisits_allowed']=True;d['full_validation']=validation
# The old valid walk remains a feasible illustrative route; it is no longer a
# claim of uniqueness. Keep its ledger for easy before/after comparison.
d['solution']['status']='example route only; revisits permitted'
out=R/'output/design/rover-grid-v4';out.mkdir(parents=True,exist_ok=True)
(out/'grid.json').write_text(json.dumps(d,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in validation.items() if k!='example_routes_by_code'},indent=2))
