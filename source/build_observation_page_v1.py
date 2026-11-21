"""Exact-size blank observation-page concept; not a playable puzzle."""
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets' / 'observation-pages'
OUT.mkdir(parents=True, exist_ok=True)
FONTS = ROOT.parent / 'EscapeBackpack' / 'Fonts' / 'IBM_Plex_Mono'
pdfmetrics.registerFont(TTFont('Plex', str(FONTS / 'IBMPlexMono-Regular.ttf')))
pdfmetrics.registerFont(TTFont('PlexMedium', str(FONTS / 'IBMPlexMono-Medium.ttf')))
W, H = 288, 432  # 4 x 6 inches, portrait
INK = HexColor('#31383B')
RULE = HexColor('#92989A')


def card(c, x=0, y=0):
    c.saveState()
    c.translate(x, y)
    c.setFillColor(INK)
    c.setFont('PlexMedium', 12)
    c.drawString(18, 399, 'SKY OBSERVATIONS')
    c.setStrokeColor(INK)
    c.setLineWidth(.65)
    c.line(18, 389, 270, 389)
    c.setFont('Plex', 8.5)
    c.drawString(18, 369, 'Date')
    c.drawString(160, 369, 'Time')
    c.drawString(18, 345, 'Location')
    c.setStrokeColor(RULE)
    c.setLineWidth(.4)
    c.line(46, 366, 142, 366)
    c.line(188, 366, 270, 366)
    c.line(65, 342, 270, 342)
    # Everything below the compact header is deliberately unruled.
    # No meta-puzzle marks, numbering, fabricated data or filled example.
    c.restoreState()


single = OUT / 'Observation_Page_4x6_Draft_v1.pdf'
c = canvas.Canvas(str(single), pagesize=(W, H))
c.setTitle('Sky observation page - 4 x 6 inch layout draft')
card(c)
c.showPage()
c.save()

sheet = OUT / 'Observation_Page_Letter_Print_v1.pdf'
c = canvas.Canvas(str(sheet), pagesize=(612, 792))
c.setTitle('Sky observation page - letter print at actual size')
x, y = (612 - W) / 2, (792 - H) / 2
card(c, x, y)
c.setStrokeColor(RULE)
c.setLineWidth(.4)
for px, sx in [(x, -1), (x + W, 1)]:
    for py, sy in [(y, -1), (y + H, 1)]:
        c.line(px + sx * 4, py, px + sx * 12, py)
        c.line(px, py + sy * 4, px, py + sy * 12)
c.setFillColor(INK)
c.setFont('Plex', 9)
c.drawCentredString(306, 108, 'Print at 100% / Actual size. Cut at the crop marks.')
c.setFont('Plex', 8)
c.drawCentredString(306, 91, '4 x 6 in - layout draft - no puzzle content')
c.showPage()
c.save()

for path, expected in [(single, (288, 432)), (sheet, (612, 792))]:
    pdf = PdfReader(str(path))
    assert len(pdf.pages) == 1
    page = pdf.pages[0]
    assert (float(page.mediabox.width), float(page.mediabox.height)) == expected
    assert all(s in page.extract_text() for s in ['SKY OBSERVATIONS', 'Date', 'Time', 'Location'])
    print(f'Verified {path.name}: {expected[0]} x {expected[1]} pt, one page')
