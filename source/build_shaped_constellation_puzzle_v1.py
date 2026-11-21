"""Selected-star player map and one-piece silhouette windows, at matching scale."""
from pathlib import Path
import itertools,json,math
import numpy as np
from shapely.geometry import Point,LineString,Polygon
from shapely.ops import unary_union,nearest_points
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor,white
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets/shaped-constellations-v1';OUT.mkdir(parents=True,exist_ok=True)
CAT=json.loads((ROOT/'source/star-chart-v1/bright-stars-hyg-v41.json').read_text())
SPEC=json.loads((ROOT/'assets/lyra-cygnus-aquila-v1/selected-stars-v1.json').read_text())
groups=SPEC['groups'];stars=CAT['stars'];byhip={s['hip']:s for s in stars}
font=ROOT.parent/'EscapeBackpack/Fonts/IBM_Plex_Mono'
for n,f in [('Plex','IBMPlexMono-Regular.ttf'),('Medium','IBMPlexMono-Medium.ttf')]:
    pdfmetrics.registerFont(TTFont(n,str(font/f)))
INK=HexColor('#263846');MUTED=HexColor('#65747E');GRID=HexColor('#E1E7EB')
DOT=1.25;RIM=9.;TOL=3.0  # pt: digital star-centre acceptance, not a physical pass

def project(ra,dec):
    a,d=math.radians(ra*15),math.radians(dec)
    a0,d0=math.radians(19.6*15),math.radians(27)
    den=math.sin(d0)*math.sin(d)+math.cos(d0)*math.cos(d)*math.cos(a-a0)
    if den<.7:return None
    return (-math.cos(d)*math.sin(a-a0)/den*180/math.pi,
            (math.cos(d0)*math.sin(d)-math.sin(d0)*math.cos(d)*math.cos(a-a0))/den*180/math.pi)

targetids={i for g in groups.values() for i in g['nodes'].values()}
points=[project(byhip[i]['ra'],byhip[i]['dec']) for i in targetids]
xlo,xhi=min(p[0] for p in points)-7,max(p[0] for p in points)+7
ylo,yhi=min(p[1] for p in points)-6,max(p[1] for p in points)+6
scale=min(500/(xhi-xlo),500/(yhi-ylo));mx,my=(xlo+xhi)/2,(ylo+yhi)/2
def screen(p):return np.array([306+(p[0]-mx)*scale,393+(p[1]-my)*scale])

anchor_keys={'Lyra':['alpha','epsilon','beta','gamma'],
             'Cygnus':['alpha','kappa','zeta','beta'],
             'Aquila':['alpha','epsilon','lambda','theta']}
for name,g in groups.items():
    g['xy']={k:screen(project(byhip[i]['ra'],byhip[i]['dec'])) for k,i in g['nodes'].items()}
    corridors=unary_union([LineString([g['xy'][a],g['xy'][b]]).buffer(RIM,quad_segs=12)
                          for a,b in g['edges']])
    assert corridors.geom_type=='Polygon'
    # Fill every internal hole: no loose paper islands, including Aquila's triangle.
    g['shape']=Polygon(corridors.exterior).simplify(.3,preserve_topology=True)
    assert len(g['shape'].interiors)==0
    g['anchors']=[g['nodes'][k] for k in anchor_keys[name]]
    g['anchor_xy']=np.array([g['xy'][k] for k in anchor_keys[name]])
    x0,y0,x1,y1=g['shape'].bounds
    g['centre']=np.array([(x0+x1)/2,(y0+y1)/2])
    assert x1-x0<250 and y1-y0<208,(name,g['shape'].bounds)

windows=[g['shape'] for g in groups.values()]
exclusion=unary_union([w.buffer(TOL+DOT+1) for w in windows])
label_boxes={}
for name,g in groups.items():
    px,py=g['xy']['alpha'];label={'Lyra':'Vega','Cygnus':'Deneb','Aquila':'Altair'}[name]
    width=pdfmetrics.stringWidth(label,'Plex',7)
    label_boxes[name]=Polygon([(px+5,py+4),(px+9+width,py+4),
                               (px+9+width,py+15),(px+5,py+15)])
printed=[]
omitted_in_windows=[]
for s in sorted(stars,key=lambda s:(s['hip'] not in targetids,s['mag'])):
    pos=project(s['ra'],s['dec'])
    if pos is None:continue
    p=screen(pos)
    if not(44<p[0]<568 and 138<p[1]<648):continue
    if s['hip'] not in targetids:
        if any(box.buffer(DOT+1).covers(Point(p)) for box in label_boxes.values()):continue
        if exclusion.covers(Point(p)):
            omitted_in_windows.append(s['hip']);continue
        if any(np.linalg.norm(p-t['xy'])<6 for t in printed):continue
    printed.append({**s,'xy':p,'target':s['hip'] in targetids})
assert targetids<={s['hip'] for s in printed}
initial_count=len(printed)


def possible_correspondences(g):
    """Conservative four-anchor search using all six pair distances.

    If four points can align with <= TOL error each, every pair distance differs
    by <= 2*TOL. Searching these bounds covers all rotations and reflections,
    with the labelled corner required on its named reference star. No sampled
    angles or least-squares minimax assumptions are used.
    """
    p=np.array([s['xy'] for s in printed])
    d=np.linalg.norm(p[:,None,:]-p[None,:,:],axis=2)
    a=g['anchor_xy']
    # Use the farthest pair first and the largest-area third point to prune early.
    first=max(itertools.combinations(range(4),2),key=lambda ij:np.linalg.norm(a[ij[0]]-a[ij[1]]))
    rest=[i for i in range(4) if i not in first]
    u=a[first[1]]-a[first[0]]
    third=max(rest,key=lambda k:abs(u[0]*(a[k]-a[first[0]])[1]-u[1]*(a[k]-a[first[0]])[0]))
    order=[*first,third,next(k for k in rest if k!=third)]
    aa=a[order];ad=np.linalg.norm(aa[:,None,:]-aa[None,:,:],axis=2)
    intended=tuple(g['anchors'][k] for k in order)
    reference_hip=g['nodes']['alpha']
    reference_slot=intended.index(reference_hip)
    reference_index=next(i for i,s in enumerate(printed) if s['hip']==reference_hip)
    alternatives=[];seen=set()
    for i,j in zip(*np.where((np.abs(d-ad[0,1])<=2*TOL)&(d>0))):
        if reference_slot==0 and i!=reference_index:continue
        if reference_slot==1 and j!=reference_index:continue
        kk=np.where((np.abs(d[i]-ad[0,2])<=2*TOL)&(np.abs(d[j]-ad[1,2])<=2*TOL))[0]
        for k in kk:
            if k in (i,j):continue
            if reference_slot==2 and k!=reference_index:continue
            ll=np.where((np.abs(d[i]-ad[0,3])<=2*TOL)&
                        (np.abs(d[j]-ad[1,3])<=2*TOL)&
                        (np.abs(d[k]-ad[2,3])<=2*TOL))[0]
            for l in ll:
                if l in (i,j,k):continue
                if reference_slot==3 and l!=reference_index:continue
                ids=tuple(printed[v]['hip'] for v in (i,j,k,l))
                if ids==intended:continue
                # Correct stars with a different correspondence are also tested.
                if ids not in seen:
                    seen.add(ids);alternatives.append(ids)
    return alternatives


full_printed=printed
printed=[s for s in printed if s['target']]
for name,g in groups.items():
    candidates=[anchor_keys[name]]+[list(keys) for keys in itertools.combinations(g['nodes'],4)
                                  if set(keys)!=set(anchor_keys[name])]
    for keys in candidates:
        if 'alpha' not in keys:continue
        g['anchors']=[g['nodes'][k] for k in keys]
        g['anchor_xy']=np.array([g['xy'][k] for k in keys])
        if not possible_correspondences(g):
            g['anchor_keys']=keys
            break
    else:raise RuntimeError(f'No unambiguous four marks among target stars for {name} at {TOL} pt.')
printed=full_printed

removed_false_matches=[]
for iteration in range(30):
    alternatives={name:possible_correspondences(g) for name,g in groups.items()}
    false=[ids for options in alternatives.values() for ids in options]
    if not false:break
    freq={}
    for ids in false:
        candidates=set(ids)-targetids
        if not candidates:
            raise RuntimeError('Target stars alone form a competing anchor pattern; redesign marks/tolerance.')
        for i in candidates:freq[i]=freq.get(i,0)+1
    remove=max(freq,key=freq.get)
    printed=[s for s in printed if s['hip']!=remove]
    removed_false_matches.append(remove)
else:raise RuntimeError('Background selection did not converge to unique alignment.')

for name,g in groups.items():
    visible=[s for s in printed if g['shape'].covers(Point(s['xy']))]
    assert {s['hip'] for s in visible}==set(g['nodes'].values()),name
    g['count']=len(visible)
    g['clearance_pt']=min(g['shape'].boundary.distance(Point(s['xy'])) for s in visible)
    assert g['clearance_pt']>TOL+DOT
    print(f'{name}: {g["count"]} visible stars; no alternative four-corner correspondence at {TOL} pt')


def text(c,x,y,t,size=9,col=INK,face='Plex'):
    c.setFillColor(col);c.setFont(face,size);c.drawString(x,y,t)


def polygon_path(c,poly,shift=(0,0)):
    path=c.beginPath();coords=list(poly.exterior.coords)
    path.moveTo(coords[0][0]+shift[0],coords[0][1]+shift[1])
    for x,y in coords[1:]:path.lineTo(x+shift[0],y+shift[1])
    path.close();return path


def scale_check(c,y=67):
    text(c,36,y+17,'Print at 100% / Actual size. Use the same setting for both sheets.',7.5,MUTED)
    c.setStrokeColor(INK);c.setLineWidth(.7);c.line(36,y,108,y)
    c.line(36,y-3,36,y+3);c.line(108,y-3,108,y+3)
    text(c,116,y-2,'1 inch / 25.4 mm',7,MUTED)


def header(c,title,subtitle):
    text(c,36,751,'SPACE EXPLORATION / OBSERVATION FILES',8,MUTED)
    text(c,36,725,title,20,INK,'Medium')
    text(c,36,704,subtitle,8,MUTED)


def chart(c,key=False):
    c.setFillColor(HexColor('#FAFBFC'));c.setStrokeColor(GRID);c.setLineWidth(.5)
    c.roundRect(36,130,540,526,6,fill=1,stroke=1)
    clip=c.beginPath();clip.rect(37,131,538,524)
    c.saveState();c.clipPath(clip,stroke=0,fill=0)
    c.setStrokeColor(GRID);c.setLineWidth(.3)
    for dec in range(-10,71,10):
        ps=[project(ra/100,dec) for ra in range(1550,2401,4)]
        ps=[screen(p) for p in ps if p is not None]
        path=c.beginPath();path.moveTo(*ps[0])
        for p in ps[1:]:path.lineTo(*p)
        c.drawPath(path)
    for ra in range(17,23):
        ps=[project(ra,d) for d in range(-20,76)]
        ps=[screen(p) for p in ps if p is not None]
        path=c.beginPath();path.moveTo(*ps[0])
        for p in ps[1:]:path.lineTo(*p)
        c.drawPath(path)
    for s in printed:
        c.setFillColor(INK);c.circle(*s['xy'],DOT,fill=1,stroke=0)
    for name,g in groups.items():
        p=g['xy']['alpha'];label={'Lyra':'Vega','Cygnus':'Deneb','Aquila':'Altair'}[name]
        c.setStrokeColor(MUTED);c.setLineWidth(.4)
        c.line(p[0]+2,p[1]+2,p[0]+6,p[1]+6)
        text(c,p[0]+7,p[1]+7,label,7,MUTED)
    if key:
        for name,g in groups.items():
            colour=HexColor(g['colour']);c.setStrokeColor(colour);c.setLineWidth(.9)
            c.drawPath(polygon_path(c,g['shape']),fill=0,stroke=1)
            for a,b in g['edges']:c.line(*g['xy'][a],*g['xy'][b])
            c.setFillColor(colour)
            for p in g['xy'].values():c.circle(*p,2,fill=1,stroke=0)
            for p in g['anchor_xy']:c.circle(*p,4,fill=0,stroke=1)
    c.restoreState()


mapfile=OUT/'Star_Chart_Player_v1.pdf'
c=canvas.Canvas(str(mapfile),pagesize=(612,792));c.setTitle('Star chart - player sheet')
header(c,'OBSERVATION CHART','Use the constellation windows to find the uncle\'s star patterns.')
chart(c)
text(c,36,108,'Selected catalogue stars / north up at chart centre / east to the left',7,MUTED)
scale_check(c)
text(c,36,30,'HYG v4.1 / David Nash / CC BY-SA 4.0. Modified selection and projection.',6.5,MUTED)
c.showPage();c.save()


def draw_arrows(c,g,shift):
    # The four marks identify rounded corners. The star belongs just inside each
    # marked cap, not in an extra punched sight hole or on a hidden ring.
    for p in g['anchor_xy']:
        q=np.array(nearest_points(g['shape'].boundary,Point(p))[0].coords[0])
        outward=q-p;outward/=np.linalg.norm(outward)
        tangent=np.array([-outward[1],outward[0]])
        tip=q+outward*1.5+shift
        tail=q+outward*10+shift
        c.setStrokeColor(INK);c.setFillColor(INK);c.setLineWidth(.9)
        c.line(*tail,*tip)
        path=c.beginPath();path.moveTo(*tip)
        path.lineTo(*(tip+outward*5+tangent*2))
        path.lineTo(*(tip+outward*5-tangent*2));path.close()
        c.drawPath(path,fill=1,stroke=0)
        if np.linalg.norm(p-g['xy']['alpha'])<.01:
            label={'Lyra':'Vega','Cygnus':'Deneb','Aquila':'Altair'}[next(n for n,gg in groups.items() if gg is g)]
            width=pdfmetrics.stringWidth(label,'Plex',7)
            for distance in range(4,49,4):
                pos=tail+outward*distance
                lx=pos[0]+3 if outward[0]>=0 else pos[0]-width-3
                ly=pos[1]+2
                box=Polygon([(lx,ly-2),(lx+width,ly-2),(lx+width,ly+8),(lx,ly+8)])
                # Shift back to chart coordinates for the cut-edge intersection check.
                from shapely.affinity import translate
                if not translate(box,xoff=-shift[0],yoff=-shift[1]).intersects(g['shape'].buffer(2)):
                    text(c,lx,ly,label,7,INK);break
            else:raise RuntimeError('Could not place named corner label outside the opening.')


def card(c,name,x,y):
    g=groups[name];shift=np.array([x+144,y+137])-g['centre']
    c.setStrokeColor(INK);c.setLineWidth(.6);c.setFillColor(white)
    c.roundRect(x,y,288,288,5,fill=1,stroke=1)
    text(c,x+14,y+264,name.upper(),13,INK,'Medium')
    start={'Lyra':'Vega','Cygnus':'Deneb','Aquila':'Altair'}[name]
    text(c,x+14,y+249,f'Start at {start}; match all arrows.',7.8,MUTED)
    c.setStrokeColor(HexColor('#8B979F'));c.setLineWidth(.65);c.setDash(3,2)
    c.drawPath(polygon_path(c,g['shape'],shift),stroke=1,fill=0);c.setDash()
    # Preparation label is in the removed paper and vanishes after cutting.
    spot=g['shape'].representative_point()
    text(c,spot.x+shift[0]-12,spot.y+shift[1]-2,'CUT',6,HexColor('#7D8991'))
    draw_arrows(c,g,shift)
    text(c,x+14,y+23,'One star in each marked corner.',7.8,INK)
    text(c,x+14,y+10,'Count all stars inside the window.',7.8,INK)
    # Check the geometry, including arrows, cannot run into title/footer.
    x0,y0,x1,y1=g['shape'].bounds
    assert x0+shift[0]>x+12 and x1+shift[0]<x+276
    assert y0+shift[1]>y+37 and y1+shift[1]<y+237


cutfile=OUT/'Constellation_Shaped_Windows_v1.pdf'
c=canvas.Canvas(str(cutfile),pagesize=(612,792));c.setTitle('Three shaped constellation windows - cut before play')
header(c,'CONSTELLATION WINDOWS','Preparation: cut out the cards; remove the area inside each dashed outline.')
card(c,'Lyra',18,398);card(c,'Cygnus',306,398);card(c,'Aquila',162,98)
scale_check(c,61)
text(c,36,30,'Print on opaque cardstock. Keep the arrows. Place printed side up; turn to find the fit.',6.8,MUTED)
c.showPage();c.save()


keyfile=OUT/'Constellation_Designer_Key_v1.pdf'
c=canvas.Canvas(str(keyfile),pagesize=(612,792));c.setTitle('Designer only - shaped constellation fit key')
header(c,'DESIGNER / FIT KEY','Coloured outlines show the openings. Circled stars are the four alignment corners.')
chart(c,True)
text(c,36,106,'Lyra 6 / Cygnus 9 / Aquila 8. The final code order is not assigned.',8,INK)
text(c,36,87,'Named-star anchor + all four corners: one fit at digital 3 pt centre tolerance.',7,MUTED)
text(c,36,72,'Aquila has one opening, with no stars in its central triangle.',7,MUTED)
text(c,36,57,'Print, cutting, alignment and playability still require a physical test.',7,MUTED)
text(c,36,30,'Selected HYG v4.1 star positions / David Nash / CC BY-SA 4.0. Adapted chart.',6.5,MUTED)
c.showPage();c.save()

audit={'catalogue':CAT['source'],'license':CAT['license'],'initial_printed_star_count':initial_count,
       'final_printed_star_count':len(printed),'background_removed_for_alignment':removed_false_matches,
       'background_excluded_in_window_clearance':omitted_in_windows,
       'star_radius_pt':DOT,'window_corridor_radius_pt':RIM,'anchor_centre_tolerance_pt':TOL,
       'uniqueness_method':possible_correspondences.__doc__,
       'printed_stars':[{**s,'xy':s['xy'].tolist()} for s in printed],
       'groups':{name:{'count':g['count'],'node_hips':g['nodes'],'alignment_hips':g['anchors'],
                      'named_reference_hip':g['nodes']['alpha'],
                      'alignment_xy':g['anchor_xy'].tolist(),'window_polygon':list(g['shape'].exterior.coords),
                      'window_interior_holes':len(g['shape'].interiors),
                      'target_clearance_pt':g['clearance_pt'],'alternative_correspondences':0}
                 for name,g in groups.items()},
       'physical_test':'not performed','final_code_order':'unassigned'}
(OUT/'geometry-audit-v1.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
for file in [mapfile,cutfile,keyfile]:
    pdf=PdfReader(file);assert len(pdf.pages)==1
    assert (float(pdf.pages[0].mediabox.width),float(pdf.pages[0].mediabox.height))==(612,792)
print(f'{len(printed)} plotted stars; {len(removed_false_matches)} background stars omitted to eliminate near-matches.')
print('Three one-page letter PDFs verified.')
