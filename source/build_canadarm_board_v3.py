"""Printable board for user-selected cumulative A/B moves; C swings freely."""
from pathlib import Path
import math, json, random, subprocess
import numpy as np
from shapely.geometry import LineString, Point
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor, white
R=Path(__file__).resolve().parents[1]
O=R/'output/pdf/canadarm-board-v3'; O.mkdir(parents=True,exist_ok=True)
F=R.parent/'EscapeBackpack/Fonts/IBM_Plex_Mono'
pdfmetrics.registerFont(TTFont('Mono',str(F/'IBMPlexMono-Regular.ttf')))
pdfmetrics.registerFont(TTFont('Medium',str(F/'IBMPlexMono-Medium.ttf')))
def unit(a): return np.array([math.cos(math.radians(a)),math.sin(math.radians(a))])
base=np.array([306.,280.]); states=[(90,-90),(30,-90),(60,-30),(150,-60)]
poses=[]
for a,b in states:
 elbow=base+110*unit(a); wrist=elbow+100*unit(a+b)
 poses.append(np.array([base,elbow,wrist]))
wrists=[p[-1] for p in poses]
# Each target must be beyond the entire aperture/circle contact range of every
# other wrist sweep. 35 is pivot-to-window; aperture 9, digit circle radius 13.
targets=[]; target_angles=[]
for i,w in enumerate(wrists):
 options=[]
 for a in range(0,360,5):
  p=w+35*unit(a)
  if not (78<p[0]<534 and 204<p[1]<626):continue
  separation=min(abs(np.linalg.norm(p-v)-35) for j,v in enumerate(wrists) if j!=i)
  if separation<30:continue
  if min(LineString(q).distance(Point(p)) for q in poses)<19:continue
  if any(np.linalg.norm(p-t)<43 for t in targets):continue
  options.append((separation,a,p))
 assert options, ('no unique target',i)
 _,a,p=max(options,key=lambda t:t[0]); targets.append(p); target_angles.append(a)
digits=[5,9,3,8] # retained candidate digits, not assigned to puzzle answer
rng=random.Random(20261022); decoys=[]
for _ in range(20000):
 p=np.array([rng.uniform(78,534),rng.uniform(204,626)])
 if np.linalg.norm(p-base)<55:continue
 if any(np.linalg.norm(p-w)<67 for w in wrists):continue
 if any(np.linalg.norm(p-q)<43 for q in targets+[p for p,d in decoys]):continue
 if min(LineString(q).distance(Point(p)) for q in poses)<20:continue
 decoys.append((p,rng.randrange(10)))
 if len(decoys)==30:break
numbers=list(zip(targets,digits))+decoys
audit=[]
for i,w in enumerate(wrists):
 reachable=[j for j,(p,d) in enumerate(numbers) if abs(np.linalg.norm(p-w)-35)<=22]
 assert reachable==[i],(i,reachable)
 audit.append({'stop':i,'relative_angles_A_B':states[i],'wrist_pt':w.tolist(),'digit':digits[i],
 'target_pt':targets[i].tolist(),'free_C_absolute_angle':target_angles[i],
 'reachable_number_indices':reachable})
for qa,qb in zip(states,states[1:]):
 current=np.array(qa,dtype=float)
 for joint in range(2):
  for val in np.linspace(current[joint],qb[joint],181):
   q=current.copy();q[joint]=val
   elbow=base+110*unit(q[0]);w=elbow+100*unit(sum(q))
   assert 54<elbow[0]<558 and 180<elbow[1]<650
   assert 54+50<w[0]<558-50 and 180+50<w[1]<650-50
  current[joint]=qb[joint]
pdf=O/'Canadarm_Number_Board.pdf'; c=canvas.Canvas(str(pdf),pagesize=(612,792))
c.setTitle('Canadarm - numbered work area');c.setAuthor('Escape Backpack')
ink=HexColor('#263B4B');mute=HexColor('#677B85');pale=HexColor('#DDE4E8')
def text(x,y,s,size=9,font='Mono',col=ink,center=False):
 c.setFillColor(col);c.setFont(font,size)
 (c.drawCentredString if center else c.drawString)(x,y,s)
c.setStrokeColor(pale);c.setLineWidth(.35)
for x in range(54,559,28):c.line(x,180,x,650)
for y in range(180,651,28):c.line(54,y,558,y)
c.setLineWidth(.6);c.rect(54,180,504,470)
text(36,750,'ROBOTICS / WORK AREA',20,'Medium')
for p,d in numbers:
 c.setFillColor(white);c.setStrokeColor(mute);c.setLineWidth(.6)
 c.circle(*p,13,stroke=1,fill=1);text(p[0],p[1]-4,str(d),11,'Medium',center=True)
c.setFillColor(white);c.setStrokeColor(ink);c.rect(282,250,48,46,fill=1,stroke=1)
c.circle(*base,2);c.line(300,280,312,280);c.line(306,274,306,286)
text(306,258,'BASE',7,'Medium',center=True)
c.line(531,664,531,682);c.line(531,682,528,677);c.line(531,682,534,677)
text(539,674,'UP',7)
c.line(54,112,126,112);text(137,109,'1 inch / 25.4 mm',7,col=mute)
text(36,32,'Print at 100% / Actual size. Mount the arm at BASE.',7,col=mute)
c.showPage();c.save()
(O/'geometry-audit.json').write_text(json.dumps({'lengths_pt':[110,100,35],
 'commands':[['A clockwise 60'],['A counterclockwise 30','B counterclockwise 60'],
 ['A counterclockwise 90','B clockwise 30']], 'checkpoints':audit,
 'decoys':len(decoys),'uniqueness':'exactly one circle can contact the aperture per stop; full C rotation checked analytically',
 'physical_test':'not performed','candidate_digits':'5938'},indent=2),encoding='utf-8')
subprocess.run(['pdftoppm','-singlefile','-scale-to','1500','-png',str(pdf),str(pdf.with_suffix(''))],check=True)
print('Built board; unique targets at all four stops;',len(decoys),'decoys. Physical testing pending.')
