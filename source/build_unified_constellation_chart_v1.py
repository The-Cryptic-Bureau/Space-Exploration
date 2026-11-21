"""One continuous north-polar chart; same projection/scale for every group."""
from pathlib import Path
import json,math
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets/constellation-cutouts-v1'
data=json.loads((ROOT/'source/star-chart-v1/bright-stars-hyg-v41.json').read_text())
fonts=ROOT.parent/'EscapeBackpack/Fonts/IBM_Plex_Mono'
for n,f in [('Plex','IBMPlexMono-Regular.ttf'),('Medium','IBMPlexMono-Medium.ttf')]:
    pdfmetrics.registerFont(TTFont(n,str(fonts/f)))
colours={'Aagjuuk':'#16836C','Tukturjuit':'#CE5340','Ullaktut':'#2965B5'}
names={'Aagjuuk':['Altair','Tarazed'],
       'Tukturjuit':['Dubhe','Merak','Phecda','Megrez','Alioth','Mizar','Alkaid'],
       'Ullaktut':['Mintaka','Alnilam','Alnitak']}
edges={'Aagjuuk':[('Altair','Tarazed')],
       'Tukturjuit':[('Dubhe','Merak'),('Merak','Phecda'),('Phecda','Megrez'),('Megrez','Dubhe'),
                    ('Megrez','Alioth'),('Alioth','Mizar'),('Mizar','Alkaid')],
       'Ullaktut':[('Mintaka','Alnilam'),('Alnilam','Alnitak')]}
byname={s['name']:s for s in data['stars'] if s['name']}
cx,cy,radius=306,390,252
def xy(s):
    r=(90-s['dec'])/105*radius
    a=math.radians(s['ra']*15)
    return cx-r*math.sin(a),cy+r*math.cos(a)
def text(x,y,t,size=8,colour='#63717B',font='Plex'):
    c.setFillColor(HexColor(colour));c.setFont(font,size);c.drawString(x,y,t)

p=OUT/'Inuit_Constellations_One_Chart_v1.pdf'
c=canvas.Canvas(str(p),pagesize=(612,792));c.setTitle('Three Inuit constellations on one sky chart')
text(36,741,'INUIT CONSTELLATIONS',21,'#243543','Medium')
for x,n in [(36,'Tukturjuit'),(227,'Ullaktut'),(418,'Aagjuuk')]:
    c.setFillColor(HexColor(colours[n]));c.circle(x+3,712,3,fill=1,stroke=0)
    text(x+14,709,n,10,colours[n],'Medium')
c.setFillColor(HexColor('#FAFBFC'));c.setStrokeColor(HexColor('#CCD6DC'));c.setLineWidth(.7)
c.circle(cx,cy,radius,fill=1,stroke=1)
c.setStrokeColor(HexColor('#DDE4E9'));c.setLineWidth(.35)
for dec in [0,30,60]:
    rr=(90-dec)/105*radius;c.circle(cx,cy,rr,fill=0,stroke=1)
    text(cx+4,cy+rr+3,f'{dec} deg',6.5,'#8B989F')
for hour in range(0,24,3):
    a=math.radians(hour*15)
    c.line(cx,cy,cx-radius*math.sin(a),cy+radius*math.cos(a))
    lx=cx-(radius+15)*math.sin(a);ly=cy+(radius+15)*math.cos(a)
    label=f'{hour}h';c.setFillColor(HexColor('#7C8992'));c.setFont('Plex',7)
    c.drawCentredString(lx,ly-2,label)
target_names={n for nn in names.values() for n in nn}
targets=[xy(byname[n]) for n in target_names]
# Selected background stars. Close companions are simplified for this reference.
for s in data['stars']:
    if s['dec']< -15 or s['mag']>4.5 or s['name'] in target_names:continue
    x,y=xy(s)
    if min(math.hypot(x-tx,y-ty) for tx,ty in targets)<3.2:continue
    c.setFillColor(HexColor('#9DA9B2'))
    c.circle(x,y,max(.45,1.25-.15*s['mag']),fill=1,stroke=0)
for group,ns in names.items():
    colour=HexColor(colours[group]);c.setStrokeColor(colour);c.setLineWidth(1)
    for a,b in edges[group]:
        x,y=xy(byname[a]);xx,yy=xy(byname[b]);c.line(x,y,xx,yy)
    pts=[xy(byname[n]) for n in ns]
    separation=min(math.dist(a,b) for i,a in enumerate(pts) for b in pts[i+1:])
    dot_radius=min(2.2,separation/3.1)
    c.setFillColor(colour)
    for x,y in pts:c.circle(x,y,dot_radius,fill=1,stroke=0)
    print(group,'stars',len(pts),'minimum separation',round(separation,2),'pt')
px,py=xy(byname['Polaris']);text(px+7,py-11,'Polaris',7)
text(36,91,'One continuous north-polar projection. All groups share the same chart scale.',7)
text(36,76,'Selected stars; coloured lines are identification guides.',7)
text(36,36,'Star positions: HYG v4.1 / David Nash / CC BY-SA 4.0. Modified selection and projection.',6.5)
c.showPage();c.save()
pdf=PdfReader(p);assert len(pdf.pages)==1
assert all(n in pdf.pages[0].extract_text() for n in names)
print('Verified one-page unified chart.')
