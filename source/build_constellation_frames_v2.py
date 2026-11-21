"""Square chart and simultaneously fitting, constant-width constellation frames."""
from pathlib import Path
import itertools,json,math,zipfile,shutil
import numpy as np
from shapely.geometry import Point,Polygon,box
from shapely.ops import nearest_points
from shapely.affinity import affine_transform,rotate,translate
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor,white
import pdfplumber

R=Path(__file__).resolve().parents[1];O=R/'output/pdf/constellation-frames-v2';O.mkdir(parents=True,exist_ok=True)
A=json.loads((R/'assets/shaped-constellations-v1/geometry-audit-v1.json').read_text())
SPEC=json.loads((R/'assets/lyra-cygnus-aquila-v1/selected-stars-v1.json').read_text())
F=R.parent/'EscapeBackpack/Fonts'
for name,p in [('Mono',F/'IBM_Plex_Mono/IBMPlexMono-Regular.ttf'),('Medium',F/'IBM_Plex_Mono/IBMPlexMono-Medium.ttf'),('Hand',F/'Nothing_You_Could_Do/NothingYouCouldDo-Regular.ttf')]:pdfmetrics.registerFont(TTFont(name,str(p)))
INK=HexColor('#233746');MUTE=HexColor('#617580');GRID=HexColor('#E1E7EB')
S=1.18;EDGE=7.5/25.4*72;SIZE=576
def xy(p):return np.array([(p[0]-306)*S+288,(p[1]-393)*S+288])
stars=[{**s,'xy':xy(s['xy']).tolist()} for s in A['printed_stars'] if all(2<v<574 for v in xy(s['xy']))]
byhip={s['hip']:s for s in stars};G={}
for n,g in A['groups'].items():
 opening=affine_transform(Polygon(g['window_polygon']),[S,0,0,S,288-306*S,288-393*S])
 outer=opening.buffer(EDGE,quad_segs=16);ring=outer.difference(opening)
 assert outer.geom_type=='Polygon' and not outer.interiors
 assert ring.geom_type=='Polygon' and len(ring.interiors)==1
 assert box(0,0,SIZE,SIZE).contains(outer)
 G[n]={**g,'opening':opening,'outer':outer,'ring':ring,'anchors':np.array([xy(p) for p in g['alignment_xy']]),
       'points':{k:np.array(byhip[h]['xy']) for k,h in g['node_hips'].items()}}
for a,b in itertools.combinations(G,2):assert G[a]['outer'].disjoint(G[b]['outer']),(a,b)

def txt(c,x,y,t,size=9,font='Mono',color=INK):
 c.setFillColor(color);c.setFont(font,size);c.drawString(x,y,t)
def line(c,a,b,color=MUTE,width=.5):
 c.setStrokeColor(color);c.setLineWidth(width);c.line(*a,*b)
def ppath(c,poly):
 p=c.beginPath();pts=list(poly.exterior.coords);p.moveTo(*pts[0])
 for pt in pts[1:]:p.lineTo(*pt)
 p.close();return p
def new(fn,size,title):
 c=canvas.Canvas(str(O/fn),pagesize=size);c.setTitle(title);c.setAuthor('Escape Backpack');return c
def project(ra,dec):
 a,d,a0,d0=map(math.radians,[ra*15,dec,294,27]);den=math.sin(d0)*math.sin(d)+math.cos(d0)*math.cos(d)*math.cos(a-a0)
 if den<.7:return None
 return (-math.cos(d)*math.sin(a-a0)/den*180/math.pi,(math.cos(d0)*math.sin(d)-math.sin(d0)*math.cos(d)*math.cos(a-a0))/den*180/math.pi)
ps=[project(byhip[h]['ra'],byhip[h]['dec']) for g in G.values() for h in g['node_hips'].values()]
xlo,xhi=min(p[0] for p in ps)-7,max(p[0] for p in ps)+7;ylo,yhi=min(p[1] for p in ps)-6,max(p[1] for p in ps)+6
oldscale=min(500/(xhi-xlo),500/(yhi-ylo));mx,my=(xlo+xhi)/2,(ylo+yhi)/2
def screen(p):return (288+(p[0]-mx)*oldscale*S,288+(p[1]-my)*oldscale*S)
for s in stars:assert np.linalg.norm(np.array(screen(project(s['ra'],s['dec'])))-s['xy'])<1e-8

def chart(c):
 c.saveState();p=c.beginPath();p.rect(0,0,576,576);c.clipPath(p,stroke=0,fill=0)
 c.setStrokeColor(GRID);c.setLineWidth(.35)
 for mode,values in [('dec',range(-10,71,10)),('ra',range(17,23))]:
  for v in values:
   points=[project(ra/100,v) for ra in range(1550,2401,4)] if mode=='dec' else [project(v,d) for d in range(-20,76)]
   pts=[screen(p) for p in points if p is not None];p=c.beginPath();p.moveTo(*pts[0])
   for pt in pts[1:]:p.lineTo(*pt)
   c.drawPath(p)
 for s in stars:c.setFillColor(INK);c.circle(*s['xy'],1.25*S,fill=1,stroke=0)
 for n,g in G.items():
  x,y=g['points']['alpha'];name={'Lyra':'Vega','Cygnus':'Deneb','Aquila':'Altair'}[n]
  line(c,(x+2*S,y+2*S),(x+6*S,y+6*S),MUTE,.4);txt(c,x+7*S,y+7*S,name,7*S,color=MUTE)
 c.restoreState()

# Labels must be wholly on the retained 7.5 mm band. Main-star label is local to its arrow.
def find_label(g,text,size,reference=None,used=()):
 w=pdfmetrics.stringWidth(text,'Medium',size);h=size+2
 safe=g['ring'].buffer(-1)
 boundary=g['opening'].exterior
 candidates=[]
 for distance in np.arange(0,boundary.length,2):
  q=boundary.interpolate(distance);near=np.array(q.coords[0])
  for offset in [EDGE*.5,EDGE*.6,EDGE*.4]:
   # Outward normal from a point towards the exterior.
   q0=np.array(boundary.interpolate((distance-.8)%boundary.length).coords[0]);q1=np.array(boundary.interpolate((distance+.8)%boundary.length).coords[0]);t=q1-q0;t/=np.linalg.norm(t)
   for u in [np.array([-t[1],t[0]]),np.array([t[1],-t[0]])]:
    pos=near+u*offset
    if reference is not None and np.linalg.norm(pos-reference)>55:continue
    for angle in [0,90,-90,30,-30,60,-60]:
     b=rotate(box(-w/2,-h/2,w/2,h/2),angle,origin=(0,0));b=translate(b,xoff=pos[0],yoff=pos[1])
     if safe.covers(b) and all(b.distance(old)>4 for old in used):
      score=(abs(angle)*.15)+(np.linalg.norm(pos-reference) if reference is not None else -pos[1]*.015)
      candidates.append((score,pos,angle,b))
 if not candidates:raise RuntimeError('Cannot fit label '+text)
 _,pos,angle,b=min(candidates,key=lambda z:z[0]);return {'text':text,'xy':pos.tolist(),'angle':angle,'size':size,'box':b}

for n,g in G.items():
 arrows=[];arrowboxes=[]
 for pt in g['anchors']:
  q=np.array(nearest_points(g['opening'].boundary,Point(pt))[0].coords[0]);u=q-pt;u/=np.linalg.norm(u);v=np.array([-u[1],u[0]])
  tip=q+u*1.5;tail=q+u*9
  tri=[tip,tip+u*4+v*1.7,tip+u*4-v*1.7]
  arrows.append((tail,tip,tri));arrowboxes.append(Polygon(tri).union(Point(tail).buffer(.8)).convex_hull)
 main=find_label(g,'MAIN STAR',5.8,g['points']['alpha'],arrowboxes)
 name=find_label(g,n.upper(),7.5,None,[main['box'],*arrowboxes])
 g['labels']=[main,name];g['arrows']=arrows

def frame(c,n,fill=True):
 g=G[n]
 if fill:
  p=ppath(c,g['outer']);pts=list(g['opening'].exterior.coords);p.moveTo(*pts[0])
  for pt in pts[1:]:p.lineTo(*pt)
  p.close();c.setFillColor(white);c.setStrokeColor(INK);c.setLineWidth(.55);c.drawPath(p,fill=1,stroke=0,fillMode=0)
 c.setStrokeColor(INK);c.setLineWidth(.55);c.drawPath(ppath(c,g['outer']),stroke=1,fill=0)
 c.setDash(3,2);c.setStrokeColor(MUTE);c.drawPath(ppath(c,g['opening']),stroke=1,fill=0);c.setDash()
 for tail,tip,tri in g['arrows']:
  line(c,tail,tip,INK,.7);p=c.beginPath();p.moveTo(*tri[0]);p.lineTo(*tri[1]);p.lineTo(*tri[2]);p.close();c.setFillColor(INK);c.drawPath(p,fill=1,stroke=0)
 for label in g['labels']:
  c.saveState();c.translate(*label['xy']);c.rotate(label['angle']);w=pdfmetrics.stringWidth(label['text'],'Medium',label['size'])
  txt(c,-w/2,-label['size']*.33,label['text'],label['size'],'Medium');c.restoreState()

c=new('01_Star_Chart_8in.pdf',(576,576),'Star chart - 8 inch square');chart(c);c.showPage();c.save()
c=new('02_Constellation_Frames.pdf',(612,792),'Constellation frames - 7.5 mm border')
txt(c,36,754,'CONSTELLATION FRAMES',16,'Medium');txt(c,36,734,'Cut outer solid lines and remove dashed interiors.',8,color=MUTE)
c.saveState();c.translate(18,108)
for n in G:frame(c,n)
c.restoreState();txt(c,36,74,'Opaque cardstock. Print at 100% / Actual size.',8)
line(c,(36,52),(108,52),INK,.7);line(c,(36,49),(36,55),INK,.7);line(c,(108,49),(108,55),INK,.7);txt(c,118,49,'1 inch / 25.4 mm',7,color=MUTE)
txt(c,36,28,'Keep all arrows and labels. All three frames fit on the board together.',7,color=MUTE)
c.showPage();c.save()

c=new('03_Uncles_Note_4x6.pdf',(288,432),'Sky observations - constellation reference note')
txt(c,18,399,'SKY OBSERVATIONS',12,'Medium');line(c,(18,389),(270,389),INK,.65)
txt(c,18,369,'Date',8.5);txt(c,160,369,'Time',8.5);txt(c,18,345,'Location',8.5)
for a,b in [((46,366),(142,366)),((188,366),(270,366)),((65,342),(270,342))]:line(c,a,b,MUTE,.4)
for y,t in [(304,'Start with the main star.'),(279,'Then turn the frame until'),(254,'all four corners find a star.'),
 (209,'Lyra - Vega'),(179,'Cygnus - Deneb'),(149,'Aquila - Altair'),(99,'Count every star you can see'),(74,'through each opening.')]:txt(c,22,y,t,11.5,'Hand')
c.showPage();c.save()

c=new('04_Preparation_and_Key.pdf',(612,792),'Frame puzzle - preparation and fit key')
txt(c,36,750,'PREPARATION & FIT KEY',20,'Medium');txt(c,36,729,'Designer only / revised square board and narrow frames',8,color=MUTE)
instructions=[
 'Print all files at 100% / Actual size, single-sided. Disable Fit / Shrink.',
 'The chart page is 8 x 8 inches. Centre it on letter paper, then trim square.',
 'The note page is 4 x 6 inches. Centre it on letter paper, then trim to size.',
 'Print the frame sheet on opaque cardstock. Its scale bar must be 1 inch.',
 'Cut each outer solid contour; remove its complete dashed interior.',
 'Retain every arrow and both labels. The band is 7.5 mm wide.',
 'Give players the square chart, all three prepared frames and the note.',
 'The named stars remain on the chart and note; frames say only MAIN STAR.',
 'All three frames sit together in the intended positions shown below.']
for i,t in enumerate(instructions):txt(c,36,703-15*i,t,8)
# Key is reduced for the guide, explicitly not a cutting template.
c.saveState();c.translate(171,250);c.scale(.47,.47);chart(c)
for n in G:frame(c,n)
c.restoreState()
txt(c,36,226,'Counts: Lyra 6 / Cygnus 9 / Aquila 8. Key above is reduced.',8,'Medium')
txt(c,36,207,'At reset, return the chart, all three frames and the observation note.',8)
for i,t in enumerate([
 'Checked digitally: frames are disjoint at their correct positions; all target',
 'dots remain visible; no island or printed dots in Aquila\'s central triangle.',
 'Fit evidence uses all four marks and the note\'s named-star mapping. Geometry',
 'is uniformly enlarged 18%; no positions or constellations are independently moved.',
 'Physical cutting, alignment and player testing remain pending.',
 'Date/time/location on the note are deliberately blank. The dated count-order',
 'clue and final envelope code remain unassigned. This note supplies star pairings.']):txt(c,36,177-i*13,t,7.6,color=MUTE)
txt(c,36,52,'Chart: HYG v4.1 / David Nash / CC BY-SA 4.0. Adapted selection/projection.',6.6,color=MUTE)
txt(c,36,38,'github.com/astronexus/HYG-Database / creativecommons.org/licenses/by-sa/4.0/',6.6,color=MUTE)
c.showPage();c.save()

# Verification: counts, simultaneous placement, text restrictions, sizing, vector bounds.
for n,g in G.items():
 visible={s['hip'] for s in stars if g['opening'].covers(Point(s['xy']))}
 assert visible==set(g['node_hips'].values())
 assert min(g['opening'].boundary.distance(Point(s['xy'])) for s in stars if s['hip'] in visible)>3+1.25*S
g=G['Aquila'];triangle=Polygon([g['points'][k] for k in ['delta','lambda','theta']]);assert not any(triangle.contains(Point(s['xy'])) for s in stars)
sizes={'01_Star_Chart_8in.pdf':(576,576),'02_Constellation_Frames.pdf':(612,792),'03_Uncles_Note_4x6.pdf':(288,432),'04_Preparation_and_Key.pdf':(612,792)}
for fn,size in sizes.items():
 with pdfplumber.open(O/fn) as pdf:
  assert len(pdf.pages)==1 and (pdf.pages[0].width,pdf.pages[0].height)==size
  p=pdf.pages[0];assert all(-.1<=c['x0']<c['x1']<=size[0]+.1 and -.1<=c['top']<c['bottom']<=size[1]+.1 for c in p.chars),fn
  if fn.startswith('01'):assert set(p.extract_text().split())=={'Vega','Deneb','Altair'}
  if fn.startswith('02'):assert not any(name in p.extract_text() for name in ['Vega','Deneb','Altair'])
audit={'scale_relative_to_v1':S,'frame_band_mm':7.5,'board_size_in':[8,8],'physical_test':'not performed',
 'named_star_mapping_on':'uncle note','star_count':len(stars),'printed_stars':stars,
 'frames':{n:{'count':g['count'],'opening':list(g['opening'].exterior.coords),'outer':list(g['outer'].exterior.coords),
  'alignment_xy':g['anchors'].tolist(),'named_reference_hip':g['named_reference_hip'],
  'labels':[{k:v for k,v in label.items() if k!='box'} for label in g['labels']]} for n,g in G.items()},
 'pairwise_outer_clearance_mm':{a+' / '+b:G[a]['outer'].distance(G[b]['outer'])/72*25.4 for a,b in itertools.combinations(G,2)},
 'unique_correspondence_evidence':'Inherited conservative v1 distance-bound audit with named anchor, at 3 pt or less in enlarged geometry; square crop only removes background stars.'}
(O/'geometry-audit-v2.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
# SVG only cut paths, exact dimensions; printable frame PDF contains required ink labels.
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="8.5in" height="11in" viewBox="0 0 612 792"><g fill="none" stroke="black" stroke-width="0.55">']
for n,g in G.items():
 for kind in ['outer','opening']:
  pts=[(x+18,792-(y+108)) for x,y in g[kind].exterior.coords];d='M '+' L '.join(f'{x:.4f},{y:.4f}' for x,y in pts)+' Z'
  svg.append(f'<path id="{n}-{kind}" d="{d}"/>')
svg.append('</g></svg>');(O/'Frame_Cutting_Paths.svg').write_text('\n'.join(svg),encoding='utf-8')
(O/'README.txt').write_text('''REVISED CONSTELLATION FRAME SET
01: plain 8-inch square star chart. Only star-name labels, dots and graticule.
02: constellation frames, each with a 7.5 mm band. Print on opaque cardstock.
03: uncle's 4 x 6 observation note containing the constellation/main-star pairs.
04: designer preparation and reduced simultaneous-placement key. Keep separate.
Print all at 100% / Actual size. Centre custom-size PDFs on letter paper and trim.
Cut solid outer frame contours and remove the dashed interiors. Keep all ink arrows.
SVG is optional cutting geometry only; it does not include required printed ink.

All three frames fit simultaneously at the intended positions. All geometry enlarged
uniformly by 18% from v1 to preserve the complete 7.5 mm border without overlap.
The square crop removes only background stars, never the 23 target stars. No star
coordinates are independently moved. Target counts remain 6 / 9 / 8.
Four corner markers and a named-anchor mapping are still required for fit uniqueness.
The anchor names now appear on the uncle note instead of the frames. MAIN STAR is
the generic reference-corner label; other arrows retain the remaining constraints.
Physical cutting, print fit and player testing remain pending. No final code order.
The note is candidate wording/handwriting and deliberately has blank date/time/location.

HYG v4.1, David Nash / Astronexus, CC BY-SA 4.0.
https://github.com/astronexus/HYG-Database
https://creativecommons.org/licenses/by-sa/4.0/
Adaptations: selection, projection, simplified companions, background omissions,
outlines and layout. Adapted chart shared under the same licence. Omissions do not
mean those areas of the real sky are empty. Source: source/build_constellation_frames_v2.py.
Dependencies: ReportLab, numpy, Shapely, pdfplumber and shared IBM Plex Mono /
Nothing You Could Do fonts. JSON documents exact polygons, anchors and clearances.
''',encoding='utf-8')
print('Verified: 4 one-page PDFs; 7.5 mm frames fit simultaneously; counts 6/9/8; frame labels generic.')
print(audit['pairwise_outer_clearance_mm'])
