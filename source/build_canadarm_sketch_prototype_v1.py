"""Candidate geometry and mixed-size print pack for a planar paper-arm puzzle."""
from pathlib import Path
import math,json,random,itertools
import numpy as np
from shapely.geometry import Point,LineString,Polygon,box
from shapely.ops import unary_union
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor,white
from reportlab.lib.utils import simpleSplit
import pdfplumber

R=Path(__file__).resolve().parents[1];O=R/'output/pdf/canadarm-sketch-v1';O.mkdir(parents=True,exist_ok=True)
F=R.parent/'EscapeBackpack/Fonts/IBM_Plex_Mono'
for name,file in [('Mono','IBMPlexMono-Regular.ttf'),('Medium','IBMPlexMono-Medium.ttf')]:pdfmetrics.registerFont(TTFont(name,str(F/file)))
pdfmetrics.registerFont(TTFont('Hand',str(R/'source/fonts/handwriting-candidates/handlee/Handlee-Regular.ttf')))
INK=HexColor('#263B4B');MUTE=HexColor('#677B85');PALE=HexColor('#DDE4E8');RED=HexColor('#9C573B')
BASE=np.array([306.,280.]);LENGTHS=[110.,100.,35.];angles=[(135,30,-25),(65,155,70),(165,115,180),(25,75,5)];digits=[5,9,3,8]
def vector(deg):return np.array([math.cos(math.radians(deg)),math.sin(math.radians(deg))])
poses=[]
for aa,digit in zip(angles,digits):
 pts=[BASE]
 for length,angle in zip(LENGTHS,aa):pts.append(pts[-1]+length*vector(angle))
 poses.append({'points':np.array(pts),'digit':digit,'internal_absolute_angles_deg':aa})
targets=[(p['points'][-1],p['digit']) for p in poses]
paths=[LineString(p['points']) for p in poses]
rng=random.Random(22);decoys=[]
for _ in range(2000):
 p=np.array([rng.uniform(78,534),rng.uniform(200,615)])
 if np.linalg.norm(p-BASE)<45:continue
 if any(np.linalg.norm(p-q)<49 for q,d in targets+decoys):continue
 if any(path.distance(Point(p))<22 for path in paths):continue
 decoys.append((p,rng.randrange(10)))
 if len(decoys)==24:break
for a,b in itertools.combinations(targets,2):assert np.linalg.norm(a[0]-b[0])>60
for p in poses:
 assert box(54,180,558,650).contains(LineString(p['points']).buffer(17))
 for q,d in targets+decoys:
  if not np.allclose(q,p['points'][-1]):assert np.linalg.norm(q-p['points'][-1])>36

def txt(c,x,y,s,size=9,font='Mono',color=INK):c.setFont(font,size);c.setFillColor(color);c.drawString(x,y,s)
def line(c,a,b,color=MUTE,width=.6):c.setStrokeColor(color);c.setLineWidth(width);c.line(*a,*b)
def centre(c,x,y,s,size=9,font='Mono',color=INK):c.setFont(font,size);c.setFillColor(color);c.drawCentredString(x,y,s)
def poly(c,shape):
 p=c.beginPath();coords=list(shape.exterior.coords);p.moveTo(*coords[0])
 for pt in coords[1:]:p.lineTo(*pt)
 p.close();return p
def circle(c,xy,r=4,fill=False,color=INK):c.setStrokeColor(color);c.setFillColor(white);c.setLineWidth(.6);c.circle(*xy,r,stroke=1,fill=int(fill))
def up(c,x,y,size=15):
 line(c,(x,y),(x,y+size),MUTE,.6);line(c,(x,y+size),(x-2,y+size-4),MUTE,.6);line(c,(x,y+size),(x+2,y+size-4),MUTE,.6);txt(c,x+4,y+size-3,'UP',5.5,color=MUTE)
def head(c,title,sub):txt(c,36,750,title,20,'Medium');txt(c,36,729,sub,8,color=MUTE)
def footer(c,s):line(c,(36,51),(576,51),PALE,.5);txt(c,36,32,s,7,color=MUTE)
def refpoint(c,point,label):
 circle(c,point,4,True);txt(c,point[0]+6,point[1]+3,label,7,'Medium')
def arm(c,pts,thin=False):
 c.setLineCap(1)
 for a,b in zip(pts,pts[1:]):
  if not thin:line(c,a,b,INK,15);line(c,a,b,white,12)
  line(c,a,b,MUTE,.65)
 for point in pts[:-1]:circle(c,point,5,True)
 circle(c,pts[-1],9,True);circle(c,pts[-1],6,False)

pdf=O/'Canadarm_Sketch_Matching_Prototype.pdf';c=canvas.Canvas(str(pdf),pagesize=(612,792))
c.setTitle('Canadarm sketch matching - candidate print prototype');c.setAuthor('Escape Backpack')
head(c,'ROBOTICS / WORK AREA','Keep the base here. Read the digit inside the hand after each test.')
c.setStrokeColor(PALE);c.setLineWidth(.5);c.rect(54,180,504,470)
for x in range(54,559,28):line(c,(x,180),(x,650),PALE,.2)
for y in range(180,651,28):line(c,(54,y),(558,y),PALE,.2)
for pt,digit in targets+decoys:
 circle(c,pt,13,False,MUTE);centre(c,pt[0],pt[1]-4,str(digit),11,'Medium')
# One fixed mounting hole; the rectangular base is just orientation/reference.
c.setFillColor(white);c.setStrokeColor(INK);c.rect(282,250,48,46,fill=1,stroke=1)
circle(c,BASE,2);line(c,BASE+[-6,0],BASE+[6,0]);line(c,BASE+[0,-6],BASE+[0,6]);centre(c,306,258,'BASE',7,'Medium')
up(c,531,664,18)
txt(c,54,150,'Move the arm, not the board. Keep its printed face up.',9,'Hand')
line(c,(54,112),(126,112),INK,.7);txt(c,137,109,'1 inch / 25.4 mm',7,color=MUTE)
footer(c,'Preparation: mount on firm card; make one hole at BASE. Print at 100% / Actual size.')
c.showPage()

head(c,'CANADARM / CUTTING SHEET','Prepare and assemble before play. These are a simplified flat game model.')
shapes=[]
for length,origin,title in [(110,(140,568),'SHOULDER TO ELBOW'),(100,(140,418),'ELBOW TO WRIST')]:
 shape=LineString([origin,(origin[0]+length,origin[1])]).buffer(10,quad_segs=16);shapes.append(shape)
 c.setStrokeColor(INK);c.setLineWidth(.6);c.drawPath(poly(c,shape),stroke=1,fill=0)
 for xx in [origin[0],origin[0]+length]:circle(c,(xx,origin[1]),2)
 line(c,(origin[0]+18,origin[1]),(origin[0]+length-18,origin[1]),MUTE,.5)
 txt(c,origin[0]-10,origin[1]+28,title,9,'Medium')
 txt(c,origin[0]-10,origin[1]-35,'Solid: outer cut. Small circles: pin holes.',7,color=MUTE)
origin=np.array([140.,263.]);hand=unary_union([LineString([origin,origin+[35,0]]).buffer(10,quad_segs=16),Point(origin+[35,0]).buffer(15,quad_segs=20)])
c.setStrokeColor(INK);c.drawPath(poly(c,hand),stroke=1,fill=0);circle(c,origin,2)
c.setDash(3,2);circle(c,origin+[35,0],9);c.setDash()
txt(c,130,306,'WRIST / READING HAND',9,'Medium');txt(c,130,227,'Remove the large dashed circle. Keep the small pin hole.',7,color=MUTE)
for i,s in enumerate(['Join the two long pieces at ELBOW.', 'Attach the short reading hand at WRIST.', 'Fix the shoulder end to BASE on the board.', 'Use three split pins. Leave joints free to turn.', 'All pieces stay printed side up. No cutting during play.']):txt(c,300,652-i*22,s,7.3)
line(c,(54,112),(126,112),INK,.7);txt(c,137,109,'1 inch / 25.4 mm',7,color=MUTE)
footer(c,'Opaque cardstock / reinforce pin holes if needed / paper model dimensions are game geometry.')
c.showPage()

def form(c):
 txt(c,18,399,'SKY OBSERVATIONS',12,'Medium');line(c,(18,389),(270,389),INK,.65)
 txt(c,18,369,'Date',8.5);txt(c,160,369,'Time',8.5);txt(c,18,345,'Location',8.5)
 for a,b in [((46,366),(142,366)),((188,366),(270,366)),((65,342),(270,342))]:line(c,a,b,MUTE,.4)
def prose(c,text,y):
 for s in simpleSplit(text,'Hand',11.5,252):txt(c,18,y,s,11.5,'Hand');y-=14
 return y
def partial(c,pose,kind,cx,cy):
 a,b,d,e=pose['points'];scale=.30
 # Upper-arm and forearm halves share the same global UP orientation.
 if kind=='upper':points=np.array([a,b,b+(d-b)*.23]);labels=[(0,'S'),(1,'E')]
 else:points=np.array([b+(a-b)*.23,b,d,e]);labels=[(1,'E'),(2,'W')]
 lo=points.min(axis=0);hi=points.max(axis=0);mid=(lo+hi)/2;pp=(points-mid)*scale+[cx,cy]
 for p,q in zip(pp,pp[1:]):line(c,p,q,INK,1.4)
 # Keep annotation letters away from joint strokes and the reading-hand circle.
 occupied=unary_union([LineString([p,q]).buffer(1.1) for p,q in zip(pp,pp[1:])]+
                     [Point(p).buffer(3) for p in pp[:-1]]+
                     ([Point(pp[-1]).buffer(5)] if kind=='lower' else []))
 for i,label in labels:
  circle(c,pp[i],2.5,True);w=pdfmetrics.stringWidth(label,'Medium',6)
  for radius,angle in itertools.product([8,11,14],[45,0,90,135,180,225,270,315]):
   pos=pp[i]+radius*vector(angle);xx,yy=pos[0]-w/2,pos[1]-2
   bbox=box(xx-.5,yy-1,xx+w+.5,yy+6)
   if not bbox.intersects(occupied):txt(c,xx,yy,label,6,'Medium');occupied=occupied.union(bbox);break
  else:raise RuntimeError('Joint label placement failed')
 if kind=='lower':circle(c,pp[-1],4.5,False)
 up(c,cx+42,cy+17,10)
def testrow(c,index,y):
 txt(c,18,y+43,'Test '+str(index+1),12,'Hand')
 centre(c,75,y+30,'shoulder / elbow',6.5,color=MUTE);centre(c,204,y+30,'elbow / hand',6.5,color=MUTE)
 partial(c,poses[index],'upper',75,y-8);partial(c,poses[index],'lower',204,y-8)
 line(c,(18,y-51),(270,y-51),PALE,.4)

c.setPageSize((288,432));form(c)
prose(c,"I've been trying a few moves with my little Canadarm. I only sketched half at a time! Join the views at E, the elbow. Keep UP pointing the same way.",319)
testrow(c,0,201);testrow(c,1,83)
c.showPage();c.setPageSize((288,432));form(c)
prose(c,"Two more tests. Keep the base fixed, then read the digit inside the hand for each pose. Take the tests in order.",319)
testrow(c,2,201);testrow(c,3,83)
c.showPage()

c.setPageSize((612,792));head(c,'DESIGNER / PROTOTYPE KEY','Candidate mechanism and values. Keep this page away from players.')
for i,p in enumerate(poses):
 x,y=[(160,580),(442,580),(160,360),(442,360)][i];pts=p['points'];lo=pts.min(axis=0);hi=pts.max(axis=0);pp=(pts-(lo+hi)/2)*.7+[x,y]
 arm(c,pp);txt(c,x-100,y-100,'Test '+str(i+1)+' -> '+str(p['digit']),12,'Medium')
for i,s in enumerate([
 'Candidate extraction: 5 - 9 - 3 - 8. Not a decided envelope answer.',
 'Print every page at 100% / Actual size. Mixed page sizes: letter and 4 x 6.',
 'Print the two small notes centred on letter paper if the printer requires it.',
 'Prepare three arm pieces and three split pins; fix BASE and allow rotation.',
 'Diagrams preserve UP and scale: join the shared E joint; no angle arithmetic.',
 'Digits are at computed hand centres. Incorrect poses may still reach digits;',
 'players must satisfy both sketches, not merely find any digit on the board.',
 'Digital checks verify the constructed poses and digit clearances only.',
 'Cutting, joint friction/slack, note legibility and player interpretation untested.'
 ]):txt(c,36,189-i*15,s,8,color=MUTE)
c.showPage();c.save()

# Verify actual sizes, extracted copy and page-contained text (including all native labels).
with pdfplumber.open(pdf) as doc:
 assert len(doc.pages)==5
 for page,expected in zip(doc.pages,[(612,792),(612,792),(288,432),(288,432),(612,792)]):
  assert (page.width,page.height)==expected
  assert all(-.1<=ch['x0']<ch['x1']<=expected[0]+.1 and -.1<=ch['top']<ch['bottom']<=expected[1]+.1 for ch in page.chars),page.page_number
 for i in range(4):assert 'Test '+str(i+1) in doc.pages[2+i//2].extract_text()
audit={'model':'simplified flat game arm, not a scale or full-motion replica','lengths_pt':LENGTHS,'fixed_base_pt':BASE.tolist(),
 'poses':[{'points_pt':p['points'].tolist(),'candidate_digit':p['digit'],'internal_absolute_angles_deg':p['internal_absolute_angles_deg']} for p in poses],
 'candidate_code':'5938','approved_answer':None,'decoy_points':[(p.tolist(),d) for p,d in decoys],
 'digital_checks':'constructed pose bounds, target separation >60 pt and other digit centres >36 pt from intended hand centres',
 'not_checked':'physical fit, joint slack/friction, perceptual ambiguity, ease or player difficulty','physical_test':'not performed'}
(O/'geometry-audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
(O/'README.txt').write_text('''CANADARM SKETCH MATCHING - CANDIDATE PROTOTYPE
Print pack has 5 mixed-size pages: board, arm cutting sheet, two 4 x 6 notes,
designer key. Always print Actual size / 100%. Assemble with three split pins before
play. The upper arm is 110 pt pin-to-pin, forearm 100 pt, hand 35 pt to reading centre.
Player clues are partial sketches in common UP orientation. Join at shared elbow E.
The chosen mechanism is sketch matching; dimensions, number of poses, reading hole,
wording, candidate digits and layout are assistant proposals for review.
No angle-setting instructions appear on player materials. Internal angles in the
audit are construction data only, not facts about the real Canadarm.
All model joints remain flat, printed side up. This is not an accurate replica of
the real arm's full joint system. No physical or player test performed.
Candidate extraction 5938 is NOT an approved answer or public hint.
Build: source/build_canadarm_sketch_prototype_v1.py. Handlee and IBM Plex Mono text.
''',encoding='utf-8')
print('Five-page candidate pack verified; four forward-constructed target poses; physical/player checks pending.')
