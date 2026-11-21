"""Finished print edition. Consume the audited v1 geometry without changing scale."""
from pathlib import Path
import json, math, hashlib, shutil, zipfile
import numpy as np
from shapely.geometry import Point, Polygon
from shapely.ops import nearest_points
from shapely.affinity import translate
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor, white
from pypdf import PdfReader
import pdfplumber

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/pdf/constellation-final'; OUT.mkdir(parents=True,exist_ok=True)
AUDIT=ROOT/'assets/shaped-constellations-v1/geometry-audit-v1.json'
A=json.loads(AUDIT.read_text())
SPEC=json.loads((ROOT/'assets/lyra-cygnus-aquila-v1/selected-stars-v1.json').read_text())
FONT=ROOT.parent/'EscapeBackpack/Fonts/IBM_Plex_Mono'
for name,file in [('Mono','IBMPlexMono-Regular.ttf'),('Medium','IBMPlexMono-Medium.ttf')]:
 pdfmetrics.registerFont(TTFont(name,str(FONT/file)))
INK=HexColor('#233746'); MUTE=HexColor('#596D78'); LIGHT=HexColor('#CFD9DE')
GRID=HexColor('#E3E9EC'); ACCENT=HexColor('#8E4F37')
BYHIP={s['hip']:s for s in A['printed_stars']}
G=A['groups']; START={'Lyra':'Vega','Cygnus':'Deneb','Aquila':'Altair'}
for name,g in G.items():
 g['shape']=Polygon(g['window_polygon']);g['xy']={k:np.array(BYHIP[h]['xy']) for k,h in g['node_hips'].items()}
 g['anchors']=np.array(g['alignment_xy'])
 x0,y0,x1,y1=g['shape'].bounds;g['centre']=np.array([(x0+x1)/2,(y0+y1)/2])

def txt(c,x,y,s,size=9,color=INK,font='Mono'):
 c.setFillColor(color);c.setFont(font,size);c.drawString(x,y,s)
def line(c,x0,y0,x1,y1,color=LIGHT,width=.5):
 c.setStrokeColor(color);c.setLineWidth(width);c.line(x0,y0,x1,y1)
def path(c,shape,shift=(0,0)):
 p=c.beginPath();pts=list(shape.exterior.coords);p.moveTo(pts[0][0]+shift[0],pts[0][1]+shift[1])
 for x,y in pts[1:]:p.lineTo(x+shift[0],y+shift[1])
 p.close();return p
def head(c,kicker,title,subtitle):
 line(c,36,762,576,762,INK,1)
 txt(c,36,744,kicker,8,MUTE)
 txt(c,36,714,title,24,INK,'Medium')
 txt(c,36,694,subtitle,8,MUTE)
def footer(c,left,right):
 line(c,36,43,576,43)
 txt(c,36,28,left,6.2,MUTE)
 c.setFillColor(MUTE);c.setFont('Mono',6.2);c.drawRightString(576,28,right)
def scale(c,y):
 line(c,36,y,108,y,INK,.8);line(c,36,y-3,36,y+3,INK,.8);line(c,108,y-3,108,y+3,INK,.8)
 txt(c,116,y-2,'1 inch / 25.4 mm',7,MUTE)
def new(filename,title):
 c=canvas.Canvas(str(OUT/filename),pagesize=(612,792),pageCompression=1)
 c.setTitle(title);c.setAuthor('Escape Backpack');c.setSubject('Constellation window puzzle - matching scale print edition')
 return c

# Same gnomonic field and transform used in the audited version.
def project(ra,dec):
 a,d=math.radians(ra*15),math.radians(dec);a0,d0=math.radians(294),math.radians(27)
 den=math.sin(d0)*math.sin(d)+math.cos(d0)*math.cos(d)*math.cos(a-a0)
 if den<.7:return None
 return (-math.cos(d)*math.sin(a-a0)/den*180/math.pi,
  (math.cos(d0)*math.sin(d)-math.sin(d0)*math.cos(d)*math.cos(a-a0))/den*180/math.pi)
stars=[BYHIP[h] for g in G.values() for h in g['node_hips'].values()]
ps=[project(s['ra'],s['dec']) for s in stars]
xlo,xhi=min(p[0] for p in ps)-7,max(p[0] for p in ps)+7
ylo,yhi=min(p[1] for p in ps)-6,max(p[1] for p in ps)+6
S=min(500/(xhi-xlo),500/(yhi-ylo));mx,my=(xlo+xhi)/2,(ylo+yhi)/2
def screen(p):return (306+(p[0]-mx)*S,393+(p[1]-my)*S)
for s in stars:assert np.linalg.norm(np.array(screen(project(s['ra'],s['dec'])))-s['xy'])<1e-8

def chart(c,key=False):
 c.setFillColor(white);c.setStrokeColor(LIGHT);c.setLineWidth(.6);c.rect(36,130,540,526,fill=1,stroke=1)
 c.saveState();p=c.beginPath();p.rect(37,131,538,524);c.clipPath(p,stroke=0,fill=0)
 c.setStrokeColor(GRID);c.setLineWidth(.35)
 for mode,values in [('dec',range(-10,71,10)),('ra',range(17,23))]:
  for value in values:
   positions=[project(ra/100,value) for ra in range(1550,2401,4)] if mode=='dec' else [project(value,d) for d in range(-20,76)]
   pts=[screen(p) for p in positions if p is not None];p=c.beginPath();p.moveTo(*pts[0])
   for xy in pts[1:]:p.lineTo(*xy)
   c.drawPath(p)
 for s in A['printed_stars']:
  c.setFillColor(INK);c.circle(*s['xy'],A['star_radius_pt'],fill=1,stroke=0)
 for name,g in G.items():
  x,y=g['xy']['alpha'];line(c,x+2,y+2,x+6,y+6,MUTE,.4);txt(c,x+7,y+7,START[name],7,MUTE)
 if key:
  for name,g in G.items():
   col=HexColor(SPEC['groups'][name]['colour']);c.setStrokeColor(col);c.setLineWidth(1)
   c.drawPath(path(c,g['shape']),stroke=1,fill=0)
   for a,b in SPEC['groups'][name]['edges']:c.line(*g['xy'][a],*g['xy'][b])
   c.setFillColor(col)
   for xy in g['xy'].values():c.circle(*xy,2,fill=1,stroke=0)
   for xy in g['anchors']:c.circle(*xy,4,fill=0,stroke=1)
 c.restoreState()
 # Scientific direction labels are outside the counting field.
 txt(c,36,664,'NORTH AT FIELD CENTRE',6.5,MUTE)
 c.setFillColor(MUTE);c.setFont('Mono',6.5);c.drawRightString(576,664,'EAST TO THE LEFT')

c=new('01_Star_Map.pdf','Northern sky - observation chart')
head(c,'SKY OBSERVATIONS / FIELD REFERENCE','THE NORTHERN SKY','Selected stars surrounding Vega, Deneb and Altair')
chart(c)
txt(c,36,111,'Match a window. Centre a star inside each arrowed corner.',8,INK)
txt(c,36,96,'Count every star visible through the opening.',8,INK)
scale(c,65)
txt(c,278,63,'PRINT AT 100% / ACTUAL SIZE',7,MUTE)
footer(c,'HYG v4.1 / David Nash / CC BY-SA 4.0','Adapted selection and projection')
c.showPage();c.save()

def arrows(c,name,shift):
 g=G[name]
 for point in g['anchors']:
  q=np.array(nearest_points(g['shape'].boundary,Point(point))[0].coords[0]);u=q-point;u/=np.linalg.norm(u);v=np.array([-u[1],u[0]])
  tip=q+u*1.5+shift;tail=q+u*10+shift
  line(c,*tail,*tip,INK,.9);p=c.beginPath();p.moveTo(*tip);p.lineTo(*(tip+u*5+v*2));p.lineTo(*(tip+u*5-v*2));p.close()
  c.setFillColor(INK);c.drawPath(p,fill=1,stroke=0)
  if np.linalg.norm(point-g['xy']['alpha'])<.01:
   label=START[name];w=pdfmetrics.stringWidth(label,'Mono',7)
   for dist in range(4,49,4):
    pos=tail+u*dist;lx=pos[0]+3 if u[0]>=0 else pos[0]-w-3;ly=pos[1]+2
    box=Polygon([(lx,ly-2),(lx+w,ly-2),(lx+w,ly+8),(lx,ly+8)])
    if not translate(box,xoff=-shift[0],yoff=-shift[1]).intersects(g['shape'].buffer(2)):
     txt(c,lx,ly,label,7);break
   else:raise RuntimeError('Label placement failed')

def card(c,name,x,y):
 g=G[name];shift=np.array([x+144,y+137])-g['centre']
 c.setFillColor(white);c.setStrokeColor(INK);c.setLineWidth(.65);c.roundRect(x,y,288,288,5,fill=1,stroke=1)
 txt(c,x+14,y+265,name.upper(),14,INK,'Medium')
 txt(c,x+14,y+249,'Start at '+START[name]+'. Match all four arrows.',7.3,MUTE)
 line(c,x+14,y+240,x+274,y+240,LIGHT,.4)
 c.setStrokeColor(MUTE);c.setLineWidth(.65);c.setDash(3,2);c.drawPath(path(c,g['shape'],shift),stroke=1,fill=0);c.setDash()
 spot=g['shape'].representative_point();txt(c,spot.x+shift[0]-12,spot.y+shift[1]-2,'CUT',6,MUTE)
 arrows(c,name,shift)
 txt(c,x+14,y+23,'One star inside each marked corner.',7.4)
 txt(c,x+14,y+10,'Count every star in the opening.',7.4)
 # Store exact same placement transform as v1 for downstream cutting files.
 g['card_shift']=shift.tolist()

c=new('02_Constellation_Windows.pdf','Constellation windows - preparation and cutting sheet')
head(c,'SKY OBSERVATIONS / MATCHING WINDOWS','CONSTELLATION WINDOWS','Cut the cards and dashed openings before play. Keep every arrow.')
card(c,'Lyra',18,398);card(c,'Cygnus',306,398);card(c,'Aquila',162,98)
txt(c,36,81,'OPAQUE CARDSTOCK / PRINTED SIDE UP / ROTATION ALLOWED',7,MUTE)
scale(c,61)
txt(c,278,59,'PRINT AT 100% / ACTUAL SIZE',7,MUTE)
txt(c,36,28,'Cut solid borders; remove dashed interiors. Use the same print scale as the map.',6.8,MUTE)
c.showPage();c.save()

def block(c,y,label,lines):
 txt(c,36,y,label,10,INK,'Medium')
 for i,s in enumerate(lines):txt(c,36,y-19-i*15,s,8.5,MUTE)

c=new('03_Preparation_and_Solutions.pdf','Constellation puzzle - preparation and solutions')
head(c,'DESIGNER COPY / KEEP SEPARATE','PREPARATION & SOLUTIONS','Print edition / map and masks only / US letter portrait')
block(c,656,'01 / PRINT AT MATCHING SCALE',[
 'Print the map on plain white paper and the windows on opaque cardstock.',
 'Use single-sided, 100% / Actual size for both. Disable Fit / Shrink.',
 'Measure both scale bars: each must be exactly 1 inch (25.4 mm).',
 'Each finished window card measures 4 x 4 inches.'])
block(c,558,'02 / CUT AND PREPARE',[
 'Cut around the three solid card borders. The two upper cards share an edge.',
 'Remove the whole area inside each dashed outline; keep the arrow marks.',
 'Aquila has one open interior: do not add an island, bridge or extra holes.',
 'Keep the three cards printed side up. Discard the cut paper.'])
block(c,460,'03 / PLACE FOR PLAY',[
 'Provide the map and all three prepared window cards at the start.',
 'For each card, place its labelled corner on the corresponding named star.',
 'Rotate until stars sit just inside all four arrowed corners.',
 'Count every star visible through the complete opening.'])
line(c,36,365,576,365,INK,.8)
txt(c,36,344,'LYRA',9,INK,'Medium');txt(c,230,344,'CYGNUS',9,INK,'Medium');txt(c,424,344,'AQUILA',9,INK,'Medium')
for x,count,star in [(36,'6','Vega'),(230,'9','Deneb'),(424,'8','Altair')]:
 txt(c,x,306,count,30,INK,'Medium');txt(c,x+40,309,'stars',9,MUTE);txt(c,x,287,'Start: '+star,8,MUTE)
block(c,251,'04 / CHECK A PHYSICAL COPY',[
 'Confirm every arrow survives cutting and each opening shows its count.',
 'Try the cards on the printed map; reject misleading or ambiguous fits.',
 'Watch a fresh player align and count before calling the puzzle tested.',
 'At reset, return the map and all three intact, already-cut cards.'])
block(c,151,'CODE ORDER IS STILL OPEN',[
 "The uncle's dated observation notes will order the counts.",
 'Those notes and dates are not yet written. Do not assume 698.',
 'No envelope label or cipher sheet is included in this print set.'])
footer(c,'Constellation window puzzle / Preparation','1 / 2')
c.showPage()
head(c,'DESIGNER COPY / KEEP SEPARATE','PLACEMENT KEY','Coloured lines show the patterns. Circles identify the four alignment stars.')
chart(c,True)
txt(c,36,110,'Lyra 6 / Cygnus 9 / Aquila 8. Count all dots in each opening.',8)
txt(c,36,91,'Digital check: no alternative four-corner correspondence with named anchor.',6.9,MUTE)
txt(c,36,78,'Model tolerance: 3 pt per star centre. Physical cutting / playtest pending.',6.9,MUTE)
txt(c,36,65,'Selected catalogue stars only; omitted neighbours are not moved or relocated.',6.9,MUTE)
footer(c,'HYG v4.1 / David Nash / CC BY-SA 4.0 / Adapted','2 / 2')
c.showPage();c.save()

# Exact vector cutting layer: solid exterior, dashed single hole, 72 SVG units/inch.
def dpath(coords):
 return 'M '+' L '.join(f'{x:.4f},{792-y:.4f}' for x,y in coords)+' Z'
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="8.5in" height="11in" viewBox="0 0 612 792">',
 '<title>Constellation window cutting paths - exact scale</title>',
 '<desc>Geometry only. Keep the arrows and labels from the printable PDF on the retained cards.</desc>',
 '<g fill="none" stroke="black" stroke-width="0.65">']
for name,(x,y) in zip(G,[(18,398),(306,398),(162,98)]):
 svg.append(f'<rect x="{x}" y="{792-y-288}" width="288" height="288" rx="5"/>')
 shift=G[name]['card_shift'];coords=[(px+shift[0],py+shift[1]) for px,py in G[name]['shape'].exterior.coords]
 svg.append(f'<path id="{name}" stroke-dasharray="3 2" d="{dpath(coords)}"/>')
svg.append('</g></svg>');(OUT/'Window_Cutting_Paths.svg').write_text('\n'.join(svg),encoding='utf-8')

shutil.copy2(AUDIT,OUT/'geometry-audit.json')
manifest={'edition':'Finished print artwork - physical test pending','geometry_source_sha256':hashlib.sha256(AUDIT.read_bytes()).hexdigest(),
 'same_geometry_as_v1':True,'named_anchor_required':True,'print_scale_percent':100,'page_size_pt':[612,792],
 'page_counts':{'01_Star_Map.pdf':1,'02_Constellation_Windows.pdf':1,'03_Preparation_and_Solutions.pdf':2},
 'physical_test':'not performed','code_order':'unassigned'}
for name,n in manifest['page_counts'].items():
 with pdfplumber.open(OUT/name) as pdf:
  assert len(pdf.pages)==n
  for p in pdf.pages:
   assert (p.width,p.height)==(612,792)
   assert all(-.1<=ch['x0']<ch['x1']<=612.1 and -.1<=ch['top']<ch['bottom']<=792.1 for ch in p.chars),name
for name,g in G.items():
 visible={s['hip'] for s in A['printed_stars'] if g['shape'].covers(Point(s['xy']))}
 assert visible==set(g['node_hips'].values())
 assert not g['shape'].interiors
triangle=Polygon([G['Aquila']['xy'][k] for k in ['delta','lambda','theta']])
assert not any(triangle.contains(Point(s['xy'])) for s in A['printed_stars'])
(OUT/'production-manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
(OUT/'README.txt').write_text('''CONSTELLATION WINDOWS - FINISHED PRINT ARTWORK
Print 01 and 02 at 100% / Actual size on US letter, single-sided.
Map: white paper. Cutouts: opaque cardstock. Measure both 1-inch scale bars.
03 is the designer preparation and solution guide. Keep it out of player materials.
Window_Cutting_Paths.svg is an optional exact-scale geometry layer; it omits printed
arrows/labels and is not a substitute for the illustrated player cutting sheet.
Do not let cutting software resize it. Use the PDF for manual preparation.

Same stars, shapes and dimensions as the audited prototype. No new answer/order.
Counts: Lyra 6, Cygnus 9, Aquila 8. Named reference anchor is required for each fit.
Physical print, cutting, alignment and playability remain UNTESTED.
The uncle's observation notes/dates and final envelope code remain to be authored.

Source: HYG v4.1, David Nash / Astronexus, CC BY-SA 4.0.
https://github.com/astronexus/HYG-Database
https://creativecommons.org/licenses/by-sa/4.0/
Adaptations: catalogue selection, simplified companions, projection, omitted background
stars, outlines and layout. Adapted chart shared under CC BY-SA 4.0.
The sky is not actually empty in omitted regions. Geometry and source hashes are
provided in geometry-audit.json and production-manifest.json.
Builder: source/build_constellation_final.py (ReportLab, numpy, Shapely, pypdf,
pdfplumber; IBM Plex Mono fonts from the shared EscapeBackpack/Fonts directory).
''',encoding='utf-8')
print('Finished artwork: 3 PDFs / 4 pages; unchanged 6/9/8 geometry, text bounds and Aquila interior verified.')
