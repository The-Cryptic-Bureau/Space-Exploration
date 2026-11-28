"""PZ-002 player print files as Word documents, using the Norse-Expedition/Print structure.

Structure copied from Norse-Expedition/Print (Print_LivFinalMemo_4x6.docx, Print_HnefataflBoard.docx):
  - Letter portrait page (12240 x 15840 twips), one floating picture per page.
  - Picture is a 300 dpi PNG rendered from the source PDF, placed at its exact physical size,
    anchored to the page (wrapNone), so nothing reflows when printed.
  - Full-page art: margins 0, picture at the page corner.
  - Card / board art smaller than the page: margins 0.25 in, picture centred horizontally,
    with a thin dashed grey trim outline.
Print at 100% / Actual size.

Inputs are the current built PDFs in assets/ (AS-021, AS-024, AS-028).
Outputs go to print/ (a local print master folder, like Norse-Expedition/Print).
"""
from pathlib import Path
import io
import fitz
from PIL import Image
from docx import Document
from docx.shared import Emu
from lxml import etree

R = Path(__file__).resolve().parents[1]
A = R / 'assets'
OUT = R / 'print'; OUT.mkdir(exist_ok=True)
DPI = 300
EMU = 914400  # per inch
LETTER = (8.5, 11.0)

ANCHOR = '''<wp:anchor xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
 xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
 xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"
 xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
 behindDoc="0" distT="0" distB="0" distL="0" distR="0" simplePos="0" locked="0" layoutInCell="1" allowOverlap="1" relativeHeight="1">
<wp:simplePos x="0" y="0"/>
<wp:positionH relativeFrom="page"><wp:posOffset>{x}</wp:posOffset></wp:positionH>
<wp:positionV relativeFrom="page"><wp:posOffset>{y}</wp:posOffset></wp:positionV>
<wp:extent cx="{w}" cy="{h}"/><wp:wrapNone/>
<wp:docPr id="{n}" name="Picture {n}"/>
<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>
<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic>
<pic:nvPicPr><pic:cNvPr id="0" name="image.png"/><pic:cNvPicPr/></pic:nvPicPr>
<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>
<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="rect"/>{line}</pic:spPr>
</pic:pic></a:graphicData></a:graphic></wp:anchor>'''
DASH = '<a:ln w="6350"><a:solidFill><a:srgbClr val="777777"/></a:solidFill><a:prstDash val="dash"/></a:ln>'


def render(pdf, page_index=0):
    """Render a PDF page at 300 dpi; return PNG bytes and the page size in inches."""
    page = fitz.open(pdf)[page_index]
    pm = page.get_pixmap(matrix=fitz.Matrix(DPI / 72, DPI / 72), alpha=False)
    im = Image.frombytes('RGB', (pm.width, pm.height), pm.samples)
    buf = io.BytesIO(); im.save(buf, 'PNG', dpi=(DPI, DPI))
    return buf.getvalue(), (page.rect.width / 72, page.rect.height / 72)


def build(name, pages):
    """pages: list of dict(pdf=Path, centre=bool, outline=bool). One Letter page each."""
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Emu(int(LETTER[0] * EMU)), Emu(int(LETTER[1] * EMU))
    body = doc.element.body
    for p in list(body):
        if p.tag.endswith('}p') or p.tag.endswith('}tbl'): body.remove(p)
    for i, pg in enumerate(pages, 1):
        png, (wi, hi) = render(pg['pdf'])
        rid, _ = doc.part.get_or_add_image(io.BytesIO(png))
        full = abs(wi - LETTER[0]) < 0.01 and abs(hi - LETTER[1]) < 0.01
        w, h = round(wi * EMU), round(hi * EMU)
        x = 0 if full else round((LETTER[0] - wi) / 2 * EMU)
        y = 0 if full else round(pg.get('top', 0.5) * EMU)
        xml = ANCHOR.format(x=x, y=y, w=w, h=h, n=i, rid=rid, line=DASH if pg.get('outline') and not full else '')
        p = doc.add_paragraph(); run = p.add_run()
        drawing = etree.SubElement(run._r, '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}drawing')
        drawing.append(etree.fromstring(xml))
        margin = 0 if full else 360
        # Each page ends with a section break carrying its own page setup, as in the Norse files.
        sect = etree.fromstring(
            '<w:sectPr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:pgSz w:w="12240" w:h="15840"/>'
            f'<w:pgMar w:top="{margin}" w:right="{margin}" w:bottom="{margin}" w:left="{margin}" w:header="720" w:footer="720" w:gutter="0"/>'
            '<w:cols w:space="720"/><w:docGrid w:linePitch="360"/></w:sectPr>')
        if i < len(pages):
            ppr = doc.add_paragraph()._p.get_or_add_pPr(); ppr.append(sect)
        else:
            old = body.find('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}sectPr')
            if old is not None: body.remove(old)
            body.append(sect)
    out = OUT / name
    doc.save(out)
    print(out.name, round(out.stat().st_size / 1e6, 2), 'MB,', len(pages), 'page(s)')


# 1. Star chart: 5.5 x 8.5 in flyer (PR-010), centred on Letter, dashed trim outline (AS-078).
build('Print_Space_StarChart_Flyer_5.5x8.5.docx', [dict(pdf=A / 'space-puzzle-01-star-chart-flyer-5.5x8.5.pdf', outline=True, top=1.25)])
# 2. Frame cutting sheet: full Letter page, opaque cardstock, 1 inch scale bar (AS-081).
build('Print_Space_ConstellationFrames.docx', [dict(pdf=A / 'space-puzzle-01-frame-cutting-sheet-spread.pdf')])
# 3. Bob's observation note: 4 x 6 in, centred, dashed trim outline (AS-028).
build('Print_Space_ObservationNote_4x6.docx', [dict(pdf=A / 'space-constellation-note-bob-v6.pdf', outline=True, top=0.5)])
