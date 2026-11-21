"""Fictional terrain-route prototype with exhaustive simple-path verification."""
from pathlib import Path
from collections import defaultdict
import math,json,random,subprocess
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor,white
from reportlab.lib.utils import simpleSplit
import pdfplumber
R=Path(__file__).resolve().parents[1];O=R/'output/pdf/rover-route-v1';O.mkdir(parents=True,exist_ok=True)
F=R.parent/'EscapeBackpack/Fonts/IBM_Plex_Mono'
for n,f in [('Mono','IBMPlexMono-Regular.ttf'),('Medium','IBMPlexMono-Medium.ttf')]:pdfmetrics.registerFont(TTFont(n,str(F/f)))
pdfmetrics.registerFont(TTFont('Hand',str(R/'source/fonts/handwriting-candidates/handlee/Handlee-Regular.ttf')))
INK=HexColor('#293F4C');MUTE=HexColor('#687D84');RUST=HexColor('#A65E3E');SAND=HexColor('#F9F3E9');FAINT=HexColor('#D5C9B8')
nodes={'S':(94,314),'R':(280,314),'Q':(496,326),'E':(90,472),'F':(294,473),'G':(504,475),'H':(136,630),'I':(337,638),'T':(510,632)}
edges=[('S','E',2),('E','H',2),('H','I',2),('I','T',2),('S','R',2),('R','Q',4),('Q','G',2),('G','T',2),('E','F',2),('F','G',2),('R','F',4),('F','I',4),('H','F',4),('I','G',4)]
sites={'E':('BASALT',4),'H':('CRATER RIM',7),'I':('RIDGE',2),'G':('DRY CHANNEL',6)}
budget=12;graph=defaultdict(list)
for a,b,w in edges:graph[a].append((b,w));graph[b].append((a,w))
all_routes=[]
def visit(path,cost):
 if path[-1]=='T':
  if set(sites)<=set(path):all_routes.append({'path':path,'cost':cost})
  return
 for b,w in graph[path[-1]]:
  if b not in path:visit(path+[b],cost+w)
visit(['S'],0)
valid=[s for s in all_routes if s['cost']<=budget];assert len(valid)==1,valid
solution=valid[0];code=''.join(str(sites[n][1]) for n in solution['path'] if n in sites)
def text(c,x,y,s,size=9,font='Mono',col=INK,center=False):
 c.setFont(font,size);c.setFillColor(col);(c.drawCentredString if center else c.drawString)(x,y,s)
def line(c,a,b,col=INK,width=.7):c.setStrokeColor(col);c.setLineWidth(width);c.line(*a,*b)
def para(c,x,y,s,width=520,size=12,font='Hand',leading=15):
 for row in simpleSplit(s,font,size,width):text(c,x,y,row,size,font);y-=leading
 return y
def label(c,x,y,s,size=7,font='Mono',col=INK):
 w=pdfmetrics.stringWidth(s,font,size)
 c.setFillColor(SAND);c.rect(x-w/2-3,y-2,w+6,size+5,fill=1,stroke=0)
 text(c,x,y,s,size,font,col,True)
def flag(c,x,y):
 line(c,(x,y-5),(x,y+9),RUST,.8);p=c.beginPath();p.moveTo(x,y+9);p.lineTo(x+9,y+6);p.lineTo(x,y+3);p.close();c.setFillColor(RUST);c.drawPath(p,stroke=0,fill=1)
def arrow(c,a,b):
 line(c,a,b,RUST,1.5);dx,dy=b[0]-a[0],b[1]-a[1];d=math.hypot(dx,dy);ux,uy=dx/d,dy/d
 p=c.beginPath();p.moveTo(*b);p.lineTo(b[0]-ux*6-uy*3,b[1]-uy*6+ux*3);p.lineTo(b[0]-ux*6+uy*3,b[1]-uy*6-ux*3);p.close();c.setFillColor(RUST);c.drawPath(p,fill=1,stroke=0)
def terrain(c):
 c.setFillColor(SAND);c.setStrokeColor(FAINT);c.setLineWidth(.5);c.roundRect(40,274,532,410,8,fill=1,stroke=1)
 # Decorative terrain stays away from the navigable trail segments.
 for x,y,rx,ry in [(403,370,36,24),(192,551,29,20),(200,557,0,0)]:
  for k in [1,.77]:c.setStrokeColor(FAINT);c.ellipse(x-rx*k,y-ry*k,x+rx*k,y+ry*k,stroke=1,fill=0)
 text(c,403,334,'CRATER',6.5,col=MUTE,center=True)
 text(c,191,354,'DUNES',6.5,col=MUTE,center=True)
 for i in range(5):
  y=375+i*5;p=c.beginPath();p.moveTo(154,y);p.curveTo(166,y+9,183,y-7,208,y+3);c.setStrokeColor(FAINT);c.setLineWidth(.5);c.drawPath(p)
 rng=random.Random(28)
 for i in range(90):
  x,y=rng.uniform(49,563),rng.uniform(284,673)
  if min(math.hypot(x-a,y-b) for a,b in nodes.values())<33:continue
  c.setFillColor(FAINT);c.circle(x,y,.45,fill=1,stroke=0)
def draw_map(c,key=False):
 terrain(c)
 for a,b,w in edges:
  if w==4:c.setDash(4,3)
  else:c.setDash()
  line(c,nodes[a],nodes[b],RUST if w==4 else MUTE,1.2)
 c.setDash()
 if key:
  for a,b in zip(solution['path'],solution['path'][1:]):line(c,nodes[a],nodes[b],HexColor('#18745B'),3)
 for a,b,w in edges:
  x=(nodes[a][0]+nodes[b][0])/2;y=(nodes[a][1]+nodes[b][1])/2
  c.setFillColor(white);c.setStrokeColor(FAINT);c.setLineWidth(.45);c.roundRect(x-9,y-8,18,16,4,fill=1,stroke=1)
  text(c,x,y-3,str(w),9,'Medium',RUST if w==4 else INK,True)
 for n,(x,y) in nodes.items():
  c.setFillColor(white);c.setStrokeColor(RUST if n in sites else INK);c.setLineWidth(1)
  if n in sites:
   c.circle(x,y,16,fill=1,stroke=1);text(c,x,y-5,str(sites[n][1]),17,'Medium',RUST,True)
   flag(c,x+21,y+4);label(c,x,y+30,sites[n][0],7,'Medium')
  elif n in ['S','T']:
   c.roundRect(x-16,y-13,32,26,4,fill=1,stroke=1)
   if n=='S':
    c.line(x-7,y-6,x,y+7);c.line(x,y+7,x+7,y-6);c.line(x-7,y-6,x+7,y-6)
   else:
    c.rect(x-7,y-6,14,10);c.line(x-7,y+4,x,y+10);c.line(x,y+10,x+7,y+4)
   label(c,x,y-28,'LANDER / START' if n=='S' else 'STATION / FINISH',7,'Medium')
  else:
   c.circle(x,y,5,fill=1,stroke=1)
   label(c,x,y-19,{'R':'SOUTH FORK','Q':'EAST FORK','F':'CROSSROADS'}[n],6.5)
def page(c,key=False):
 text(c,40,751,'ROVER / FIELD SURVEY',22,'Medium')
 text(c,40,729,'SECTOR K-17  /  MARS TERRAIN SKETCH',9,col=MUTE)
 text(c,40,702,'BATTERY: 12 UNITS',10,'Medium',RUST)
 text(c,488,702,'4 SAMPLE SITES',10,'Medium',RUST)
 # Right-align the right header within the page margin.
 draw_map(c,key)
 line(c,(42,254),(72,254),MUTE,1.2);text(c,81,251,'Normal trail: 2',8)
 c.setDash(4,3);line(c,(244,254),(274,254),RUST,1.2);c.setDash();text(c,283,251,'Rocky trail: 4',8)
 flag(c,459,253);text(c,474,251,'Sample site',8)
 if key:
  text(c,40,215,'DESIGNER SOLUTION',11,'Medium')
  para(c,40,193,'Lander > Basalt > Crater Rim > Ridge > Dry Channel > Station.',532,11,'Mono',15)
  para(c,40,158,'Cost: 2 + 2 + 2 + 4 + 2 = 12. Sample order: '+code+'.',532,11,'Mono',15)
  para(c,40,121,f'Exhaustive check: {len(all_routes)} routes visit every sample site without revisiting a location. Exactly one costs 12 or less; the next cheapest costs {sorted(s["cost"] for s in all_routes)[1]}.',532,9,'Mono',13)
  text(c,40,55,'Fictional survey. Candidate code; not assigned to the game. No physical playtest.',7,col=MUTE)
 else:
  text(c,40,219,"A route worth taking",15,'Hand')
  y=para(c,40,199,"I've marked four places where I'd like to collect samples. Can you find a route from the lander to the station before the battery runs out?",532)
  y-=4
  for s in ['Follow the drawn trails. Each small boxed number is the battery cost for that whole trail section.',
            'Visit all four flagged sites, in any order. Do not revisit a location. Finish at the station.',
            'You have 12 battery units; there is no recharging. Write the large sample-site numbers in the order you visit them.']:
   y=para(c,40,y,s,532);y-=4
  assert y>=46,y
  text(c,535,30,'Bob',12,'Hand')
 c.showPage()
for filename,key in [('Rover_Terrain_Map_and_Instructions',False),('Rover_Designer_Key',True)]:
 p=O/(filename+'.pdf');c=canvas.Canvas(str(p),pagesize=(612,792));c.setTitle('Rover route planning - '+('designer key' if key else 'terrain map and mission'));c.setAuthor('Escape Backpack');page(c,key);c.save()
 with pdfplumber.open(p) as doc:
  q=doc.pages[0];assert (q.width,q.height)==(612,792)
  assert all(ch['x0']>=0 and ch['x1']<=612 and ch['top']>=0 and ch['bottom']<=792 for ch in q.chars)
 subprocess.run(['pdftoppm','-singlefile','-scale-to','1600','-png',str(p),str(p.with_suffix(''))],check=True)
(O/'route-audit.json').write_text(json.dumps({'fictional_terrain':True,'nodes':nodes,'edges':edges,'sample_sites':sites,'budget':budget,'all_sample_routes':sorted(all_routes,key=lambda s:s['cost']),'valid_routes':valid,'candidate_code':code,'test':'exhaustive enumeration of all simple lander-to-station routes','physical_test':'not performed'},indent=2),encoding='utf-8')
print('Verified:',len(valid),'route within budget;',len(all_routes),'sample-complete simple routes; candidate',code)
