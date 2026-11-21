"""Place approved-style handwritten body under the established observation header."""
from pathlib import Path
import sys,shutil,json
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
import pdfplumber

R=Path(__file__).resolve().parents[1];O=R/'output/pdf/uncle-note-v4';O.mkdir(parents=True,exist_ok=True)
ART=R/'assets/uncle-note-v4';ART.mkdir(parents=True,exist_ok=True)
if len(sys.argv)>1:shutil.copy2(sys.argv[1],ART/'Handwritten_Body.png')
image=ART/'Handwritten_Body.png'
F=R.parent/'EscapeBackpack/Fonts/IBM_Plex_Mono'
for n,f in [('Mono','IBMPlexMono-Regular.ttf'),('Medium','IBMPlexMono-Medium.ttf')]:pdfmetrics.registerFont(TTFont(n,str(F/f)))
INK=HexColor('#31383B');RULE=HexColor('#92989A')
def note(c,x=0,y=0):
 c.saveState();c.translate(x,y);c.setFillColor(INK);c.setFont('Medium',12)
 c.drawString(18,399,'SKY OBSERVATIONS');c.setStrokeColor(INK);c.setLineWidth(.65);c.line(18,389,270,389)
 c.setFont('Mono',8.5);c.drawString(18,369,'Date');c.drawString(160,369,'Time');c.drawString(18,345,'Location')
 c.setStrokeColor(RULE);c.setLineWidth(.4)
 for a,b in [((46,366),(142,366)),((188,366),(270,366)),((65,342),(270,342))]:c.line(*a,*b)
 # Preserve image aspect ratio and keep all handwritten content within the blank body.
 im=Image.open(image);w,h=im.size;scale=min(252/w,315/h)
 ww,hh=w*scale,h*scale;c.drawImage(str(image),18+(252-ww)/2,18+(315-hh)/2,width=ww,height=hh)
 c.restoreState()

p=O/'Uncles_Observations_4x6.pdf';c=canvas.Canvas(str(p),pagesize=(288,432))
c.setTitle('Uncle observation note - constellation puzzle two');c.setAuthor('Escape Backpack');note(c);c.showPage();c.save()
p=O/'Uncles_Observations_Letter.pdf';c=canvas.Canvas(str(p),pagesize=(612,792));c.setTitle('Uncle observation note - letter print at actual size');c.setAuthor('Escape Backpack')
x,y=162,180;note(c,x,y);c.setStrokeColor(RULE);c.setLineWidth(.4)
for px,sx in [(x,-1),(x+288,1)]:
 for py,sy in [(y,-1),(y+432,1)]:c.line(px+sx*4,py,px+sx*12,py);c.line(px,py+sy*4,px,py+sy*12)
c.setFillColor(INK);c.setFont('Mono',8);c.drawCentredString(306,108,'Print at 100% / Actual size. Cut at the crop marks.')
c.setFont('Mono',7);c.drawCentredString(306,92,'Finished note: 4 x 6 inches.');c.showPage();c.save()
for fn,size in [('Uncles_Observations_4x6.pdf',(288,432)),('Uncles_Observations_Letter.pdf',(612,792))]:
 with pdfplumber.open(O/fn) as pdf:
  assert len(pdf.pages)==1 and (pdf.pages[0].width,pdf.pages[0].height)==size
  assert all(0<=ch['x0']<ch['x1']<=size[0] and 0<=ch['top']<ch['bottom']<=size[1] for ch in pdf.pages[0].chars)
(O/'README.txt').write_text('''UNCLE OBSERVATION NOTE - THREE NIGHTS / PUZZLE TWO
Two versions of the same 4 x 6 inch note: exact-size PDF and letter print with crop marks.
Print the letter version at 100% / Actual size and cut to the crop marks.
The handwriting reproduces the selected Engineer's notebook visual style (PR-007 /
AS-007 centre column). It is generated hand printing, not an installable font.
The printed form header still uses IBM Plex Mono. The former cursive Nothing You
Could Do font was an unapproved substitute and is not used in this revised note.
The tiny sketches illustrate a telescope and one marked alignment corner; they are
not complete constellation diagrams or counting surfaces. Count on the separate map.
The prose follows the designer's three-night wording, with grammar smoothed.
First Lyra, second Cygnus, last Aquila establishes the count order. Exact calendar
dates/time/location remain blank. This relative night ordering replaces the need
for three exact dated entries in the clue. No answer digits are printed on the note.
Physical print/playtest pending.
''',encoding='utf-8')
print('Verified: exact 4 x 6 note and one-page letter printing version.')
