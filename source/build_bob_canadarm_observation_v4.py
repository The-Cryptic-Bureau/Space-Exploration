"""First-page 4 x 6 mockup: starting pose and the first mixed-clue test."""
from pathlib import Path
import math,json
import numpy as np
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor,white
from reportlab.lib.utils import simpleSplit
import pdfplumber
R=Path(__file__).resolve().parents[1];O=R/'output/pdf/canadarm-observation-v4-bob';O.mkdir(parents=True,exist_ok=True)
F=R.parent/'EscapeBackpack/Fonts/IBM_Plex_Mono'
for n,f in [('Mono','IBMPlexMono-Regular.ttf'),('Medium','IBMPlexMono-Medium.ttf')]:pdfmetrics.registerFont(TTFont(n,str(F/f)))
pdfmetrics.registerFont(TTFont('Hand',str(R/'source/fonts/handwriting-candidates/handlee/Handlee-Regular.ttf')))
INK=HexColor('#283D4B');PENCIL=HexColor('#71808A');FAINT=HexColor('#B3BEC5');RULE=HexColor('#92989A')
def text(c,x,y,s,size=12,font='Hand',col=INK):c.setFillColor(col);c.setFont(font,size);c.drawString(x,y,s)
def line(c,a,b,width=.5,col=PENCIL):c.setLineWidth(width);c.setStrokeColor(col);c.line(*a,*b)
def circle(c,p,r,fill=True):c.setStrokeColor(PENCIL);c.setFillColor(white);c.setLineWidth(.55);c.circle(*p,r,stroke=1,fill=int(fill))
def paragraph(c,x,y,s,width,size=11.5,leading=13.5):
 for row in simpleSplit(s,'Hand',size,width):text(c,x,y,row,size);y-=leading
 return y
def arrow(c,a,b,size=3,col=PENCIL):
 line(c,a,b,.6,col);v=np.array(b)-a;v=v/np.linalg.norm(v);t=np.array([-v[1],v[0]]);p=c.beginPath();p.moveTo(*b);p.lineTo(*(np.array(b)-v*size+t*size*.45));p.lineTo(*(np.array(b)-v*size-t*size*.45));p.close();c.setFillColor(col);c.drawPath(p,fill=1,stroke=0)
def cap_arm(c,points):
 c.setLineCap(1)
 for a,b in zip(points,points[1:]):
  line(c,a,b,6,PENCIL);line(c,a,b,4.7,white)
  # Fine central construction line gives a light technical sketch treatment.
  line(c,a,b,.22,FAINT)
 for p in points[:-1]:circle(c,p,3)
 circle(c,points[-1],6);circle(c,points[-1],3.5,False)

def page(c,x=0,y=0):
 c.saveState();c.translate(x,y);text(c,18,399,'SKY OBSERVATIONS',12,'Medium');line(c,(18,389),(270,389),.65,INK)
 for px,py,s in [(18,369,'Date'),(160,369,'Time'),(18,345,'Location')]:text(c,px,py,s,8.5,'Mono')
 for a,b in [((46,366),(142,366)),((188,366),(270,366)),((65,342),(270,342))]:line(c,a,b,.4,RULE)
 paragraph(c,18,320,"I've been practising a few moves with my little Canadarm. Some were easier to draw than explain!",252,12,14)
 text(c,18,264,'Before I began',13)
 # Exact new-sequence starting pose, scaled uniformly and placed on the page.
 a=np.array([41.,176.]);pts=np.array([a,a+[0,66],a+[60,66],a+[81,66]])
 cap_arm(c,pts)
 # Fixed base and common board orientation.
 c.setStrokeColor(PENCIL);c.setLineWidth(.55);c.rect(31,166,20,10,fill=0,stroke=1)
 for xx in [33,38,43,48]:line(c,(xx,166),(xx-3,162),.35,FAINT)
 text(c,25,183,'base',8.5,col=PENCIL)
 arrow(c,(142,213),(142,235),3);text(c,148,225,'up',8.5,col=PENCIL)
 paragraph(c,163,242,'I started like this and noted the number inside the hand.',106,11.5,13.5)
 c.setStrokeColor(PENCIL);c.setLineWidth(.55);c.rect(242,174,18,18,fill=0,stroke=1)
 arrow(c,(216,183),(238,183),3)
 # The elbow mark is a common reference for the later return-to-start clue.
 line(c,pts[1]+[4,-7],pts[1]+[8,-7],.5,PENCIL);line(c,pts[1]+[8,-7],pts[1]+[8,-3],.5,PENCIL)
 text(c,18,145,'Test 1',13)
 text(c,25,124,'elbow',11.5)
 e=np.array([61.,88.]);before=e+[38,0];after=e+38*np.array([.5,math.sqrt(3)/2])
 line(c,e,e+[0,-25],1,PENCIL)
 c.setDash(2,2);line(c,e,before,.6,FAINT);c.setDash();line(c,e,after,1,PENCIL);circle(c,e,3)
 # Increasing angles sweep CCW in PDF's upward Y coordinate system.
 arc=[e+26*np.array([math.cos(math.radians(a)),math.sin(math.radians(a))]) for a in np.linspace(0,60,30)]
 for a,b in zip(arc,arc[1:]):line(c,a,b,.6,PENCIL)
 arrow(c,arc[-3],arc[-1],3)
 text(c,91,105,'60°',12,col=INK)
 paragraph(c,151,124,'Then I compensated at the wrist by the same amount, in the opposite direction.',119,11.5,13.5)
 text(c,18,45,'After both moves, the hand showed:',11.5)
 c.setStrokeColor(PENCIL);c.setLineWidth(.55);c.rect(246,39,18,18,fill=0,stroke=1)
 text(c,247,20,'Bob',12)
 c.restoreState()

for filename,size,offset in [('Canadarm_Observation_Page_4x6.pdf',(288,432),(0,0)),('Canadarm_Observation_Page_Letter.pdf',(612,792),(162,180))]:
 c=canvas.Canvas(str(O/filename),pagesize=size);c.setTitle('Canadarm observation page - start and first mixed-clue test');c.setAuthor('Escape Backpack');page(c,*offset)
 if size==(612,792):
  x,y=offset
  for px,sx in [(x,-1),(x+288,1)]:
   for py,sy in [(y,-1),(y+432,1)]:line(c,(px+sx*4,py),(px+sx*12,py),.4,RULE);line(c,(px,py+sy*4),(px,py+sy*12),.4,RULE)
  c.setFillColor(INK);c.setFont('Mono',8);c.drawCentredString(306,108,'Print at 100% / Actual size. Cut at the crop marks.')
  c.setFont('Mono',7);c.drawCentredString(306,92,'4 x 6 inches / layout mockup / start + first test only')
 c.showPage();c.save()
 with pdfplumber.open(O/filename) as pdf:
  assert len(pdf.pages)==1 and (pdf.pages[0].width,pdf.pages[0].height)==size
  p=pdf.pages[0];assert all(-.1<=ch['x0']<ch['x1']<=size[0]+.1 and -.1<=ch['top']<ch['bottom']<=size[1]+.1 for ch in p.chars)
  extracted=' '.join(p.extract_text().split())
  assert all(t in extracted for t in ['SKY OBSERVATIONS','Test 1','60°','opposite direction','Bob'])
  assert any('Handlee' in ch['fontname'] for ch in p.chars)
(O/'README.txt').write_text('''CANADARM MIXED-CLUE SKY OBSERVATION PAGE - MOCKUP
Signed Bob in native Handlee 12 pt at the bottom.
First page only: warm introduction, complete starting pose and empty readout box,
then the elbow 60-degree CCW sketch and compensating-wrist text for the first test.
A second empty box marks the checkpoint after both moves. Tests 2 and 3 would
continue on later observation pages. They are deliberately not squeezed onto this card.
4 x 6 inch exact-size PDF plus letter-print version with crop marks. Print 100%.
Actual Handlee text: body 12 / 11.5 pt, small sketch labels 8.5 pt, headings 13 pt.
IBM Plex Mono header 12 pt / form labels 8.5 pt. All diagrams are native vector paths.
No generated lettering or invented date/time/location. No answer digits on player page.
The start is a uniform 0.6 reduction of the checked 110/100/35 pt arm lengths.
The curved elbow arrow is CCW; the written clue implies equal CW wrist compensation.
The full revised board and printable joint scales are still to build; old board
does not match the sequential GIF. This is a layout/prose proposal, not a playtest.
Builder: source/build_bob_canadarm_observation_v4.py.
''',encoding='utf-8')
print('Two one-page PDFs verified: correct sizes, native Handlee, elbow angle and compensation clue present.')
