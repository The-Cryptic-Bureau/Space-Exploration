"""PZ-002 solution animation on the 5.5 x 8.5 flyer chart: place each frame in night order, count, read 698.

Uses the real printed flyer chart (build_flyer_chart_v1.py) and the exact frame geometry from
geometry-audit-v2.json. Designer-only.
"""
from pathlib import Path
import json, math
import numpy as np
import fitz
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import Point, Polygon
from shapely.ops import nearest_points

R = Path(__file__).resolve().parents[1]
SRC = R / 'output/pdf/constellation-flyer-v1'
O = R / 'output/gif/constellation-solution-v2'; O.mkdir(parents=True, exist_ok=True)
A = json.loads((R / 'output/pdf/constellation-frames-v2/geometry-audit-v2.json').read_text(encoding='utf-8'))
FL = json.loads((SRC / 'geometry-audit-flyer-v1.json').read_text(encoding='utf-8'))
X0, Y0 = FL['window_origin_pt']; CW_PT, CH_PT = 396, 612
FD = R.parent / 'EscapeBackpack/Fonts/IBM_Plex_Mono'
font = lambda s: ImageFont.truetype(str(FD / 'IBMPlexMono-Regular.ttf'), s)
bold = lambda s: ImageFont.truetype(str(FD / 'IBMPlexMono-Medium.ttf'), s)
INK = '#233746'; MUTE = '#617580'; ORANGE = '#c06b26'; WHITE = '#ffffff'; PALE = '#f3f6f8'

K = 1.4                       # px per pt; flyer 396 x 612 pt -> 554 x 857 px
CWP, CHP = round(CW_PT * K), round(CH_PT * K)
W, H = CWP + 40, 130 + CHP + 160
CX, CY = 20, 130              # chart origin on canvas
FPS = 12; DT = int(1000 / FPS)
NIGHTS = [('Lyra', 'Vega', 'First night'), ('Cygnus', 'Deneb', 'Second night'), ('Aquila', 'Altair', 'Last night')]

def px(p):                    # PDF pt (y up) -> chart pixel (y down)
    return ((p[0] - X0) * K, (Y0 + CH_PT - p[1]) * K)

# Chart: render the actual printable PDF.
doc = fitz.open(SRC / '01_Star_Chart_Flyer_5.5x8.5.pdf')
pm = doc[0].get_pixmap(matrix=fitz.Matrix(K, K), alpha=False)
chart = Image.frombytes('RGB', (pm.width, pm.height), pm.samples).resize((CWP, CHP))

stars = FL['printed_stars']

def frame_sprite(n):
    """Frame drawn at its correct position on a transparent chart-sized layer, then cropped."""
    f = A['frames'][n]
    outer = Polygon(f['outer']); opening = Polygon(f['opening'])
    big = 4; L = Image.new('RGBA', (CWP * big, CHP * big), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    P = lambda pts: [(x * big, y * big) for x, y in (px(p) for p in pts)]
    d.polygon(P(outer.exterior.coords), fill=(255, 255, 255, 255))
    d.polygon(P(opening.exterior.coords), fill=(0, 0, 0, 0))
    d.line(P(outer.exterior.coords), fill=INK, width=2 * big, joint='curve')
    ring = list(opening.exterior.coords); dash = 0.0
    for a, b in zip(ring, ring[1:]):      # dashed opening outline, 3 on / 2 off pt
        seg = math.dist(a, b); t = 0.0
        while t < seg:
            on = (dash % 5) < 3; step = min(seg - t, (3 - dash % 5) if on else (5 - dash % 5))
            if on:
                p0 = np.add(a, np.subtract(b, a) * t / seg); p1 = np.add(a, np.subtract(b, a) * (t + step) / seg)
                d.line(P([p0, p1]), fill=MUTE, width=int(1.2 * big))
            t += step; dash += step
    for pt in f['alignment_xy']:          # same arrow construction as the print script
        pt = np.array(pt); q = np.array(nearest_points(opening.boundary, Point(pt))[0].coords[0])
        u = (q - pt) / np.linalg.norm(q - pt); v = np.array([-u[1], u[0]])
        tip = q + u * 1.5; tail = q + u * 9
        d.line(P([tail, tip]), fill=INK, width=int(1.6 * big))
        d.polygon(P([tip, tip + u * 4 + v * 1.7, tip + u * 4 - v * 1.7]), fill=INK)
    for lab in f['labels']:
        fs = int(lab['size'] * K * big * 1.05); tf = bold(fs)
        w = int(tf.getlength(lab['text'])) + 8; T = Image.new('RGBA', (w, fs + 8), (0, 0, 0, 0))
        ImageDraw.Draw(T).text((w / 2, (fs + 8) / 2), lab['text'], font=tf, fill=INK, anchor='mm')
        T = T.rotate(lab['angle'], expand=True, resample=Image.BICUBIC)
        x, y = px(lab['xy']); L.alpha_composite(T, (int(x * big - T.width / 2), int(y * big - T.height / 2)))
    L = L.resize((CWP, CHP), Image.LANCZOS)
    x0, y1 = px((outer.bounds[0], outer.bounds[1])); x1, y0 = px((outer.bounds[2], outer.bounds[3]))
    box = (int(x0) - 4, int(y0) - 4, int(x1) + 5, int(y1) + 5)
    visible = [s for s in stars if opening.covers(Point(s['xy']))]
    assert len(visible) == f['count'], (n, len(visible))
    ref = next(s for s in visible if s['hip'] == f['named_reference_hip'])
    order = [ref]; rest = [s for s in visible if s is not ref]
    while rest:                            # count in a natural walking order from the main star
        nxt = min(rest, key=lambda s: math.dist(s['xy'], order[-1]['xy'])); order.append(nxt); rest.remove(nxt)
    return L.crop(box), box, order

SPR = {n: frame_sprite(n) for n, *_ in NIGHTS}
COUNTS = [A['frames'][n]['count'] for n, *_ in NIGHTS]
ANSWER = ''.join(map(str, COUNTS)); assert ANSWER == '698'

# Where each frame waits before it slides in (off the chart, rotated).
START = {'Lyra': ((W + 20, -120), 35), 'Cygnus': ((-300, 160), -30), 'Aquila': ((120, H + 20), 25)}

def ease(t): return 0.5 - 0.5 * math.cos(math.pi * min(max(t, 0), 1))

def scene(placed, moving=None, counted=(), counting=None, digits=(), caption='', sub='', final=False):
    im = Image.new('RGB', (W, H), WHITE); d = ImageDraw.Draw(im)
    d.text((CX, 26), 'PZ-002  Constellation cutouts', font=bold(26), fill=INK)
    d.text((CX, 64), 'Designer solution. Not for players.', font=font(15), fill=MUTE)
    d.text((CX, 92), caption, font=bold(18), fill=ORANGE if caption else INK)
    im.paste(chart, (CX, CY)); d.rectangle((CX, CY, CX + CWP - 1, CY + CHP - 1), outline='#cfd8de', width=1)
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for n in placed:
        spr, box, _ = SPR[n]; layer.alpha_composite(spr, (CX + box[0], CY + box[1]))
    if moving:
        n, t = moving; spr, box, _ = SPR[n]; (sx, sy), ang = START[n]; e = ease(t)
        tx, ty = CX + box[0], CY + box[1]
        r = spr.rotate(ang * (1 - e), expand=True, resample=Image.BICUBIC)
        x = sx + (tx - sx) * e - (r.width - spr.width) / 2; y = sy + (ty - sy) * e - (r.height - spr.height) / 2
        layer.alpha_composite(r, (int(x), int(y)))
    im.paste(layer, (0, 0), layer); d = ImageDraw.Draw(im)
    for s in counted:                      # earlier frames: small rings stay visible
        x, y = px(s['xy']); x += CX; y += CY; d.ellipse((x - 7, y - 7, x + 7, y + 7), outline=ORANGE, width=2)
    if counting:
        for i, s in enumerate(counting, 1):
            x, y = px(s['xy']); x += CX; y += CY
            d.ellipse((x - 9, y - 9, x + 9, y + 9), outline=ORANGE, width=3)
            d.text((x + 11, y - 22), str(i), font=bold(17), fill=ORANGE)
    # Answer panel
    py = CY + CHP + 15; d.rectangle((CX, py, CX + CWP - 1, H - 12), fill=PALE)
    for i, (n, star, night) in enumerate(NIGHTS):
        x = CX + 14 + i * 120
        d.text((x, py + 14), night, font=font(12), fill=MUTE); d.text((x, py + 34), f'{n} - {star}', font=font(12), fill=INK)
        d.rounded_rectangle((x, py + 62, x + 56, py + 118), 6, fill=WHITE, outline=INK, width=2)
        if i < len(digits): d.text((x + 28, py + 90), str(digits[i]), font=bold(36), fill=INK, anchor='mm')
    ex = CX + 380
    d.text((ex, py + 14), 'Envelope', font=font(14), fill=MUTE)
    d.text((ex, py + 44), ANSWER if final else ''.join(map(str, digits)) + '_' * (3 - len(digits)),
           font=bold(40), fill=ORANGE if final else INK)
    if sub: d.text((ex, py + 98), sub, font=font(13), fill=MUTE)
    return im

frames = []; durs = []
def hold(img, secs): frames.append(img); durs.append(int(secs * 1000))
def run(make, secs):
    n = max(2, int(secs * FPS))
    for i in range(n): frames.append(make(i / (n - 1))); durs.append(DT)

hold(scene([], caption="Bob's note gives the night order."), 2.2)
placed = []; counted = []; digits = []
for idx, (n, star, night) in enumerate(NIGHTS):
    cap = f'{night}: {n}. Main star {star}.'
    run(lambda t, n=n, cap=cap: scene(placed, (n, t), counted, digits=digits, caption=cap), 1.4)
    placed = placed + [n]
    hold(scene(placed, counted=counted, digits=digits, caption=f'All four arrows touch a star.'), 0.9)
    order = SPR[n][2]
    for k in range(1, len(order) + 1):
        hold(scene(placed, counted=counted, counting=order[:k], digits=digits, caption=f'Count {n}: {k}'), 0.45)
    digits = digits + [len(order)]
    hold(scene(placed, counted=counted, counting=order, digits=digits, caption=f'{n} = {len(order)}'), 1.2)
    counted = counted + order
hold(scene(placed, counted=counted, digits=digits, caption='Open envelope 698.', final=True, sub='6 / 9 / 8'), 3.5)

out = O / 'constellation-solution-v2.gif'
pal = [f.convert('P', palette=Image.ADAPTIVE, colors=64) for f in frames]
pal[0].save(out, save_all=True, append_images=pal[1:], duration=durs, loop=0, optimize=True, disposal=1)
frames[-1].save(O / 'constellation-solution-v2-final.png')
print(out, len(frames), 'frames', round(sum(durs) / 1000, 1), 's', round(out.stat().st_size / 1e6, 2), 'MB')
