"""Real font specimens; no generated lettering or existing note edits."""
from pathlib import Path
import urllib.request,concurrent.futures,json
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
import pdfplumber
R=Path(__file__).resolve().parents[1];O=R/'output/pdf/font-comparison';O.mkdir(parents=True,exist_ok=True)
F=R/'source/fonts/handwriting-candidates';F.mkdir(parents=True,exist_ok=True)
choices=[('Patrick Hand','patrickhand','PatrickHand-Regular.ttf','Closest overall: tidy, upright and easy to read.'),
 ('Architects Daughter','architectsdaughter','ArchitectsDaughter-Regular.ttf','More angular: a stronger technical-notebook feel.'),
 ('Kalam','kalam','Kalam-Regular.ttf','More personal: warmer, with a noticeable rightward lean.'),
 ('Handlee','handlee','Handlee-Regular.ttf','Softer and rounder: friendly, with a lighter pen stroke.')]
base='https://raw.githubusercontent.com/google/fonts/main/ofl/'
def download(job):
 slug,filename=job;dest=F/slug/filename;dest.parent.mkdir(exist_ok=True)
 url=base+slug+'/'+filename
 if not dest.exists():
  request=urllib.request.Request(url,headers={'User-Agent':'EscapeBackpack-font-comparison'})
  with urllib.request.urlopen(request,timeout=45) as response:dest.write_bytes(response.read())
 return {'file':str(dest.relative_to(R)),'source':url}
jobs=[(slug,fn) for _,slug,file,_ in choices for fn in [file,'OFL.txt']]
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:manifest=list(pool.map(download,jobs))
for name,slug,file,_ in choices:
 assert 'SIL OPEN FONT LICENSE' in (F/slug/'OFL.txt').read_text(encoding='utf-8').upper()
 pdfmetrics.registerFont(TTFont(name,str(F/slug/file)))
shared=R.parent/'EscapeBackpack/Fonts/IBM_Plex_Mono'
for n,f in [('Mono','IBMPlexMono-Regular.ttf'),('Medium','IBMPlexMono-Medium.ttf')]:pdfmetrics.registerFont(TTFont(n,str(shared/f)))
INK=HexColor('#263746');MUTE=HexColor('#63747D');LINE=HexColor('#D7DFE4')
c=canvas.Canvas(str(O/'Handwriting_Font_Comparison.pdf'),pagesize=(612,792));c.setTitle('Handwriting font comparison - actual embedded typefaces');c.setAuthor('Escape Backpack')
def text(x,y,t,font,size,color=INK):c.setFillColor(color);c.setFont(font,size);c.drawString(x,y,t)
text(36,754,'FOUR REAL HANDWRITING FONTS','Medium',18)
text(36,731,'Same text at 14 pt / regular weight / no artificial styling','Mono',8.5,MUTE)
for i,(name,slug,file,desc) in enumerate(choices):
 y=699-i*155
 text(36,y,f'{i+1}. {name}','Medium',11)
 text(36,y-17,desc,'Mono',7.5,MUTE)
 for dy,s in [(43,"I've made these observations over a few nights,"),(63,'trying to find some old constellations.'),(89,'The first night, I found Lyra with the help of Vega.')]:text(36,y-dy,s,name,14)
 text(36,y-114,'Vega / Deneb / Altair    0123456789    Aa Bb Gg Yy',name,12,MUTE)
 c.setStrokeColor(LINE);c.setLineWidth(.5);c.line(36,y-133,576,y-133)
text(36,31,'Google Fonts / SIL Open Font License 1.1 / specimens are editable font text','Mono',7,MUTE)
c.showPage();c.save()
with pdfplumber.open(O/'Handwriting_Font_Comparison.pdf') as pdf:
 assert len(pdf.pages)==1 and (pdf.pages[0].width,pdf.pages[0].height)==(612,792)
 assert all(0<=ch['x0']<ch['x1']<=612 and 0<=ch['top']<ch['bottom']<=792 for ch in pdf.pages[0].chars)
 for name,_,_,_ in choices:assert name in pdf.pages[0].extract_text()
(O/'font-sources.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('Four real fonts and OFL licences downloaded from official Google Fonts repository; one-page PDF verified.')
