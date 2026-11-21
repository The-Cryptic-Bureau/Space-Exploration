"""Churchill-inspired vector cartography; existing rover v4 layout unchanged."""
from pathlib import Path
import json,math,random,xml.etree.ElementTree as ET
R=Path(__file__).resolve().parents[1];O=R/'output/design/rover-cartographic-v1';O.mkdir(parents=True,exist_ok=True)
D=json.loads((R/'output/design/rover-grid-v4/grid.json').read_text(encoding='utf-8'))
NS='http://www.w3.org/2000/svg';ET.register_namespace('',NS)
root=ET.Element('{'+NS+'}svg',{'width':'1400','height':'1120','viewBox':'0 0 1400 1120'})
def el(tag,parent=root,**attrs):return ET.SubElement(parent,'{'+NS+'}'+tag,{k.replace('_','-'):str(v) for k,v in attrs.items()})
def text(x,y,s,size=16,fill='#39494b',weight='400',parent=root,anchor=None,italic=False):
 a={'x':x,'y':y,'font-size':size,'fill':fill,'font-family':'Arial, sans-serif','font-weight':weight}
 if anchor:a['text-anchor']=anchor
 if italic:a['font-style']='italic'
 n=el('text',parent,**a);n.text=s;return n
X,Y,S=76,154,176
def xy(p):return (X+(p[0]+.5)*S,Y+(p[1]+.5)*S)
def path(d,fill='none',stroke='none',width=1,parent=root,**attrs):return el('path',parent,d=d,fill=fill,stroke=stroke,stroke_width=width,**attrs)
def line(x1,y1,x2,y2,stroke='#7b8580',width=1,parent=root,**attrs):return el('line',parent,x1=x1,y1=y1,x2=x2,y2=y2,stroke=stroke,stroke_width=width,**attrs)
def rect(x,y,w,h,fill,stroke='none',width=1,parent=root,**attrs):return el('rect',parent,x=x,y=y,width=w,height=h,fill=fill,stroke=stroke,stroke_width=width,**attrs)
def circle(cx,cy,r,fill,stroke='none',width=1,parent=root):return el('circle',parent,cx=cx,cy=cy,r=r,fill=fill,stroke=stroke,stroke_width=width)
el('title').text='Rover terrain map - cartographic style concept, existing five by five layout'
el('desc').text='Same cells, sun squares, radiation areas, samples and directed borders as rover grid v4. Decorative geographic features do not add movement restrictions.'
rect(0,0,1400,1120,'#fafbf8')
text(76,73,'Rover field map',34,weight='600');text(76,109,'Sector K-17',19,fill='#78827b');text(440,80,'Mars sample collection',20,fill='#66736e')
defs=el('defs');clip=el('clipPath',defs,id='mapclip');rect(X,Y,5*S,5*S,'white',parent=clip)
terrain=el('g',clip_path='url(#mapclip)');rect(X,Y,5*S,5*S,'#e4c6a2',parent=terrain)
# Continuous landforms cross cell borders, as in the Churchill map.
path('M76 154H956V326C882 342 839 317 770 342S632 388 565 346S415 322 358 362S180 330 76 368Z',fill='#c9b299',parent=terrain)
path('M76 224C184 205 249 238 346 216S512 193 602 234S791 242 956 202V284C801 314 717 282 625 304S421 264 336 296S180 291 76 310Z',fill='#d6bfa1',parent=terrain)
path('M76 665C202 611 269 669 354 645S518 622 619 675S792 703 956 655V1034H76Z',fill='#ead6b4',parent=terrain)
path('M370 154C424 254 454 291 432 355S468 487 535 526S625 633 609 690S666 821 700 871S785 988 795 1034',stroke='#d5a47b',width=22,parent=terrain,stroke_linecap='round')
path('M370 154C424 254 454 291 432 355S468 487 535 526S625 633 609 690S666 821 700 871S785 988 795 1034',stroke='#f1dfbd',width=13,parent=terrain,stroke_linecap='round')
path('M76 783C203 754 305 782 382 834S492 925 555 922S678 974 730 1034',stroke='#e4b990',width=8,parent=terrain,stroke_linecap='round')
# Wind-ripple contours and scattered geological detail, kept subordinate to markers.
for i in range(8):
 y=742+i*14
 path(f'M96 {y}C165 {y-28} 211 {y+15} 286 {y-5}S397 {y-28} 444 {y-5}',stroke='#c3a77d',width=.8,parent=terrain,opacity='.55')
for i in range(7):
 y=418+i*13
 path(f'M619 {y}C687 {y-21} 731 {y+17} 795 {y-3}S884 {y-14} 953 {y+5}',stroke='#b89d7f',width=.85,parent=terrain,opacity='.55')
for cx,cy,rx,ry in [(384,650,64,43),(808,786,55,38),(590,220,43,27),(270,421,37,26)]:
 for k in [1,.83,.65]:el('ellipse',terrain,cx=cx,cy=cy,rx=rx*k,ry=ry*k,fill='none',stroke='#af9273',stroke_width=1,opacity='.57')
 path(f'M{cx-rx*.8} {cy+ry*.1}Q{cx} {cy+ry*1.15} {cx+rx*.8} {cy+ry*.1}',stroke='#f5e6ca',width=3,parent=terrain,opacity='.8')
rng=random.Random(29)
for i in range(230):
 x=rng.uniform(X+8,X+5*S-8);y=rng.uniform(Y+8,Y+5*S-8)
 if any(math.hypot(x-xy(s['cell'])[0],y-xy(s['cell'])[1])<55 for s in D['samples']):continue
 el('ellipse',terrain,cx=x,cy=y,rx=rng.uniform(1,3.2),ry=rng.uniform(.5,1.8),fill='#a58c70',opacity='.33')
sun={tuple(p) for p in D['sun']};radiation={tuple(p) for p in D['radiation']};opened={tuple(p) for p in D['cells']}
for y in range(5):
 for x in range(5):
  p=(x,y);left,top=X+x*S,Y+y*S
  if p in sun:rect(left,top,S,S,'#fff4bb',parent=terrain,opacity='.46')
  elif p in opened:rect(left,top,S,S,'#7d7880',parent=terrain,opacity='.09')
# Whole-cell blocking remains explicit; geological shapes merge across contiguous
# cliff squares, instead of repeating one tile illustration in every cell.
blocked={(x,y) for y in range(5) for x in range(5)}-opened
for x,y in sorted(blocked):
 left,top=X+x*S,Y+y*S;rect(left,top,S,S,'#a59d91',parent=terrain,opacity='.64')
remaining=set(blocked)
while remaining:
 group={remaining.pop()};todo=list(group)
 while todo:
  x,y=todo.pop()
  for q in [(x+1,y),(x-1,y),(x,y+1),(x,y-1)]:
   if q in remaining:remaining.remove(q);group.add(q);todo.append(q)
 x0=min(p[0] for p in group);y0=min(p[1] for p in group);x1=max(p[0] for p in group)+1;y1=max(p[1] for p in group)+1
 left,top=X+x0*S,Y+y0*S;w,h=(x1-x0)*S,(y1-y0)*S
 outline=[(.06,.03),(.43,.05),(.88,.025),(.96,.13),(.92,.38),(.97,.63),(.90,.96),(.72,.90),(.48,.98),(.26,.91),(.04,.95),(.06,.63),(.03,.36)]
 for j,k in enumerate([1,.84,.68,.52]):
  pts=[(left+w*(.5+(u-.5)*k),top+h*(.5+(v-.5)*k)) for u,v in outline]
  path('M'+'L'.join(f'{a:.2f} {b:.2f}' for a,b in pts)+'Z',fill='#b9ab96' if j==0 else 'none',stroke='#8e8374',width=1.4 if j==0 else .8,parent=terrain,opacity='.9' if j==0 else '.63')
 # Cliff hachures follow the irregular southern rim.
 rim=[(left+w*u,top+h*v) for u,v in outline[6:11]]
 for (ax,ay),(bx,by) in zip(rim,rim[1:]):
  count=max(2,int(math.hypot(bx-ax,by-ay)/17))
  for i in range(count):
   t=i/count;xx=ax+(bx-ax)*t;yy=ay+(by-ay)*t;line(xx,yy,xx+1,yy+9,'#776f64',1.1,terrain)
for x,y in sorted(blocked):
 cx,cy=X+(x+1)*S-21,Y+(y+1)*S-18;circle(cx,cy,10,'#6f746e','#fffdf8',1.8,terrain);text(cx,cy+4,'×',15,'white','600',terrain,'middle')
# Radiation extent is grid-exact, with hatching and an explicit badge on every cell.
for x,y in radiation:
 left,top=X+x*S,Y+y*S
 rect(left+2,top+2,S-4,S-4,'#c77e74',parent=terrain,opacity='.20')
 for k in range(0,int(S*2),18):
  a=max(0,k-S);b=min(S,k);line(left+a,top+S-(k-a),left+b,top+S-(k-b),'#b77267',.8,terrain,opacity='.32')
 rect(left+12,top+13,42,26,'#b96c61','#fffaf2',1,parent=terrain,rx=13);text(left+33,top+31,'R',17,'white','600',terrain,'middle')
# Soft geographic labels are visual context, not additional rule categories.
text(626,296,'Basalt flats',18,'#806f61',parent=terrain,italic=True)
text(306,774,'Wind-scoured plain',17,'#9a886f',parent=terrain,italic=True)
text(673,632,'Dry channel',17,'#a37e60',parent=terrain,italic=True)
# The gameplay grid and coordinate labels sit above the terrain.
for i in range(6):
 line(X+i*S,Y,X+i*S,Y+5*S,'#63726b',1.1)
 line(X,Y+i*S,X+5*S,Y+i*S,'#63726b',1.1)
rect(X,Y,5*S,5*S,'none','#52685f',3)
for i in range(5):
 text(X+(i+.5)*S,Y-13,chr(65+i),13,'#6c7b73',anchor='middle');text(X-19,Y+(i+.5)*S+5,str(i+1),13,'#6c7b73',anchor='middle')
def sun_icon(cx,cy,parent=root):
 circle(cx,cy,8,'#fff5c9','#a98743',1.3,parent)
 for a in range(0,360,45):
  ux,uy=math.cos(math.radians(a)),math.sin(math.radians(a));line(cx+11*ux,cy+11*uy,cx+16*ux,cy+16*uy,'#a98743',1.2,parent)
for p in sun:
 cx,cy=xy(p);sun_icon(cx+S/2-25,cy-S/2+25)
def badge(cx,cy,kind):
 circle(cx,cy,21,'#6b8b90' if kind=='start' else '#668579','#fffef9',3)
 if kind=='start':
  path(f'M{cx-11} {cy+9}L{cx} {cy-13}L{cx+11} {cy+9}Z',stroke='white',width=2)
  line(cx-15,cy+12,cx+15,cy+12,'white',1.7)
 else:
  rect(cx-10,cy-4,20,13,'none','white',1.7)
  path(f'M{cx-12} {cy-4}L{cx} {cy-14}L{cx+12} {cy-4}',stroke='white',width=1.7)
for p,kind,label in [(D['start'],'start','LANDER'),(D['finish'],'finish','STATION')]:
 cx,cy=xy(p);badge(cx,cy-7,kind);rect(cx-48,cy+25,96,25,'#fffdf7',parent=root,rx=4,opacity='.94');text(cx,cy+43,label,12,weight='600',anchor='middle')
for s in D['samples']:
 cx,cy=xy(s['cell']);circle(cx,cy-8,22,'#a35f3e','#fffdf6',3);text(cx,cy,str(s['digit']),24,'white','600',anchor='middle')
 rect(cx-43,cy+21,86,27,'#fffdf7','#c7b99f',.7,rx=4);text(cx,cy+40,str(s['grams'])+' g',15,weight='600',anchor='middle')
for a,b in D['slopes']:
 ax,ay=xy(a);bx,by=xy(b);cx,cy=(ax+bx)/2,(ay+by)/2;ux,uy=(bx-ax)/S,(by-ay)/S
 rect(cx-19,cy-17,38,34,'#fffdf7','#7e8376',1.1,rx=5)
 line(cx-11*ux,cy-11*uy,cx+9*ux,cy+9*uy,'#9b6b43',3)
 path(f'M{cx+13*ux} {cy+13*uy}L{cx+3*ux-6*uy} {cy+3*uy+6*ux}L{cx+3*ux+6*uy} {cy+3*uy-6*ux}Z',fill='#9b6b43')
# Churchill-style compass and clean legend column.
text(1190,178,'N',25,weight='600',anchor='middle');path('M1190 195L1171 259L1190 245L1209 259Z',fill='#39494b')
text(1012,322,'Terrain & symbols',22,weight='600')
def swatch(y,fill,label):rect(1012,y-15,26,18,fill,'#9caa9f',.8);text(1052,y,label,16)
swatch(362,'#f1dca7','Sunlit ground (+1)');swatch(398,'#cbb89f','Shaded ground');swatch(434,'#b2a99a','Cliff / impassable');swatch(470,'#e0b4a5','Radiation area')
text(1052,494,'Hatching marks the full square',12,'#7b8278')
line(1014,533,1038,533,'#a46c43',2.6);path('M1038 533L1030 528L1030 538Z',fill='#a46c43');text(1052,538,'One-way border',16)
badge(1025,588,'start');text(1057,593,'Lander / start',16)
badge(1025,639,'finish');text(1057,644,'Station / finish',16)
circle(1025,696,17,'#a35f3e','#fffdf6',2);text(1025,702,'4',18,'white','600',anchor='middle');text(1057,701,'Sample number',16);text(1057,723,'Weight shown beneath',12,'#7b8278')
line(1012,762,1325,762,'#cbd2c8',1)
text(1012,799,'Mission limits',18,weight='600');text(1012,835,'Battery capacity',15);text(1310,835,'30',17,weight='600',anchor='end')
text(1012,870,'Rover radiation',15);text(1310,870,'2',17,weight='600',anchor='end');text(1012,905,'Each sample',15);text(1310,905,'1',17,weight='600',anchor='end')
text(1012,956,'Unmarked open squares are shaded.',12,'#7b8278');text(1012,978,'Move between adjacent open squares.',12,'#7b8278')
text(76,1080,'K-17  /  ROVER FIELD SURVEY',12,'#7c857d');text(956,1080,'NORTH UP',12,'#7c857d',anchor='end')
svg=O/'Rover_Cartographic_Style_v1.svg';ET.ElementTree(root).write(svg,encoding='utf-8',xml_declaration=True)
(O/'preview.html').write_text('<!doctype html><meta charset="utf-8"><title>Rover map style</title><style>body{margin:0;background:#fafbf8}svg{display:block;width:100%;height:auto}</style>'+svg.read_text(encoding='utf-8').split('?>',1)[-1],encoding='utf-8')
(O/'style-audit.json').write_text(json.dumps({'reference':'Canada-Exploration/assets/churchill-map/Churchill_Map_v7_Preview.png','source_grid':'output/design/rover-grid-v4/grid.json','same_game_layout':True,'map_style':'continuous geographic vector cartography, muted terrain, compass and separate icon legend','sun_cells':D['sun'],'radiation_cells':D['radiation'],'samples':D['samples'],'blocked_cells':sorted({(x,y) for y in range(5) for x in range(5)}-opened),'directed_borders':D['slopes'],'decorative_landforms':'no additional movement rules','physical_test':'not performed'},indent=2),encoding='utf-8')
print('Built native SVG style preview, preserving game layout.')
