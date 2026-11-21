"""Colour reference of the existing catalogue-position chart; no mask markings."""
from pathlib import Path
import json
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets/constellation-cutouts-v1'
fields=json.loads((OUT/'geometry-audit-v1.json').read_text())['fields']
fonts=ROOT.parent/'EscapeBackpack/Fonts/IBM_Plex_Mono'
for n,f in [('Plex','IBMPlexMono-Regular.ttf'),('Medium','IBMPlexMono-Medium.ttf')]:
    pdfmetrics.registerFont(TTFont(n,str(fonts/f)))
colours={'Aagjuuk':'#16836C','Tukturjuit':'#CE5340','Ullaktut':'#2965B5'}
labels={'Aagjuuk':'AAGJUUK','Tukturjuit':'TUKTURJUIT / THE CARIBOU','Ullaktut':'ULLAKTUT / THE RUNNERS'}
edges={'Aagjuuk':[('Altair','Tarazed')],
       'Tukturjuit':[('Dubhe','Merak'),('Merak','Phecda'),('Phecda','Megrez'),('Megrez','Dubhe'),
                    ('Megrez','Alioth'),('Alioth','Mizar'),('Mizar','Alkaid')],
       'Ullaktut':[('Mintaka','Alnilam'),('Alnilam','Alnitak')]}
c=canvas.Canvas(str(OUT/'Inuit_Constellations_Coloured_v1.pdf'),pagesize=(612,792))
c.setTitle('Three Inuit constellations - colour reference')
c.setFillColor(HexColor('#243543'));c.setFont('Medium',21)
c.drawString(36,735,'INUIT CONSTELLATIONS')
c.setFont('Plex',9);c.setFillColor(HexColor('#63717B'))
c.drawString(36,713,'Three enlarged star fields')
for f in fields:
    colour=HexColor(colours[f['name']])
    c.setFillColor(HexColor('#FAFBFC'));c.setStrokeColor(HexColor('#E1E6E9'));c.setLineWidth(.5)
    c.roundRect(36,f['y'],540,168,6,fill=1,stroke=1)
    c.setFillColor(colour);c.setFont('Medium',10)
    c.drawString(48,f['y']+148,labels[f['name']])
    byname={s['name']:s for s in f['stars'] if s['target']}
    c.setStrokeColor(colour);c.setLineWidth(1.05)
    for a,b in edges[f['name']]:
        x,y=byname[a]['global'];xx,yy=byname[b]['global'];c.line(x,y,xx,yy)
    for s in f['stars']:
        x,y=s['global']
        c.setFillColor(colour if s['target'] else HexColor('#A0A8B0'))
        c.circle(x,y,3.3 if s['target'] else max(.7,1.7-.15*s['mag']),fill=1,stroke=0)
c.setFillColor(HexColor('#63717B'));c.setFont('Plex',7)
c.drawString(36,83,'Selected stars; fields enlarged and rotated separately.')
c.drawString(36,68,'Connecting lines are identification guides for this reference.')
c.setFont('Plex',6.5)
c.drawString(36,36,'Star positions: HYG v4.1 / David Nash / CC BY-SA 4.0. Modified selection and projection.')
c.showPage();c.save()
print('Created colour-reference chart.')
