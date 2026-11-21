"""Bundle a standalone map editor, seeded from the current rover puzzle."""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[1]
d=json.loads((R/'output/design/rover-grid-v4/grid.json').read_text(encoding='utf-8'))
opened={tuple(p) for p in d['cells']};sun={tuple(p) for p in d['sun']};rad={tuple(p) for p in d['radiation']}
seed={'columns':d['width'],'rows':d['height'],'roundTrip':False,'start':d['start'],'finish':d['finish'],'separateFinish':d['finish'],
      'tiles':[{'ground':'flat' if (x,y) in opened else 'cliff','sun':(x,y) in sun,'radiation':(x,y) in rad} for y in range(d['height']) for x in range(d['width'])],
      'samples':[{'id':'sample-'+str(i),'label':str(s['digit']),'grams':s['grams'],'pos':s['cell']} for i,s in enumerate(d['samples'])],
      'edges':[{'from':a,'to':b} for a,b in d['slopes']],
      'rules':{'maxBattery':d['capacity'],'solarGain':1,'roverRadiation':2,'sampleRadiation':1}}
template=(R/'source/rover-map-editor.html').read_text(encoding='utf-8');assert template.count('/*EDITOR_SEED*/ null')==1
html=template.replace('/*EDITOR_SEED*/ null',json.dumps(seed,separators=(',',':')))
out=R/'output/html/rover-map-editor';out.mkdir(parents=True,exist_ok=True)
(out/'index.html').write_text(html,encoding='utf-8')
(out/'original-puzzle.json').write_text(json.dumps({'schema':1,'map':seed},indent=2),encoding='utf-8')
print('Built standalone map editor:',len(html),'characters')
