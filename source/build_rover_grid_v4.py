"""Grid terrain, player instructions, designer route and resource ledger."""
from pathlib import Path
import json,math,random,subprocess
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor,white
from reportlab.lib.utils import simpleSplit
import pdfplumber
R=Path(__file__).resolve().parents[1];O=R/'output/pdf/rover-grid-v4';O.mkdir(parents=True,exist_ok=True)
D=json.loads((R/'output/design/rover-grid-v4/grid.json').read_text(encoding='utf-8'))
F=R.parent/'EscapeBackpack/Fonts/IBM_Plex_Mono'
for n,f in [('Mono','IBMPlexMono-Regular.ttf'),('Medium','IBMPlexMono-Medium.ttf')]:pdfmetrics.registerFont(TTFont(n,str(F/f)))
pdfmetrics.registerFont(TTFont('Hand',str(R/'source/fonts/handwriting-candidates/handlee/Handlee-Regular.ttf')))
cells={tuple(p) for p in D['cells']};sun={tuple(p) for p in D['sun']};rad={tuple(p) for p in D['radiation']};samples={tuple(s['cell']):s for s in D['samples']}
S=tuple(D['start']);T=tuple(D['finish']);cap=D['capacity'];slopes=[(tuple(a),tuple(b)) for a,b in D['slopes']]
INK=HexColor('#2A414D');MUTE=HexColor('#718087');LINE=HexColor('#B8C1BE');RUST=HexColor('#A25D3A');GREEN=HexColor('#21775C')
SAND=HexColor('#EEE9DF');YELLOW=HexColor('#FFF0B5');PINK=HexColor('#F5D7D5');BLOCK=HexColor('#D8D0C3')
G=73;X=78;Y=115
def center(p):return (X+(p[0]+.5)*G,Y+(D['height']-p[1]-.5)*G)
def coord(p):return chr(65+p[0])+str(p[1]+1)
def text(c,x,y,s,size=9,font='Mono',col=INK,centered=False):
 c.setFont(font,size);c.setFillColor(col);(c.drawCentredString if centered else c.drawString)(x,y,s)
def line(c,a,b,col=INK,width=.6):c.setStrokeColor(col);c.setLineWidth(width);c.line(*a,*b)
def para(c,x,y,s,width,size=12,font='Hand',leading=14):
 for row in simpleSplit(s,font,size,width):text(c,x,y,row,size,font);y-=leading
 return y
def solar(c,x,y):
 c.setStrokeColor(RUST);c.setLineWidth(.6);c.circle(x,y,3,stroke=1,fill=0)
 for a in range(0,360,45):
  ux,uy=math.cos(math.radians(a)),math.sin(math.radians(a));c.line(x+5*ux,y+5*uy,x+7*ux,y+7*uy)
def radiation(c,x,y):
 c.setStrokeColor(RUST);c.setLineWidth(.6);c.circle(x,y,7,fill=0,stroke=1);text(c,x,y-2.5,'R',8,'Medium',RUST,True)
def arrow(c,a,b,col=INK,width=2):
 line(c,a,b,col,width);dx,dy=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dy);ux,uy=dx/l,dy/l
 p=c.beginPath();p.moveTo(*b);p.lineTo(b[0]-6*ux-3*uy,b[1]-6*uy+3*ux);p.lineTo(b[0]-6*ux+3*uy,b[1]-6*uy-3*ux);p.close();c.setFillColor(col);c.drawPath(p,stroke=0,fill=1)
def map_grid(c,key=False):
 for y in range(D['height']):
  for x in range(D['width']):
   p=(x,y);cx,cy=center(p);left,bottom=cx-G/2,cy-G/2
   fill=BLOCK if p not in cells else PINK if p in rad else YELLOW if p in sun else white
   c.setFillColor(fill);c.setStrokeColor(LINE);c.setLineWidth(.45);c.rect(left,bottom,G,G,stroke=1,fill=1)
   if p not in cells:
    rng=random.Random(x*77+y*190)
    for k in range(5):
     a=left+8+rng.random()*42;b=bottom+8+rng.random()*42
     c.setStrokeColor(HexColor('#B9AC99'));c.ellipse(a-4,b-2,a+4,b+2,stroke=1,fill=0)
   elif p in rad:
    radiation(c,cx,cy);text(c,cx,cy-17,'RAD',6,'Medium',RUST,True)
   if p in sun:solar(c,left+G-11,bottom+G-11)
   if p in samples:
    s=samples[p];c.setFillColor(white);c.setStrokeColor(RUST);c.setLineWidth(.9);c.circle(cx,cy+5,14,fill=1,stroke=1)
    text(c,cx,cy,str(s['digit']),16,'Medium',RUST,True);text(c,cx,cy-20,str(s['grams'])+' g',8,'Medium',centered=True)
   if p in [S,T]:
    text(c,cx,cy+4,'START' if p==S else 'FINISH',9,'Medium',centered=True)
    text(c,cx,cy-10,'LANDER' if p==S else 'STATION',7,centered=True)
 for x in range(D['width']):text(c,X+(x+.5)*G,Y+D['height']*G+12,chr(65+x),8,col=MUTE,centered=True)
 for y in range(D['height']):text(c,X-13,Y+(D['height']-y-.5)*G-3,str(y+1),8,col=MUTE,centered=True)
 for a,b in slopes:
  p,q=center(a),center(b);mx,my=(p[0]+q[0])/2,(p[1]+q[1])/2;ux=(q[0]-p[0])/G;uy=(q[1]-p[1])/G
  c.setFillColor(white);c.setStrokeColor(INK);c.setLineWidth(.6);c.roundRect(mx-12,my-12,24,24,4,stroke=1,fill=1)
  arrow(c,(mx-8*ux,my-8*uy),(mx+8*ux,my+8*uy),RUST,2)
 if key:
  route=[tuple(p) for p in D['solution']['path']]
  for a,b in zip(route,route[1:]):
   p,q=center(a),center(b);ux=(q[0]-p[0])/G;uy=(q[1]-p[1])/G
   arrow(c,(p[0]+18*ux,p[1]+18*uy),(q[0]-18*ux,q[1]-18*uy),GREEN,2.5)
  for i,p in enumerate(route):
   cx,cy=center(p);text(c,cx-G/2+5,cy-G/2+6,str(i),6,'Medium',GREEN)
def legend(c):
 y=75
 for x,fill,title in [(48,YELLOW,'Sun: +1 on entry'),(245,white,'Shade: no recharge'),(445,PINK,'R: exposure'),(618,BLOCK,'Blocked')]:
  c.setFillColor(fill);c.setStrokeColor(LINE);c.rect(x,y-4,12,12,stroke=1,fill=1);text(c,x+18,y,title,8)
 arrow(c,(49,45),(69,45),RUST,1.5);text(c,80,42,'Arrowed border: cross only in its direction. Other open borders work both ways.',8)
def page(c,key=False):
 text(c,34,568,'ROVER / TERRAIN SURVEY',22,'Medium')
 text(c,34,547,'SECTOR K-17  /  GRID NAVIGATION',9,col=MUTE)
 text(c,34,519,f'BATTERY {cap}/{cap}',11,'Medium',RUST)
 text(c,280,519,'RADIATION LIMIT: 2',10,'Medium',RUST)
 map_grid(c,key);legend(c)
 if key:
  text(c,510,521,'DESIGNER ROUTE',12,'Medium')
  order=[samples[tuple(p)]['digit'] for p in D['solution']['path'] if tuple(p) in samples]
  y=para(c,510,497,'Candidate extraction: '+''.join(map(str,order)),245,10,'Mono',14)
  y=para(c,510,y-10,f"{len(D['solution']['path'])-1} moves; {D['solution']['exposures']} rover exposures. Battery remaining: {cap-D['solution']['net_usage']}.",245,10,'Mono',14)
  y=para(c,510,y-10,'Revisits are allowed. This is an example route, not a unique path. Step numbers begin at 0.',245,10,'Mono',14)
  y=para(c,510,y-10,'Ledger and validation details appear on the next page.',245,10,'Mono',14)
  text(c,510,156,'Fictional terrain / game rules',8,col=MUTE)
  text(c,510,142,'Physical playtest pending',8,col=MUTE)
 else:
  text(c,510,521,'Mission notes',16,'Hand')
  y=para(c,510,497,"I'd like to bring all four samples back to the station. The heavy ones will slow us down, so choose the order carefully.",245,12,'Hand',14)
  rules=[f'Start at the lander with {cap} battery. Move up, down, left or right. No diagonals or blocked squares. Revisiting squares is allowed.',
   'Before each move, pay 1 battery plus 1 for every 100 g already aboard. You must be able to pay the whole cost.',
   'After entering a sun square, regain 1 battery, up to the maximum. No charging by waiting.',
   'Collect each sample once. Its weight counts from your next move. Returning to its square does not reset damage. Keep all samples aboard.',
   'Each R square entered adds one exposure to the rover and each sample already aboard. Rover limit: 2; each sample: 1.',
   'Respect the slope arrows. Reach FINISH with all four samples. Read their large numbers in pickup order.']
  for rule in rules:y=para(c,510,y-8,rule,245,11.5,'Hand',13.5)
  assert y>103,y
  text(c,727,111,'Bob',12,'Hand')
 c.showPage()
def ledger(c):
 text(c,40,751,'ROVER / ROUTE LEDGER',20,'Medium')
 text(c,40,728,'DESIGNER ONLY - candidate, not an assigned game answer',8,col=MUTE)
 headers=[('STEP',42),('CELL',85),('CARGO g',145),('MOVE COST',225),('SUN +',320),('BATTERY',390),('ROVER R',480)]
 for s,x in headers:text(c,x,698,s,9,'Medium')
 battery=cap;mass=0;exposure=0;cargo={};rows=[]
 text(c,42,677,'0');text(c,85,677,coord(S));text(c,145,677,'0');text(c,390,677,str(cap));text(c,480,677,'0')
 for i,raw in enumerate(D['solution']['path'][1:],1):
  p=tuple(raw);cost=1+mass//100;assert battery>=cost;battery-=cost;gain=int(p in sun);battery=min(cap,battery+gain)
  if p in rad:exposure+=1;cargo={k:v+1 for k,v in cargo.items()}
  if p in samples:mass+=samples[p]['grams'];cargo[str(samples[p]['digit'])]=0
  assert exposure<=2 and all(v<=1 for v in cargo.values())
  row=[str(i),coord(p),str(mass),str(cost),str(gain),str(battery),str(exposure)];y=677-i*18
  for value,(_,x) in zip(row,headers):text(c,x,y,value,9)
  rows.append({'step':i,'cell':coord(p),'cargo_g':mass,'movement_cost':cost,'solar_credit':gain,'battery':battery,'rover_exposures':exposure,'sample_exposures':cargo.copy()})
 y=677-len(rows)*18-34
 y=para(c,42,y,'Final sample exposures: '+', '.join(k+': '+str(v) for k,v in cargo.items())+'.',520,10,'Mono',14)
 y=para(c,42,y-10,'Cargo is shown after pickup. Battery is shown after the solar credit.',520,9,'Mono',13)
 y=para(c,42,y-10,'Revisits allowed: exhaustive resource-state search finds one successful pickup order. Multiple walks can work; this is one example.',520,9,'Mono',13)
 y=para(c,42,y,'Checked states: '+str(D['full_validation']['reachable_resource_states'])+'. Successful pickup orders: '+str(D['full_validation']['distinct_pickup_orders'])+'.',520,9,'Mono',13)
 y=para(c,42,y-6,'Each entered sun/radiation square applies its effect again. A sample is collected once; revisits never reset its exposure.',520,9,'Mono',13)
 para(c,42,y-10,'All figures describe this fictional puzzle. No physical/player test performed.',520,8,'Mono',12)
 (O/'solution-ledger.json').write_text(json.dumps(rows,indent=2),encoding='utf-8');c.showPage()
for name,key,size in [('Rover_Grid_Map_and_Instructions',False,(792,612)),('Rover_Grid_Designer_Key',True,(792,612))]:
 p=O/(name+'.pdf');c=canvas.Canvas(str(p),pagesize=size);c.setTitle('Rover grid - '+('designer key' if key else 'map and mission instructions'));c.setAuthor('Escape Backpack');page(c,key)
 if key:c.setPageSize((612,792));ledger(c)
 c.save()
 with pdfplumber.open(p) as doc:
  for q in doc.pages:assert all(0<=ch['x0']<ch['x1']<=q.width and 0<=ch['top']<ch['bottom']<=q.height for ch in q.chars)
 subprocess.run(['pdftoppm','-scale-to','1600','-png',str(p),str(p.with_suffix(''))],check=True)
print('Built landscape Letter player map and two-page designer key.')
