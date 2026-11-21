"""4x6 mixed-clue observation page for the selected cumulative A/B sequence."""
from pathlib import Path
import math,subprocess,json
import numpy as np
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor,white
from reportlab.lib.utils import simpleSplit
import pdfplumber
R=Path(__file__).resolve().parents[1];O=R/'output/pdf/canadarm-observation-v5';O.mkdir(parents=True,exist_ok=True)
F=R.parent/'EscapeBackpack/Fonts/IBM_Plex_Mono'
for n,f in [('Mono','IBMPlexMono-Regular.ttf'),('Medium','IBMPlexMono-Medium.ttf')]:pdfmetrics.registerFont(TTFont(n,str(F/f)))
pdfmetrics.registerFont(TTFont('Hand',str(R/'source/fonts/handwriting-candidates/handlee/Handlee-Regular.ttf')))
INK=HexColor('#283D4B');PENCIL=HexColor('#71808A');FAINT=HexColor('#B3BEC5');RULE=HexColor('#92989A')
def text(c,x,y,s,size=12,font='Hand',col=INK):
 c.setFillColor(col);c.setFont(font,size);c.drawString(x,y,s)
def line(c,a,b,width=.5,col=PENCIL):c.setLineWidth(width);c.setStrokeColor(col);c.line(*a,*b)
def circle(c,p,r):c.setStrokeColor(PENCIL);c.setFillColor(white);c.setLineWidth(.55);c.circle(*p,r,stroke=1,fill=1)
def paragraph(c,x,y,s,width,size=12,leading=14):
 rows=simpleSplit(s,'Hand',size,width)
 for row in rows:text(c,x,y,row,size);y-=leading
 return y
def unit(a):return np.array([math.cos(math.radians(a)),math.sin(math.radians(a))])
def arrow(c,a,b,size=3):
 a,b=np.array(a),np.array(b);line(c,a,b,.6);v=(b-a)/np.linalg.norm(b-a);t=np.array([-v[1],v[0]])
 p=c.beginPath();p.moveTo(*b);p.lineTo(*(b-v*size+t*size*.45));p.lineTo(*(b-v*size-t*size*.45));p.close();c.setFillColor(PENCIL);c.drawPath(p,fill=1,stroke=0)
def turn_sketch(c,p,start,delta,label):
 p=np.array(p,dtype=float)
 c.setDash(2,2);line(c,p,p+24*unit(start),.55,FAINT);c.setDash()
 line(c,p,p+24*unit(start+delta),1)
 arc=[p+16*unit(a) for a in np.linspace(start,start+delta,24)]
 for a,b in zip(arc,arc[1:]):line(c,a,b,.6)
 arrow(c,arc[-3],arc[-1],3);circle(c,p,2)
 text(c,p[0]-8,p[1]-15,label,9)
 text(c,p[0]+22,p[1]+7,'60°',11)
def page(c,offset=(0,0)):
 c.saveState();c.translate(*offset)
 text(c,18,399,'SKY OBSERVATIONS',12,'Medium');line(c,(18,389),(270,389),.65,INK)
 for x,y,s in [(18,369,'Date'),(160,369,'Time'),(18,345,'Location')]:text(c,x,y,s,8.5,'Mono')
 for a,b in [((46,366),(142,366)),((188,366),(270,366)),((65,342),(270,342))]:line(c,a,b,.4,RULE)
 end=paragraph(c,18,320,"I've been practicing a few moves with my makeshift Canadarm. It is really impressive what Canada has contributed to space exploration!",252)
 assert end>=258,end
 # Uniform 0.5 scale of the board/GIF start: A up, B right, free C at 230 degrees.
 base=np.array([43.,203.]);elbow=base+[0,55];wrist=elbow+[50,0];tip=wrist+17.5*unit(230)
 pts=[base,elbow,wrist,tip]
 c.setLineCap(1)
 for a,b in zip(pts,pts[1:]):line(c,a,b,5,PENCIL);line(c,a,b,3.8,white);line(c,a,b,.2,FAINT)
 for p in pts[:-1]:circle(c,p,2.5)
 circle(c,tip,5);circle(c,tip,3)
 c.setStrokeColor(PENCIL);c.setLineWidth(.5);c.rect(34,195,18,8)
 for x in [36,41,46,51]:line(c,(x,195),(x-3,192),.3,FAINT)
 text(c,31,228,'A',9);text(c,65,263,'B',9);text(c,97,248,'C',9)
 arrow(c,(115,216),(115,237));text(c,110,205,'up',8.5)
 paragraph(c,143,242,'This is the start position.',127)
 text(c,18,170,'First try',13)
 text(c,18,154,'A little turn to the right.')
 turn_sketch(c,(227,158),90,-60,'A')
 text(c,18,132,'Second try',13)
 end=paragraph(c,18,116,'I brought A back halfway through that last turn. Then I moved B:',172)
 assert end>=73,end
 turn_sketch(c,(227,100),-30,60,'B')
 text(c,18,68,'Last try',13)
 end=paragraph(c,18,52,'A made a quarter-turn to the left. B went back to the right, half as far as its previous turn.',252)
 assert end>=9,end
 text(c,247,11,'Bob',12)
 c.restoreState()
for name,size,offset in [('Canadarm_Observation_4x6',(288,432),(0,0)),('Canadarm_Observation_Letter',(612,792),(162,180))]:
 pdf=O/(name+'.pdf');c=canvas.Canvas(str(pdf),pagesize=size);c.setTitle('Bob - Canadarm practice observations');c.setAuthor('Escape Backpack');page(c,offset)
 if size==(612,792):
  x,y=offset
  for px,sx in [(x,-1),(x+288,1)]:
   for py,sy in [(y,-1),(y+432,1)]:line(c,(px+sx*4,py),(px+sx*12,py),.4,RULE);line(c,(px,py+sy*4),(px,py+sy*12),.4,RULE)
  text(c,175,108,'Print at 100% / Actual size.',8,'Mono')
 c.showPage();c.save()
 with pdfplumber.open(pdf) as doc:
  p=doc.pages[0];assert len(doc.pages)==1 and (p.width,p.height)==size
  assert all(0<=ch['x0']<ch['x1']<=size[0] and 0<=ch['top']<ch['bottom']<=size[1] for ch in p.chars)
  copy=' '.join(p.extract_text().split());assert all(t in copy for t in ['First try','Second try','Last try','Bob','halfway','quarter-turn','60°'])
  assert any('Handlee' in ch['fontname'] and abs(ch['size']-12)<.01 for ch in p.chars)
 subprocess.run(['pdftoppm','-singlefile','-scale-to','1500','-png',str(pdf),str(pdf.with_suffix(''))],check=True)
(O/'layout-audit.json').write_text(json.dumps({'page_inches':[4,6],'body_font':'Handlee Regular','body_pt':12,'leading_pt':14,'headings_pt':13,'native_text':True,'diagrams':'vector','start_geometry':'0.5 scale; A=90, B relative=-90, C absolute=230 matching board v3','clue_solution':[['A CW60'],['A CCW30','B CCW60'],['A CCW90','B CW30']],'physical_test':'not performed'},indent=2),encoding='utf-8')
print('Built and checked 4x6 card plus Letter print copy; native Handlee 12 pt and vector sketches.')
