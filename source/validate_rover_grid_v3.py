"""Exhaustive stateful search; no revisits and no arbitrary step limit."""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[1];p=R/'output/design/rover-grid-v3/grid.json'
d=json.loads(p.read_text(encoding='utf-8'));cells={tuple(x) for x in d['cells']};s=tuple(d['start']);t=tuple(d['finish'])
sun={tuple(x) for x in d['sun']};rad={tuple(x) for x in d['radiation']};samples={tuple(x['cell']):x for x in d['samples']}
blocked={(tuple(b),tuple(a)) for a,b in d['slopes']};cap=d['capacity']
def solve(no_sun=False,no_weight=False,ignore_rad=False,ignore_sample_rad=False,ignore_slopes=False):
 found=[];states=[0]
 def go(pos,seen,battery,cargo,exposure,path):
  states[0]+=1
  if pos==t:
   if len(cargo)==4:found.append(path)
   return
  cost=1+(0 if no_weight else sum(samples[k]['grams']//100 for k in cargo))
  if battery<cost:return
  for dx,dy in [(0,1),(0,-1),(1,0),(-1,0)]:
   q=(pos[0]+dx,pos[1]+dy)
   if q not in cells or q in seen or (not ignore_slopes and (pos,q) in blocked):continue
   nextcargo=cargo.copy();rr=exposure
   if q in rad:
    rr+=1;nextcargo={k:v+1 for k,v in nextcargo.items()}
    if not ignore_rad and (rr>2 or (not ignore_sample_rad and any(v>1 for v in nextcargo.values()))):continue
   if q in samples:nextcargo[q]=0
   bb=min(cap,battery-cost+int(q in sun and not no_sun))
   go(q,seen|{q},bb,nextcargo,rr,path+[q])
 go(s,{s},cap,{},0,[s]);return found,states[0]
counts={}
for label,kwargs in [('all_rules',{}),('without_sunlight',{'no_sun':True}),('without_cargo_cost',{'no_weight':True}),('without_radiation_limits',{'ignore_rad':True}),('without_sample_radiation_limit',{'ignore_sample_rad':True}),('without_slope_directions',{'ignore_slopes':True})]:
 paths,visited=solve(**kwargs);counts[label]={'valid_routes':len(paths),'states_checked':visited}
 if label=='all_rules':assert len(paths)==1 and [list(q) for q in paths[0]]==d['solution']['path']
d['full_validation']=counts;d['enumeration_limit_steps']=None;d['validation_scope']='All simple grid routes; no step cutoff; battery, cargo, pickup, slope and per-sample/per-rover radiation state checked.'
p.write_text(json.dumps(d,indent=2),encoding='utf-8');print(json.dumps(counts))
