"""Catalogue-based, selected-star chart and cutout prototype. No final game code."""
from pathlib import Path
import itertools, json, math, random
import numpy as np
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor, Color, white
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'source/star-chart-v1/bright-stars-hyg-v41.json'
OUT = ROOT/'assets/constellation-cutouts-v1'
OUT.mkdir(parents=True, exist_ok=True)
FONT = ROOT.parent/'EscapeBackpack/Fonts/IBM_Plex_Mono'
for name, fname in [('Plex','IBMPlexMono-Regular.ttf'),('Medium','IBMPlexMono-Medium.ttf')]:
    pdfmetrics.registerFont(TTFont(name,str(FONT/fname)))
INK = HexColor('#243543')
MUTED = HexColor('#63717B')
GRID = HexColor('#E1E6E9')
ACCENT = HexColor('#B28244')
CAT = json.loads(DATA.read_text(encoding='utf-8'))
STARS = CAT['stars']
BY_NAME = {s['name']:s for s in STARS if s['name']}


def project(star, ra0, dec0):
    a,d = math.radians(star['ra']*15), math.radians(star['dec'])
    a0,d0 = math.radians(ra0*15), math.radians(dec0)
    den = math.sin(d0)*math.sin(d)+math.cos(d0)*math.cos(d)*math.cos(a-a0)
    if den <= .7:
        return None
    # Gnomonic projection, east to the left, north up before panel rotation.
    return np.array([-math.cos(d)*math.sin(a-a0)/den,
                     (math.cos(d0)*math.sin(d)-math.sin(d0)*math.cos(d)*math.cos(a-a0))/den])*180/math.pi


SPECS = [
    ('Aagjuuk','DAYLIGHT', ['Altair','Tarazed'], 54, 508),
    ('Tukturjuit','THE CARIBOU', ['Dubhe','Merak','Phecda','Megrez','Alioth','Mizar','Alkaid'], 155, 310),
    ('Ullaktut','THE RUNNERS', ['Mintaka','Alnilam','Alnitak'], 78, 112),
]
FIELDS=[]
for name,meaning,target_names,span,panel_y in SPECS:
    targets=[BY_NAME[n] for n in target_names]
    ra0=sum(s['ra'] for s in targets)/len(targets)
    dec0=sum(s['dec'] for s in targets)/len(targets)
    pts=np.array([project(s,ra0,dec0) for s in targets])
    _,_,vt=np.linalg.svd(pts-pts.mean(axis=0))
    rotation=vt.copy()
    if np.linalg.det(rotation)<0: rotation[1]*=-1
    # The same rotation and scale are applied to every star in a field.
    rp=pts@rotation.T
    scale=min(span/np.ptp(rp[:,0]), 55/max(np.ptp(rp[:,1]),.01))
    offset=(rp.min(axis=0)+rp.max(axis=0))/2
    def xy(s):
        p=project(s,ra0,dec0)
        return None if p is None else (p@rotation.T-offset)*scale
    target_points=np.array([xy(s) for s in targets])
    low=target_points.min(axis=0)-8
    high=target_points.max(axis=0)+8
    if high[1]-low[1]<30: low[1],high[1]=-15,15
    window=[float(low[0]),float(low[1]),float(high[0]),float(high[1])]
    def inside(p,pad=0):
        return low[0]-pad<=p[0]<=high[0]+pad and low[1]-pad<=p[1]<=high[1]+pad
    selected=[]
    # This is a selected-star atlas. Faint neighbours in the counting window are
    # omitted explicitly, rather than moving stars or pretending to be complete.
    for s in sorted(STARS,key=lambda s:(s['name'] not in target_names,s['mag'])):
        p=xy(s)
        if p is None or abs(p[0])>253 or abs(p[1])>69: continue
        if s['name'] not in target_names and inside(p,3): continue
        if any(np.linalg.norm(p-np.array(t['local']))<7 for t in selected): continue
        selected.append({**s,'local':p.tolist(),'target':s['name'] in target_names})
    assert sorted(s['name'] for s in selected if s['target'])==sorted(target_names)
    origin=np.array([306,panel_y+84])
    for s in selected: s['global']=(origin+s['local']).tolist()
    FIELDS.append({'name':name,'meaning':meaning,'target_names':target_names,'stars':selected,
                   'window':window,'origin':origin.tolist(),'y':panel_y,
                   'ra0':ra0,'dec0':dec0,'scale_pt_per_gnomonic_degree':float(scale),
                   'rotation':rotation.tolist()})

ALL=[s for f in FIELDS for s in f['stars']]
ALL_XY=np.array([s['global'] for s in ALL])
DIST=np.linalg.norm(ALL_XY[:,None,:]-ALL_XY[None,:,:],axis=2)
TOL=4.0  # centre error accepted in the digital search, pt; 1.41 mm


def matches(anchor_points):
    """All triangle correspondences, both faces, continuous rigid rotation.

    Pair-distance filtering cannot reject a match whose per-point error <= TOL.
    Each survivor is refined by rigid Procrustes fitting (rotation/reflection,
    no scale). This searches correspondences, not a sampled angle grid.
    """
    ap=np.array(anchor_points)
    ds=np.linalg.norm(ap[:,None,:]-ap[None,:,:],axis=2)
    result={}
    for i,j in zip(*np.where((np.abs(DIST-ds[0,1])<=2*TOL)&(DIST>0))):
        good=np.where((np.abs(DIST[i]-ds[0,2])<=2*TOL)&
                      (np.abs(DIST[j]-ds[1,2])<=2*TOL))[0]
        for k in good:
            if k in (i,j): continue
            b=ALL_XY[[i,j,k]]
            ac,bc=ap-ap.mean(axis=0),b-b.mean(axis=0)
            u,_,vt=np.linalg.svd(ac.T@bc)
            tr=u@vt
            err=np.linalg.norm(ac@tr-bc,axis=1)
            if max(err)<=TOL:
                key=tuple(sorted((int(i),int(j),int(k))))
                if key not in result or max(err)<result[key]['max_error_pt']:
                    result[key]={'indices':[int(i),int(j),int(k)],
                                 'max_error_pt':float(max(err)),
                                 'reflection':bool(np.linalg.det(tr)<0)}
    return list(result.values())


CHOICES=[]
for fi,f in enumerate(FIELDS):
    x0,y0,x1,y1=f['window']
    pool=[s for s in f['stars'] if abs(s['local'][0])<130 and abs(s['local'][1])<49
          and not (x0-17<s['local'][0]<x1+17 and y0-17<s['local'][1]<y1+17)]
    combos=[]
    for a in itertools.combinations(pool,3):
        p=np.array([s['local'] for s in a])
        v,w=p[1]-p[0],p[2]-p[0]
        area=abs(v[0]*w[1]-v[1]*w[0])/2
        if area<800 or min(np.linalg.norm(p[i]-p[j]) for i,j in [(0,1),(0,2),(1,2)])<35:continue
        # Prefer broad, non-isosceles reference triangles.
        sides=sorted(np.linalg.norm(p[i]-p[j]) for i,j in [(0,1),(0,2),(1,2)])
        if min(np.diff(sides))<=2*TOL+1: continue
        score=float(area+20*min(np.diff(sides)))
        combos.append((score,a))
    combos.sort(key=lambda v:v[0],reverse=True)
    if not combos: raise RuntimeError(f'No alignment triangles for {f["name"]}')
    CHOICES.append(combos[:100])

# Reference stars are visibly ringed. Only ringed stars qualify for the sights,
# so the opening does not ask players to discriminate arbitrary near-triangles.
for attempt in range(100):
    rng=random.Random(1047+attempt)
    chosen=[items[0 if attempt==0 else rng.randrange(min(30,len(items)))][1] for items in CHOICES]
    REFS=[s for a in chosen for s in a]
    ALL_XY=np.array([s['global'] for s in REFS])
    DIST=np.linalg.norm(ALL_XY[:,None,:]-ALL_XY[None,:,:],axis=2)
    # Triangle side lengths give a rigorous lower bound on any rigid fit:
    # per-star error must be at least half the largest side-length discrepancy.
    # This also covers every possible rotation, reflection and correspondence.
    bounds=[]
    for fi,a in enumerate(chosen):
        ap=np.array([s['global'] for s in a])
        ad=sorted(np.linalg.norm(ap[i]-ap[j]) for i,j in [(0,1),(0,2),(1,2)])
        lower=[]
        for ids in itertools.combinations(range(9),3):
            if set(ids)==set(range(fi*3,fi*3+3)):continue
            bp=ALL_XY[list(ids)]
            bd=sorted(np.linalg.norm(bp[i]-bp[j]) for i,j in [(0,1),(0,2),(1,2)])
            lower.append(max(abs(x-y) for x,y in zip(ad,bd))/2)
        bounds.append(float(min(lower)))
    if min(bounds)<=TOL+2: continue
    audits=[matches([s['local'] for s in a]) for a in chosen]
    if all(len(m)==1 and set(m[0]['indices'])==set(range(i*3,i*3+3)) for i,m in enumerate(audits)):
        break
else: raise RuntimeError('No unique three-mask set found')

for f,a,m,bound in zip(FIELDS,chosen,audits,bounds):
    f['anchors']=[s['hip'] for s in a]
    f['anchor_local']=[s['local'] for s in a]
    f['match_audit']=m
    f['alternative_triangle_error_lower_bound_pt']=bound
    side_lengths=sorted(np.linalg.norm(np.array(a[i]['local'])-np.array(a[j]['local']))
                        for i,j in [(0,1),(0,2),(1,2)])
    f['wrong_correspondence_error_lower_bound_pt']=float(min(np.diff(side_lengths))/2)
    assert f['wrong_correspondence_error_lower_bound_pt']>TOL
    x0,y0,x1,y1=f['window']
    # Model the actual 6 pt radius small holes: an alternative fully visible
    # star must have its centre within 6 - 2 = 4 pt of the hole centre.
    f['count']=sum(x0<=s['local'][0]<=x1 and y0<=s['local'][1]<=y1 for s in f['stars'])
    assert f['count']==len(f['target_names'])
    edge_clearance=min(min(s['local'][0]-x0,x1-s['local'][0],s['local'][1]-y0,y1-s['local'][1])
                       for s in f['stars'] if s['target'])
    f['target_edge_clearance_pt']=edge_clearance
    print(f'{f["name"]}: {len(f["stars"])} chart stars; count {f["count"]}; unique ringed-star triangle at {TOL} pt centre tolerance')


def txt(c,x,y,text,size=9,color=INK,font='Plex'):
    c.setFillColor(color);c.setFont(font,size);c.drawString(x,y,text)


def header(c,title,sub):
    txt(c,36,749,'SPACE EXPLORATION / FIELD NOTES',8,MUTED)
    txt(c,36,723,title,22,INK,'Medium')
    txt(c,36,702,sub,9,MUTED)
    c.setStrokeColor(INK);c.setLineWidth(.7);c.line(36,688,576,688)


def chart_field(c,f,answer=False):
    c.setFillColor(HexColor('#FAFBFC'));c.setStrokeColor(GRID);c.setLineWidth(.5)
    c.roundRect(36,f['y'],540,168,6,fill=1,stroke=1)
    # A restrained pole-free background; no fabricated coordinates or connecting lines.
    for s in f['stars']:
        x,y=s['global']; r=max(.85,min(1.8,1.9-.15*(s['mag']+1)))
        c.setFillColor(INK);c.circle(x,y,r,fill=1,stroke=0)
        if s['hip'] in f['anchors']:
            c.setStrokeColor(INK);c.setLineWidth(.5);c.circle(x,y,4,fill=0,stroke=1)
    if answer:
        ox,oy=f['origin'];x0,y0,x1,y1=f['window']
        c.setStrokeColor(ACCENT);c.setLineWidth(1.2)
        c.roundRect(ox+x0,oy+y0,x1-x0,y1-y0,3,stroke=1,fill=0)
        for x,y in f['anchor_local']:
            c.circle(ox+x,oy+y,6,stroke=1,fill=0)
        txt(c,47,f['y']+148,f'{f["name"]} / {f["count"]} stars',9,ACCENT,'Medium')
        for s in f['stars']:
            if s['target']:
                x,y=s['global']; c.circle(x,y,3.4,fill=0,stroke=1)


def calibration(c,y=59):
    txt(c,36,y+13,'Print at 100% / Actual size. Both sheets must use the same scale.',8,MUTED)
    c.setStrokeColor(INK);c.setLineWidth(.7);c.line(36,y,108,y)
    c.line(36,y-3,36,y+3);c.line(108,y-3,108,y+3)
    txt(c,116,y-3,'1 inch / 25.4 mm check',7,MUTED)


chart=OUT/'Inuit_Star_Chart_Letter_v1.pdf'
c=canvas.Canvas(str(chart),pagesize=(612,792));c.setTitle('Inuit constellation chart - selected-star prototype')
header(c,'THE NORTHERN SKY','Three enlarged star fields. Match a mask, then count the stars in its large window.')
for f in FIELDS: chart_field(c,f)
txt(c,36,92,'Reference atlas: selected stars, enlarged separately; not a view of one night.',7,MUTED)
calibration(c)
txt(c,36,29,'Star positions: HYG v4.1 / David Nash / CC BY-SA 4.0. Modified selection and projection.',6.5,MUTED)
c.showPage();c.save()


def mask(c,f,x,y):
    c.saveState();c.translate(x,y)
    c.setStrokeColor(INK);c.setFillColor(white);c.setLineWidth(.7)
    c.roundRect(0,0,300,180,6,fill=1,stroke=1)
    txt(c,13,159,f['name'].upper(),13,INK,'Medium')
    txt(c,13,144,{'Aagjuuk':'WATCHING FOR DAYLIGHT','Tukturjuit':'THE CARIBOU','Ullaktut':'THE RUNNERS'}[f['name']],7.5,MUTED)
    ox,oy=150,75
    x0,y0,x1,y1=f['window']
    c.setStrokeColor(ACCENT);c.setLineWidth(.8);c.setDash(3,2)
    c.roundRect(ox+x0,oy+y0,x1-x0,y1-y0,3,fill=0,stroke=1)
    c.setDash()
    txt(c,ox+x0+5,oy+(y0+y1)/2-3,'REMOVE',8,ACCENT)
    for ax,ay in f['anchor_local']:
        c.setDash(2,2);c.circle(ox+ax,oy+ay,6,fill=0,stroke=1);c.setDash()
        c.line(ox+ax-2,oy+ay,ox+ax+2,oy+ay)
        c.line(ox+ax,oy+ay-2,ox+ax,oy+ay+2)
    txt(c,13,13,'3 small holes on ringed stars. Count the large window.',6.7,MUTED)
    c.restoreState()


masks=OUT/'Inuit_Constellation_Cutouts_Letter_v1.pdf'
c=canvas.Canvas(str(masks),pagesize=(612,792));c.setTitle('Inuit constellation cutouts - letter cutting sheet')
header(c,'CONSTELLATION MASKS','Preparation: cut out the cards. Remove each dashed window and all three small circles.')
for f,y in zip([FIELDS[1],FIELDS[2],FIELDS[0]],[496,302,108]): mask(c,f,156,y)
calibration(c,61)
txt(c,36,28,'Print on opaque cardstock. Cut before play. The small circles are alignment sights, not the answer.',7,MUTED)
c.showPage();c.save()

review=OUT/'Inuit_Chart_Designer_Review_v1.pdf'
c=canvas.Canvas(str(review),pagesize=(612,792));c.setTitle('Designer only - constellation alignment and counts')
header(c,'DESIGNER / ANSWER KEY','Alignment and count review. Keep this sheet out of the player materials.')
for f in FIELDS:chart_field(c,f,True)
txt(c,36,91,'Counts: Aagjuuk 2 / Tukturjuit 7 / Ullaktut 3. No final code order assigned.',8,INK)
txt(c,36,74,'One digital fit per mask at 4 pt centre tolerance, allowing rotation and reflection.',7,MUTED)
txt(c,36,58,'Visibility, cutting tolerance and ease of discovery still require a physical test.',7,MUTED)
txt(c,36,39,'Selected HYG stars; faint neighbours omitted. Fields enlarged/rotated independently.',7,MUTED)
c.showPage();c.save()

audit={'catalogue':CAT['source'],'catalogue_license':CAT['license'],
       'tolerance_pt':TOL,'small_hole_radius_pt':6,'method':matches.__doc__,
       'match_candidates':'Only the 9 visibly ringed reference stars qualify; unmarked stars are excluded by the player rule.',
       'printed_star_count':len(ALL),'fields':FIELDS,
       'limitations':['Least-squares triangle fits checked by star correspondences; no physical test.',
                     'Illustrated atlas is an explicitly selected subset, not a complete magnitude-limited chart.',
                     'No dated observation note or final envelope code created.']}
(OUT/'geometry-audit-v1.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
for p in [chart,masks,review]:
    pdf=PdfReader(p);assert len(pdf.pages)==1
    assert (float(pdf.pages[0].mediabox.width),float(pdf.pages[0].mediabox.height))==(612,792)
    assert len(pdf.pages[0].extract_text())>150
print('Three one-page letter PDFs verified.')
