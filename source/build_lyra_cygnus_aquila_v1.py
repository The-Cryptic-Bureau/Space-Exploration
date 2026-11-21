"""One common-scale catalogue chart of the selected 6/9/8-star outlines."""
from pathlib import Path
import json, math
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets/lyra-cygnus-aquila-v1';OUT.mkdir(parents=True,exist_ok=True)
catalogue=json.loads((ROOT/'source/star-chart-v1/bright-stars-hyg-v41.json').read_text())
stars=catalogue['stars'];byhip={s['hip']:s for s in stars}
font=ROOT.parent/'EscapeBackpack/Fonts/IBM_Plex_Mono'
for n,f in [('Plex','IBMPlexMono-Regular.ttf'),('Medium','IBMPlexMono-Medium.ttf')]:
    pdfmetrics.registerFont(TTFont(n,str(font/f)))
groups={
 'Lyra':{'colour':'#16836C','nodes':{
   'alpha':91262,'epsilon':91926,'zeta':91971,'delta':92791,'gamma':93194,'beta':92420},
   'edges':[('alpha','epsilon'),('epsilon','zeta'),('zeta','alpha'),
            ('zeta','delta'),('delta','gamma'),('gamma','beta'),('beta','zeta')]},
 'Cygnus':{'colour':'#2965B5','nodes':{
   'alpha':102098,'gamma':100453,'eta':98110,'beta':95947,'delta':97165,
   'iota':95853,'kappa':94779,'epsilon':102488,'zeta':104732},
   'edges':[('alpha','gamma'),('gamma','eta'),('eta','beta'),
            ('kappa','iota'),('iota','delta'),('delta','gamma'),
            ('gamma','epsilon'),('epsilon','zeta')]},
 'Aquila':{'colour':'#CE5340','nodes':{
   'alpha':97649,'beta':98036,'gamma':97278,'delta':95501,
   'lambda':93805,'zeta':93747,'epsilon':93244,'theta':99473},
   'edges':[('gamma','alpha'),('alpha','beta'),('alpha','delta'),
            ('delta','zeta'),('zeta','epsilon'),('delta','lambda'),
            ('lambda','theta'),('theta','delta')]}}

def project(ra,dec):
    a,d=math.radians(ra*15),math.radians(dec)
    a0,d0=math.radians(19.6*15),math.radians(27)
    den=math.sin(d0)*math.sin(d)+math.cos(d0)*math.cos(d)*math.cos(a-a0)
    if den<.7:return None
    return (-math.cos(d)*math.sin(a-a0)/den*180/math.pi,
            (math.cos(d0)*math.sin(d)-math.sin(d0)*math.cos(d)*math.cos(a-a0))/den*180/math.pi)

targetids={i for g in groups.values() for i in g['nodes'].values()}
pp=[project(byhip[i]['ra'],byhip[i]['dec']) for i in targetids]
xlo,xhi=min(p[0] for p in pp)-7,max(p[0] for p in pp)+7
ylo,yhi=min(p[1] for p in pp)-6,max(p[1] for p in pp)+6
scale=min(500/(xhi-xlo),500/(yhi-ylo))
mx,my=(xlo+xhi)/2,(ylo+yhi)/2
def screen(p):return (306+(p[0]-mx)*scale,393+(p[1]-my)*scale)
targets=[screen(p) for p in pp]

p=OUT/'Lyra_Cygnus_Aquila_Colour_Chart_v1.pdf'
c=canvas.Canvas(str(p),pagesize=(612,792));c.setTitle('Lyra, Cygnus and Aquila - common-scale chart')
def text(x,y,t,size=9,colour='#63717B',face='Plex'):
    c.setFillColor(HexColor(colour));c.setFont(face,size);c.drawString(x,y,t)
text(36,744,'LYRA / CYGNUS / AQUILA',19,'#243543','Medium')
for x,(name,g) in zip([36,226,416],groups.items()):
    c.setFillColor(HexColor(g['colour']));c.circle(x+3,716,3,fill=1,stroke=0)
    text(x+14,713,name,11,g['colour'],'Medium')
c.setFillColor(HexColor('#FAFBFC'));c.setStrokeColor(HexColor('#DDE4E9'));c.setLineWidth(.6)
c.roundRect(36,130,540,526,6,fill=1,stroke=1)
clip=c.beginPath();clip.rect(37,131,538,524);c.saveState();c.clipPath(clip,stroke=0,fill=0)
# True equatorial graticule, transformed with exactly the same projection.
c.setStrokeColor(HexColor('#E0E7EB'));c.setLineWidth(.35)
for dec in range(-10,71,10):
    points=[project(ra/100,dec) for ra in range(1550,2401,4)]
    points=[screen(q) for q in points if q]
    path=c.beginPath();path.moveTo(*points[0])
    for q in points[1:]:path.lineTo(*q)
    c.drawPath(path)
for ra in [17,18,19,20,21,22]:
    points=[project(ra,d) for d in range(-20,76)]
    points=[screen(q) for q in points if q]
    path=c.beginPath();path.moveTo(*points[0])
    for q in points[1:]:path.lineTo(*q)
    c.drawPath(path)
for s in stars:
    if s['mag']>5.1 or s['hip'] in targetids:continue
    pos=project(s['ra'],s['dec'])
    if not pos:continue
    x,y=screen(pos)
    if not(43<x<569 and 137<y<649):continue
    if min(math.hypot(x-a,y-b) for a,b in targets)<5:continue
    c.setFillColor(HexColor('#A0ABB3'));c.circle(x,y,max(.55,1.5-.17*s['mag']),fill=1,stroke=0)
for name,g in groups.items():
    coords={k:screen(project(byhip[i]['ra'],byhip[i]['dec'])) for k,i in g['nodes'].items()}
    c.setStrokeColor(HexColor(g['colour']));c.setLineWidth(1.1)
    for a,b in g['edges']:c.line(*coords[a],*coords[b])
    c.setFillColor(HexColor(g['colour']))
    for pos in coords.values():c.circle(*pos,2.6,fill=1,stroke=0)
    assert len(coords)=={'Lyra':6,'Cygnus':9,'Aquila':8}[name]
    print(name,len(coords),'plotted nodes')
for name,hip,offset in [('Vega',91262,(-31,8)),('Deneb',102098,(8,4)),('Altair',97649,(8,1))]:
    x,y=screen(project(byhip[hip]['ra'],byhip[hip]['dec']))
    text(x+offset[0],y+offset[1],name,8,'#566671')
c.restoreState()
text(36,102,'N',8,'#63717B','Medium');c.setStrokeColor(HexColor('#63717B'));c.setLineWidth(.7)
c.line(41,85,41,96);c.line(41,96,38,91);c.line(41,96,44,91)
text(61,98,'One continuous chart / east to the left',7)
text(61,84,'Selected outline stars; nearby faint companions simplified.',7)
text(36,36,'Star positions: HYG v4.1 / David Nash / CC BY-SA 4.0. Modified selection and projection.',6.5)
c.showPage();c.save()
(OUT/'selected-stars-v1.json').write_text(json.dumps({
  'source':catalogue['source'],'license':catalogue['license'],
  'projection':'Gnomonic; centre RA 19.6h, declination +27 deg; east left',
  'groups':groups,'selected_stars':{str(i):byhip[i] for i in sorted(targetids)},
  'note':'One plotted node represents epsilon Lyrae, zeta Lyrae and other close multiple-star systems. Counts are the chosen outline, not total constellation membership.'},indent=2),encoding='utf-8')
pdf=PdfReader(p);assert len(pdf.pages)==1
assert all(name in pdf.pages[0].extract_text() for name in groups)
print('Single-chart PDF verified. No masks or final code order assigned.')
