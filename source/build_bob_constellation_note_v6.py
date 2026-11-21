"""Native 12 pt Handlee prose with separately clipped existing pencil sketches."""
from pathlib import Path
import json
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
import pdfplumber

R=Path(__file__).resolve().parents[1];O=R/'output/pdf/uncle-note-v6-bob';O.mkdir(parents=True,exist_ok=True)
F=R.parent/'EscapeBackpack/Fonts/IBM_Plex_Mono'
for n,f in [('Mono','IBMPlexMono-Regular.ttf'),('Medium','IBMPlexMono-Medium.ttf')]:pdfmetrics.registerFont(TTFont(n,str(F/f)))
pdfmetrics.registerFont(TTFont('Handlee',str(R/'source/fonts/handwriting-candidates/handlee/Handlee-Regular.ttf')))
ART=R/'assets/uncle-note-v4/Handwritten_Body.png'
COPY=R/'assets/uncle-note-v4/note-text.txt'
PARAS=COPY.read_text(encoding='utf-8').strip().split('\n\n')
INK=HexColor('#263746');RULE=HexColor('#92989A')
M=6/25.4*72;BODY=12;LEADING=14.4
boxes=[]

def drawing(c,pixel_box,x,y,width):
 # PDF clipping extracts the visible drawing region at placement time. The source
 # image is unchanged; generated handwriting outside the clip is not displayed.
 iw,ih=Image.open(ART).size;x0,y0,x1,y1=pixel_box;s=width/(x1-x0);height=(y1-y0)*s
 c.saveState();p=c.beginPath();p.rect(x,y,width,height);c.clipPath(p,stroke=0,fill=0)
 c.drawImage(str(ART),x-x0*s,y-(ih-y1)*s,width=iw*s,height=ih*s)
 c.restoreState();return (x,y,x+width,y+height)

def note(c,ox=0,oy=0):
 c.saveState();c.translate(ox,oy);c.setFillColor(INK);c.setFont('Medium',12);c.drawString(18,399,'SKY OBSERVATIONS')
 c.setStrokeColor(INK);c.setLineWidth(.65);c.line(18,389,270,389)
 c.setFont('Mono',8.5);c.drawString(18,369,'Date');c.drawString(160,369,'Time');c.drawString(18,345,'Location')
 c.setStrokeColor(RULE);c.setLineWidth(.4)
 for a,b in [((46,366),(142,366)),((188,366),(270,366)),((65,342),(270,342))]:c.line(*a,*b)
 y=318;body_boxes=[]
 for i,para in enumerate(PARAS):
  x=90 if i==6 else M
  width=182 if i in [1,2,6] else 288-2*M
  lines=simpleSplit(para,'Handlee',BODY,width)
  for text in lines:
   c.setFillColor(INK);c.setFont('Handlee',BODY);c.drawString(x,y,text)
   body_boxes.append((x,y-4,x+pdfmetrics.stringWidth(text,'Handlee',BODY),y+11))
   y-=LEADING
  y-=6
 assert y>20,(y,'Body overflow')
 telescope=drawing(c,(825,475,1075,805),212,181,59)
 corner=drawing(c,(65,1140,365,1385),M,18,62)
 for pic in [telescope,corner]:
  for text in body_boxes:
   assert pic[2]<=text[0] or pic[0]>=text[2] or pic[3]<=text[1] or pic[1]>=text[3],(pic,text)
 c.setFillColor(INK);c.setFont('Handlee',12);c.drawRightString(271,20,'Bob')
 boxes.extend(body_boxes);c.restoreState()

for fn,size,offset in [('Uncles_Observations_4x6.pdf',(288,432),(0,0)),('Uncles_Observations_Letter.pdf',(612,792),(162,180))]:
 c=canvas.Canvas(str(O/fn),pagesize=size);c.setTitle('Uncle observation note - 12 pt Handlee native text');c.setAuthor('Escape Backpack');note(c,*offset)
 if size==(612,792):
  x,y=offset;c.setStrokeColor(RULE);c.setLineWidth(.4)
  for px,sx in [(x,-1),(x+288,1)]:
   for py,sy in [(y,-1),(y+432,1)]:c.line(px+sx*4,py,px+sx*12,py);c.line(px,py+sy*4,px,py+sy*12)
  c.setFillColor(INK);c.setFont('Mono',8);c.drawCentredString(306,108,'Print at 100% / Actual size. Cut at the crop marks.')
  c.setFont('Mono',7);c.drawCentredString(306,92,'Finished note: 4 x 6 inches.')
 c.showPage();c.save()
 with pdfplumber.open(O/fn) as pdf:
  assert len(pdf.pages)==1 and (pdf.pages[0].width,pdf.pages[0].height)==size
  p=pdf.pages[0];body=[ch for ch in p.chars if 'Handlee' in ch['fontname']]
  assert body and all(abs(ch['size']-12)<.01 for ch in body)
  reconstructed=''.join(ch['text'] for ch in body)
  assert ''.join(reconstructed.split())==''.join(''.join(PARAS+['Bob']).split()),'Prose differs from approved copy'
  assert all(0<=ch['x0']<ch['x1']<=size[0] and 0<=ch['top']<ch['bottom']<=size[1] for ch in p.chars)
(O/'typography.json').write_text(json.dumps({'body_font':'Handlee Regular','body_size_pt':BODY,'body_leading_pt':LEADING,
 'body_side_margins_mm':6,'header_font':'IBM Plex Mono Medium','header_size_pt':12,'field_label_size_pt':8.5,
 'body_is_native_text':True,'signature':'Bob','signature_size_pt':12,'drawings':'Two clipped placements of unchanged prior source image',
 'text_source':str(COPY.relative_to(R)),'physical_test':'not performed'},indent=2),encoding='utf-8')
(O/'README.txt').write_text('''HANDLEE OBSERVATION NOTE - FIRST PUZZLE / SIGNED BOB
Body: real Handlee Regular, 12 pt, 14.4 pt leading, 6 mm side margins.
Printed form: IBM Plex Mono Medium 12 pt heading, IBM Plex Mono 8.5 pt fields.
All visible prose is embedded native selectable text. The two pencil drawings are
separate clipped placements from the unchanged earlier illustration source.
Exact-size 4 x 6 PDF and letter print version; print letter at 100% and trim.
User-approved wording and relative night order unchanged. Blank calendar fields.
Signature: Bob, actual Handlee 12 pt at the end of the card.
Handlee TTF and OFL licence: source/fonts/handwriting-candidates/handlee/.
Builder: source/build_handlee_uncle_note_v5.py. No font system installation.
Physical print, legibility and player testing remain pending.
''',encoding='utf-8')
print('Verified: native Handlee text exactly matches copy at 12 pt; 6 mm margins; two PDF sizes; no sketch/text overlaps.')
