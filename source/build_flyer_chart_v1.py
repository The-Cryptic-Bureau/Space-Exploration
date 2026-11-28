"""PZ-002 star chart on a 5.5 x 8.5 in flyer (PR-010), plus the updated designer key.

The frames (geometry-audit-v2.json, AS-024) are NOT changed: same positions, same 18% enlargement,
same 7.5 mm bands. The chart is a 396 x 612 pt window around the three frames. Stars that were on
the 8 x 8 chart inside this window are kept exactly; stars from the catalogue are added only in the
strips that the old square did not cover (above and below it), then the unique-placement audit is
re-run and any new star that creates a second possible fit is dropped.

Outputs (output/pdf/constellation-flyer-v1/): 01_Star_Chart_Flyer_5.5x8.5.pdf, 02_Preparation_and_Key.pdf,
geometry-audit-flyer-v1.json, previews.
"""
from pathlib import Path
import itertools, json, math
import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union, nearest_points
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
import pdfplumber, fitz

R = Path(__file__).resolve().parents[1]
O = R / 'output/pdf/constellation-flyer-v1'; O.mkdir(parents=True, exist_ok=True)
V2 = json.loads((R / 'output/pdf/constellation-frames-v2/geometry-audit-v2.json').read_text())
V1 = json.loads((R / 'assets/shaped-constellations-v1/geometry-audit-v1.json').read_text())
CAT = json.loads((R / 'source/star-chart-v1/bright-stars-hyg-v41.json').read_text())
F = R.parent / 'EscapeBackpack/Fonts/IBM_Plex_Mono'
for name, f in [('Mono', 'IBMPlexMono-Regular.ttf'), ('Medium', 'IBMPlexMono-Medium.ttf')]:
    pdfmetrics.registerFont(TTFont(name, str(F / f)))
INK = HexColor('#233746'); MUTE = HexColor('#617580'); GRID = HexColor('#E1E7EB')

S = V2['scale_relative_to_v1']            # 1.18
DOT = 1.25 * S; TOL = 3.0; SPACING = 6 * S
W_PT, H_PT = 5.5 * 72, 8.5 * 72           # flyer 396 x 612

# --- frames from the audit (unchanged) -----------------------------------------------
G = {}
for n, f in V2['frames'].items():
    G[n] = dict(count=f['count'], opening=Polygon(f['opening']), outer=Polygon(f['outer']),
                anchors=np.array(f['alignment_xy']), ref=f['named_reference_hip'], labels=f['labels'],
                nodes=V1['groups'][n]['node_hips'])
union = unary_union([g['outer'] for g in G.values()])
ux0, uy0, ux1, uy1 = union.bounds
X0 = (ux0 + ux1) / 2 - W_PT / 2; Y0 = (uy0 + uy1) / 2 - H_PT / 2     # window origin in chart pt
WIN = box(X0, Y0, X0 + W_PT, Y0 + H_PT)
assert WIN.buffer(-0.25 * 72).contains(union), 'frames closer than 0.25 in to the flyer edge'
print(f'Window origin ({X0:.1f}, {Y0:.1f}); frame margins x {ux0 - X0:.1f}/{X0 + W_PT - ux1:.1f} pt, y {uy0 - Y0:.1f}/{Y0 + H_PT - uy1:.1f} pt')

# --- same projection as build_constellation_frames_v2.py ------------------------------
byhip = {s['hip']: s for s in CAT['stars']}
def project(ra, dec):
    a, d, a0, d0 = map(math.radians, [ra * 15, dec, 294, 27])
    den = math.sin(d0) * math.sin(d) + math.cos(d0) * math.cos(d) * math.cos(a - a0)
    if den < .7: return None
    return (-math.cos(d) * math.sin(a - a0) / den * 180 / math.pi,
            (math.cos(d0) * math.sin(d) - math.sin(d0) * math.cos(d) * math.cos(a - a0)) / den * 180 / math.pi)
ps = [project(byhip[h]['ra'], byhip[h]['dec']) for g in G.values() for h in g['nodes'].values()]
xlo, xhi = min(p[0] for p in ps) - 7, max(p[0] for p in ps) + 7
ylo, yhi = min(p[1] for p in ps) - 6, max(p[1] for p in ps) + 6
oldscale = min(500 / (xhi - xlo), 500 / (yhi - ylo)); mx, my = (xlo + xhi) / 2, (ylo + yhi) / 2
def screen(p): return (288 + (p[0] - mx) * oldscale * S, 288 + (p[1] - my) * oldscale * S)
old = V2['printed_stars']
for s in old:
    assert np.linalg.norm(np.array(screen(project(s['ra'], s['dec']))) - s['xy']) < 1e-8
targets = {h for g in G.values() for h in g['nodes'].values()}

# --- star set: old stars inside the window + new stars in the uncovered strips --------
inwin = lambda p: X0 + 2 < p[0] < X0 + W_PT - 2 and Y0 + 2 < p[1] < Y0 + H_PT - 2
stars = [s for s in old if inwin(s['xy'])]
assert targets <= {s['hip'] for s in stars}
kept_old = len(stars)
exclusion = unary_union([g['opening'].buffer(TOL + DOT + 1) for g in G.values()])
label_boxes = []
for g in G.values():
    x, y = byhip[g['ref']]['xy'] if 'xy' in byhip[g['ref']] else next(s['xy'] for s in old if s['hip'] == g['ref'])
    label_boxes.append(box(x + 5 * S, y + 4 * S, x + 9 * S + 7 * S * 4.2, y + 15 * S))
seen = {s['hip'] for s in old}
new = []
for s in sorted(CAT['stars'], key=lambda s: s['mag']):
    if s['hip'] in seen: continue
    pos = project(s['ra'], s['dec'])
    if pos is None: continue
    p = screen(pos)
    if not inwin(p): continue
    if 2 < p[1] < 574: continue                        # inside the old square: its choices stand
    if exclusion.covers(Point(p)) or any(b.buffer(DOT + 1).covers(Point(p)) for b in label_boxes): continue
    if any(math.dist(p, t['xy']) < SPACING for t in stars + new): continue
    new.append({**s, 'xy': list(p), 'target': False})
stars += new
print('old stars kept', kept_old, '| candidate new stars', len(new))

def alternatives(g, P, hips):
    """All other four-star fits of the frame's four marks within 2*TOL pair distances (see v1 audit)."""
    D = np.linalg.norm(P[:, None] - P[None], axis=2)
    a = g['anchors']; ad = np.linalg.norm(a[:, None] - a[None], axis=2)
    inten = tuple(int(np.argmin(np.linalg.norm(P - p, axis=1))) for p in a)
    ref = hips.index(g['ref']); rslot = [k for k, i in enumerate(inten) if i == ref][0]
    out = set(); t2 = 2 * TOL
    for i, j in zip(*np.where((np.abs(D - ad[0, 1]) <= t2) & (D > 0))):
        for k in np.where((np.abs(D[i] - ad[0, 2]) <= t2) & (np.abs(D[j] - ad[1, 2]) <= t2))[0]:
            if k in (i, j): continue
            for l in np.where((np.abs(D[i] - ad[0, 3]) <= t2) & (np.abs(D[j] - ad[1, 3]) <= t2) & (np.abs(D[k] - ad[2, 3]) <= t2))[0]:
                if l in (i, j, k): continue
                t = (int(i), int(j), int(k), int(l))
                if t[rslot] == ref and t != inten: out.add(t)
    return out

removed = []
for _ in range(60):
    P = np.array([s['xy'] for s in stars]); hips = [s['hip'] for s in stars]
    bad = [(n, t) for n, g in G.items() for t in alternatives(g, P, hips)]
    if not bad: break
    freq = {}
    for _, t in bad:
        for idx in t:
            h = hips[idx]
            if h in {s['hip'] for s in new}: freq[h] = freq.get(h, 0) + 1
    if not freq: raise RuntimeError('Old stars alone create an alternative fit')
    drop = max(freq, key=freq.get); removed.append(drop)
    stars = [s for s in stars if s['hip'] != drop]; new = [s for s in new if s['hip'] != drop]
else: raise RuntimeError('Did not converge')
print('new stars added', len(new), '| dropped to keep one fit', len(removed), '| total on flyer', len(stars))

for n, g in G.items():
    vis = {s['hip'] for s in stars if g['opening'].covers(Point(s['xy']))}
    assert vis == set(g['nodes'].values()) and len(vis) == g['count'], n
    assert min(g['opening'].boundary.distance(Point(s['xy'])) for s in stars if s['hip'] in vis) > TOL + DOT
tri = G['Aquila']; pts = {s['hip']: s['xy'] for s in stars}
tri_poly = Polygon([pts[tri['nodes'][k]] for k in ['delta', 'lambda', 'theta']])
assert not any(tri_poly.contains(Point(s['xy'])) for s in stars)
for a, b in itertools.combinations(G, 2): assert G[a]['outer'].disjoint(G[b]['outer'])

# --- drawing --------------------------------------------------------------------------
def txt(c, x, y, t, size=9, font='Mono', color=INK):
    c.setFillColor(color); c.setFont(font, size); c.drawString(x, y, t)
def line(c, a, b, color=MUTE, width=.5):
    c.setStrokeColor(color); c.setLineWidth(width); c.line(*a, *b)
def ppath(c, poly):
    p = c.beginPath(); pts_ = list(poly.exterior.coords); p.moveTo(*pts_[0])
    for pt in pts_[1:]: p.lineTo(*pt)
    p.close(); return p

def chart(c):
    c.saveState(); p = c.beginPath(); p.rect(X0, Y0, W_PT, H_PT); c.clipPath(p, stroke=0, fill=0)
    c.setStrokeColor(GRID); c.setLineWidth(.35)
    for mode, values in [('dec', range(-10, 71, 10)), ('ra', range(17, 23))]:
        for v in values:
            points = [project(ra / 100, v) for ra in range(1550, 2401, 4)] if mode == 'dec' else [project(v, d) for d in range(-20, 76)]
            q = [screen(p_) for p_ in points if p_ is not None]; p = c.beginPath(); p.moveTo(*q[0])
            for pt in q[1:]: p.lineTo(*pt)
            c.drawPath(p)
    for s in stars: c.setFillColor(INK); c.circle(*s['xy'], DOT, fill=1, stroke=0)
    for n, g in G.items():
        x, y = next(s['xy'] for s in stars if s['hip'] == g['ref'])
        name = {'Lyra': 'Vega', 'Cygnus': 'Deneb', 'Aquila': 'Altair'}[n]
        line(c, (x + 2 * S, y + 2 * S), (x + 6 * S, y + 6 * S), MUTE, .4); txt(c, x + 7 * S, y + 7 * S, name, 7 * S, color=MUTE)
    c.restoreState()

def frame(c, n):
    g = G[n]
    p = ppath(c, g['outer']); pts_ = list(g['opening'].exterior.coords); p.moveTo(*pts_[0])
    for pt in pts_[1:]: p.lineTo(*pt)
    p.close(); c.setFillColor(HexColor('#ffffff')); c.drawPath(p, fill=1, stroke=0, fillMode=0)
    c.setStrokeColor(INK); c.setLineWidth(.55); c.drawPath(ppath(c, g['outer']), stroke=1, fill=0)
    c.setDash(3, 2); c.setStrokeColor(MUTE); c.drawPath(ppath(c, g['opening']), stroke=1, fill=0); c.setDash()
    for pt in g['anchors']:
        q = np.array(nearest_points(g['opening'].boundary, Point(pt))[0].coords[0]); u = (q - pt) / np.linalg.norm(q - pt); v = np.array([-u[1], u[0]])
        tip = q + u * 1.5; tail = q + u * 9; line(c, tail, tip, INK, .7)
        pp = c.beginPath(); pp.moveTo(*tip); pp.lineTo(*(tip + u * 4 + v * 1.7)); pp.lineTo(*(tip + u * 4 - v * 1.7)); pp.close()
        c.setFillColor(INK); c.drawPath(pp, fill=1, stroke=0)
    for lab in g['labels']:
        c.saveState(); c.translate(*lab['xy']); c.rotate(lab['angle']); w = pdfmetrics.stringWidth(lab['text'], 'Medium', lab['size'])
        txt(c, -w / 2, -lab['size'] * .33, lab['text'], lab['size'], 'Medium'); c.restoreState()

def new_canvas(fn, size, title):
    c = canvas.Canvas(str(O / fn), pagesize=size); c.setTitle(title); c.setAuthor('Escape Backpack'); return c

CHART = '01_Star_Chart_Flyer_5.5x8.5.pdf'
c = new_canvas(CHART, (W_PT, H_PT), 'Star chart - 5.5 x 8.5 in flyer')
c.translate(-X0, -Y0); chart(c); c.showPage(); c.save()

KEY = '02_Preparation_and_Key.pdf'
c = new_canvas(KEY, (612, 792), 'Frame puzzle - preparation and fit key (flyer chart)')
txt(c, 36, 750, 'PREPARATION & FIT KEY', 20, 'Medium'); txt(c, 36, 729, 'Designer only / PZ-002 flyer chart and narrow frames', 8, color=MUTE)
for i, t in enumerate([
    'Print all files at 100% / Actual size, single-sided. Disable Fit / Shrink.',
    'The chart is a 5.5 x 8.5 in flyer (PR-010). Centre it on letter paper, then trim.',
    'The note (AS-028) is a 4 x 6 in postcard. Centre it on letter paper, then trim.',
    'Print the frame sheet on opaque cardstock; frames are spread apart to cut. Scale bar: 1 inch.',
    'Cut each outer solid contour; remove its complete dashed interior.',
    'Retain every arrow and both labels. The band is 7.5 mm wide.',
    'Give players the chart, all three prepared frames and the note.',
    'The named stars remain on the chart and note; frames say only MAIN STAR.',
    'All three frames sit together in the intended positions shown below.']): txt(c, 36, 703 - 15 * i, t, 8)
sc = .62; c.saveState(); c.translate(306 - W_PT * sc / 2, 70); c.scale(sc, sc); c.translate(-X0, -Y0)
chart(c)
for n in G: frame(c, n)
c.setStrokeColor(MUTE); c.setLineWidth(.5 / sc); c.rect(X0, Y0, W_PT, H_PT)
c.restoreState()
txt(c, 36, 50, 'Counts: Lyra 6 / Cygnus 9 / Aquila 8. In the uncle\'s night order: 698. Key is reduced.', 8, 'Medium')
txt(c, 36, 36, 'Checked digitally only. Physical cutting, alignment and player testing remain pending.', 7.5, color=MUTE)
txt(c, 36, 22, 'Chart: HYG v4.1 / David Nash / CC BY-SA 4.0. Adapted selection/projection. Source: source/build_flyer_chart_v1.py', 6.3, color=MUTE)
c.showPage(); c.save()

for fn, size in [(CHART, (W_PT, H_PT)), (KEY, (612, 792))]:
    with pdfplumber.open(O / fn) as pdf:
        assert len(pdf.pages) == 1 and (round(pdf.pages[0].width, 2), round(pdf.pages[0].height, 2)) == size, fn
        if fn == CHART: assert set(pdf.pages[0].extract_text().split()) == {'Vega', 'Deneb', 'Altair'}
for fn in [CHART, KEY]:
    pm = fitz.open(O / fn)[0].get_pixmap(dpi=100, alpha=False); pm.save(str(O / (fn[:-4] + '.png')))

audit = dict(flyer_in=[5.5, 8.5], window_origin_pt=[X0, Y0], frames_unchanged_from='geometry-audit-v2.json',
             frame_margin_pt=dict(left=ux0 - X0, right=X0 + W_PT - ux1, bottom=uy0 - Y0, top=Y0 + H_PT - uy1),
             old_stars_kept=kept_old, new_stars_added=len(new), new_stars_dropped_for_uniqueness=removed,
             total_stars=len(stars), tolerance_pt=TOL, counts={n: g['count'] for n, g in G.items()},
             alternative_fits={n: 0 for n in G}, physical_test='not performed', printed_stars=stars)
(O / 'geometry-audit-flyer-v1.json').write_text(json.dumps(audit, indent=2), encoding='utf-8')
print('OK: flyer chart + key written; counts', audit['counts'], '; zero alternative fits')
