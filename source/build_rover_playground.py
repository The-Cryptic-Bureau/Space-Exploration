"""Bundle the current grid into one offline HTML file; omit designer solutions."""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[1]
data=json.loads((R/'output/design/rover-grid-v4/grid.json').read_text(encoding='utf-8'))
fields=['width','height','cells','start','finish','samples','radiation','sun','slopes','capacity']
template=(R/'source/rover-playground.html').read_text(encoding='utf-8')
assert template.count('/*ROVER_DATA*/ null')==1
html=template.replace('/*ROVER_DATA*/ null',json.dumps({k:data[k] for k in fields},separators=(',',':')))
output=R/'output/html/rover-playground/index.html'
output.parent.mkdir(parents=True,exist_ok=True);output.write_text(html,encoding='utf-8')
print('Built standalone offline rover simulator:',output)
