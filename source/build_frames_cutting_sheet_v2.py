"""PZ-002 frame cutting sheet with the three frames spread apart so each can be cut on its own.

Same frames as AS-024 (geometry-audit-v2.json): each one is moved as a rigid piece, not rotated or
resized, so shape, 7.5 mm band, arrows and labels are identical. Only their positions on the Letter
sheet change. The final fitted positions are shown on the designer key (AS-079).
Output: output/pdf/constellation-frames-spread-v2/02_Constellation_Frames_Spread.pdf
"""
from pathlib import Path
import itertools, json
import numpy as np
from shapely.geometry import Point, box
from shapely.affinity import translate
from shapely.ops import nearest_points
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor, white
import pdfplumber, fitz
from shapely.geometry import Polygon

R = Path(__file__).resolve().parents[1]
O = R / 'output/pdf/constellation-frames-spread-v2'; O.mkdir(parents=True, exist_ok=True)
A = json.loads((R / 'output/pdf/constellation-frames-v2/geometry-audit-v2.json').read_text())
F = R.parent / 'EscapeBackpack/Fonts/IBM_Plex_Mono'
for name, f in [('Mono', 'IBMPlexMono-Regular.ttf'), ('Medium', 'IBMPlexMono-Medium.ttf')]:
    pdfmetrics.registerFont(TTFont(name, str(F / f)))
INK = HexColor('#233746'); MUTE = HexColor('#617580')
PAGE = (612, 792); MARGIN = 36; MIN_GAP = 28   # pt: page margin and clearance between frames (~1 cm)

G = {n: dict(outer=Polygon(f['outer']), opening=Polygon(f['opening']), anchors=np.array(f['alignment_xy']), labels=f['labels'])
     for n, f in A['frames'].items()}

# Target lower-left corner of each frame's bounding box on the sheet (pt). Top row: Cygnus and Lyra. Bottom: Aquila.
top = 700
def bb(n): return G[n]['outer'].bounds
size = {n: (bb(n)[2] - bb(n)[0], bb(n)[3] - bb(n)[1]) for n in G}
target = {'Cygnus': (MARGIN + 4, top - size['Cygnus'][1]),
          'Lyra': (PAGE[0] - MARGIN - 4 - size['Lyra'][0], top - size['Lyra'][1]),
          'Aquila': ((PAGE[0] - size['Aquila'][0]) / 2, 112)}
for n, g in G.items():
    dx, dy = target[n][0] - bb(n)[0], target[n][1] - bb(n)[1]; g['d'] = (dx, dy)
    g['outer'] = translate(g['outer'], dx, dy); g['opening'] = translate(g['opening'], dx, dy)
    g['anchors'] = g['anchors'] + (dx, dy)
    g['labels'] = [{**lab, 'xy': [lab['xy'][0] + dx, lab['xy'][1] + dy]} for lab in g['labels']]

page_box = box(MARGIN, 96, PAGE[0] - MARGIN, 712)
for n, g in G.items(): assert page_box.contains(g['outer']), n
gaps = {f'{a} / {b}': G[a]['outer'].distance(G[b]['outer']) for a, b in itertools.combinations(G, 2)}
assert all(v >= MIN_GAP for v in gaps.values()), gaps
print('gaps between frames (mm):', {k: round(v / 72 * 25.4, 1) for k, v in gaps.items()})

def txt(c, x, y, t, size=9, font='Mono', color=INK):
    c.setFillColor(color); c.setFont(font, size); c.drawString(x, y, t)
def line(c, a, b, color=MUTE, width=.5):
    c.setStrokeColor(color); c.setLineWidth(width); c.line(*a, *b)
def ppath(c, poly):
    p = c.beginPath(); pts = list(poly.exterior.coords); p.moveTo(*pts[0])
    for pt in pts[1:]: p.lineTo(*pt)
    p.close(); return p

def frame(c, n):                                     # identical drawing to build_constellation_frames_v2.py
    g = G[n]
    p = ppath(c, g['outer']); pts = list(g['opening'].exterior.coords); p.moveTo(*pts[0])
    for pt in pts[1:]: p.lineTo(*pt)
    p.close(); c.setFillColor(white); c.drawPath(p, fill=1, stroke=0, fillMode=0)
    c.setStrokeColor(INK); c.setLineWidth(.55); c.drawPath(ppath(c, g['outer']), stroke=1, fill=0)
    c.setDash(3, 2); c.setStrokeColor(MUTE); c.drawPath(ppath(c, g['opening']), stroke=1, fill=0); c.setDash()
    for pt in g['anchors']:
        q = np.array(nearest_points(g['opening'].boundary, Point(pt))[0].coords[0]); u = q - pt; u /= np.linalg.norm(u); v = np.array([-u[1], u[0]])
        tip = q + u * 1.5; tail = q + u * 9; tri = [tip, tip + u * 4 + v * 1.7, tip + u * 4 - v * 1.7]
        line(c, tail, tip, INK, .7); pp = c.beginPath(); pp.moveTo(*tri[0]); pp.lineTo(*tri[1]); pp.lineTo(*tri[2]); pp.close()
        c.setFillColor(INK); c.drawPath(pp, fill=1, stroke=0)
    for lab in g['labels']:
        c.saveState(); c.translate(*lab['xy']); c.rotate(lab['angle']); w = pdfmetrics.stringWidth(lab['text'], 'Medium', lab['size'])
        txt(c, -w / 2, -lab['size'] * .33, lab['text'], lab['size'], 'Medium'); c.restoreState()

FN = '02_Constellation_Frames_Spread.pdf'
c = canvas.Canvas(str(O / FN), pagesize=PAGE); c.setTitle('Constellation frames - spread for cutting'); c.setAuthor('Escape Backpack')
txt(c, 36, 754, 'CONSTELLATION FRAMES', 16, 'Medium')
txt(c, 36, 734, 'Cut outer solid lines and remove dashed interiors.', 8, color=MUTE)
txt(c, 36, 722, 'Frames are spread apart to cut; they fit together on the chart.', 8, color=MUTE)
for n in G: frame(c, n)
txt(c, 36, 74, 'Opaque cardstock. Print at 100% / Actual size.', 8)
line(c, (36, 52), (108, 52), INK, .7); line(c, (36, 49), (36, 55), INK, .7); line(c, (108, 49), (108, 55), INK, .7); txt(c, 118, 49, '1 inch / 25.4 mm', 7, color=MUTE)
txt(c, 36, 28, 'Keep all arrows and labels. Do not resize.', 7, color=MUTE)
c.showPage(); c.save()

with pdfplumber.open(O / FN) as pdf:
    assert len(pdf.pages) == 1 and (pdf.pages[0].width, pdf.pages[0].height) == PAGE
    p = pdf.pages[0]; assert all(-.1 <= ch['x0'] < ch['x1'] <= PAGE[0] + .1 and -.1 <= ch['top'] < ch['bottom'] <= PAGE[1] + .1 for ch in p.chars)
    assert not any(w in p.extract_text() for w in ['Vega', 'Deneb', 'Altair'])
fitz.open(O / FN)[0].get_pixmap(dpi=100, alpha=False).save(str(O / (FN[:-4] + '.png')))
(O / 'layout.json').write_text(json.dumps({'moves_pt': {n: g['d'] for n, g in G.items()}, 'gaps_mm': {k: v / 72 * 25.4 for k, v in gaps.items()}, 'rotation': 'none', 'scale': 1.0}, indent=2))
print('OK', FN)
