"""Animate audited game geometry, with constant-length links and a transparent reading aperture."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import math,json
R=Path(__file__).resolve().parents[1];O=R/'output/gif/canadarm-solution-v1';O.mkdir(parents=True,exist_ok=True)
A=json.loads((R/'output/pdf/canadarm-sketch-v1/geometry-audit.json').read_text())
F=R.parent/'EscapeBackpack/Fonts/IBM_Plex_Mono'
font=lambda n:ImageFont.truetype(str(F/'IBMPlexMono-Regular.ttf'),n)
medium=lambda n:ImageFont.truetype(str(F/'IBMPlexMono-Medium.ttf'),n)
INK='#263b4b';MUTE='#677b85';PALE='#dfe7eb';GREEN='#16765f';BG='#ffffff'
W,H=1000,1190;S=1.65;X,Y=84,238
def xy(p):return (X+(p[0]-54)*S,Y+(650-p[1])*S)
def ellipse(d,p,r,fill=None,outline=INK,width=2):d.ellipse((p[0]-r,p[1]-r,p[0]+r,p[1]+r),fill=fill,outline=outline,width=width)
def text(d,p,s,f,color=INK,anchor='la'):d.text(p,s,font=f,fill=color,anchor=anchor)
base=Image.new('RGB',(W,H),BG);d=ImageDraw.Draw(base)
for x in range(54,559,28):d.line([xy((x,180)),xy((x,650))],fill=PALE,width=1)
for y in range(180,651,28):d.line([xy((54,y)),xy((558,y))],fill=PALE,width=1)
d.rectangle([xy((54,650)),xy((558,180))],outline='#cbd8df',width=2)
targets=[(p['points_pt'][-1],p['candidate_digit']) for p in A['poses']]
for p,digit in targets+A['decoy_points']:
 q=xy(p);ellipse(d,q,13*S,outline=MUTE,width=1);text(d,q,str(digit),medium(18),anchor='mm')
bp=xy(A['fixed_base_pt']);d.rectangle((bp[0]-39,bp[1]-25,bp[0]+39,bp[1]+50),fill=BG,outline=INK,width=2)
text(d,(bp[0],bp[1]+32),'BASE',medium(13),anchor='mm')
def unit(a):return np.array([math.cos(math.radians(a)),math.sin(math.radians(a))])
def points(angles):
 pp=[np.array(A['fixed_base_pt'],dtype=float)]
 for l,a in zip(A['lengths_pt'],angles):pp.append(pp[-1]+l*unit(a))
 for p,q,l in zip(pp,pp[1:],A['lengths_pt']):assert abs(np.linalg.norm(p-q)-l)<1e-8
 return pp
def sketch(draw,pose,upper,cx,cy):
 a,b,c,e=[np.array(p) for p in pose['points_pt']]
 pts=np.array([a,b,b+.23*(c-b)]) if upper else np.array([b+.23*(a-b),b,c,e])
 mid=(pts.min(axis=0)+pts.max(axis=0))/2
 qq=[(cx+(p[0]-mid[0])*.72,cy-(p[1]-mid[1])*.72) for p in pts]
 draw.line(qq,fill=INK,width=4)
 labels=[(0,'S'),(1,'E')] if upper else [(1,'E'),(2,'W')]
 for i,label in labels:ellipse(draw,qq[i],5,fill=BG);text(draw,(qq[i][0]-12,qq[i][1]-14),label,medium(12),anchor='mm')
 if not upper:ellipse(draw,qq[-1],10,outline=INK)
 draw.line([(cx+100,cy+15),(cx+100,cy-18)],fill=MUTE,width=2);draw.polygon([(cx+100,cy-21),(cx+95,cy-12),(cx+105,cy-12)],fill=MUTE)
 text(draw,(cx+110,cy-24),'UP',font(11),MUTE)

def frame(aa,index,revealed,stage='hold'):
 im=base.copy();dr=ImageDraw.Draw(im)
 text(dr,(45,18),'CANADARM / SOLUTION',medium(27))
 heading='Moving to test '+str(index+1) if stage=='move' else ('All four manoeuvres complete' if stage=='finish' else 'Test '+str(index+1)+' / 4: combine the two views at E')
 text(dr,(45,57),heading,font(17),GREEN if stage=='finish' else MUTE)
 sketch(dr,A['poses'][index],True,245,155);sketch(dr,A['poses'][index],False,705,155)
 text(dr,(245,95),'shoulder / elbow',font(13),MUTE,anchor='mm');text(dr,(705,95),'elbow / hand',font(13),MUTE,anchor='mm')
 pp=points(aa);qq=[xy(p) for p in pp]
 if stage!='move':ellipse(dr,qq[-1],32,outline=GREEN,width=4)
 for p,q in zip(qq,qq[1:]):
  dr.line([p,q],fill=INK,width=34);ellipse(dr,p,17,fill=INK,outline=INK);ellipse(dr,q,17,fill=INK,outline=INK)
  dr.line([p,q],fill='#f9fbfc',width=28);ellipse(dr,p,14,fill='#f9fbfc',outline='#f9fbfc');ellipse(dr,q,14,fill='#f9fbfc',outline='#f9fbfc')
  dr.line([p,q],fill='#cbd8df',width=2)
 for q in qq[:-1]:ellipse(dr,q,7,fill=BG,outline=INK,width=2)
 head=qq[-1];ellipse(dr,head,15*S,fill=BG,outline=INK,width=3)
 aperture=Image.new('L',(W,H),0);md=ImageDraw.Draw(aperture);ellipse(md,head,9*S,fill=255,outline=255,width=1)
 im.paste(base,(0,0),aperture);dr=ImageDraw.Draw(im);ellipse(dr,head,9*S,outline=INK,width=2)
 # Same fixed pivot in every frame; no translation/stretching of the arm pieces.
 assert np.linalg.norm(pp[0]-A['fixed_base_pt'])<1e-8
 if stage!='move':assert np.linalg.norm(pp[-1]-A['poses'][index]['points_pt'][-1])<1e-7
 dr.rectangle((0,1032,W,H),fill=BG)
 caption='Read the digit through the hand' if stage=='hold' else ('Read in test order' if stage=='finish' else 'Keep BASE fixed while the joints turn')
 text(dr,(W/2,1050),caption,font(18),MUTE,anchor='mm')
 for i in range(4):
  x=350+i*100;dr.rounded_rectangle((x-35,1080,x+35,1140),radius=8,fill='#eaf5f0' if i<revealed else '#f4f6f8',outline=GREEN if i<revealed else '#cbd8df',width=2)
  text(dr,(x,1110),str(A['poses'][i]['candidate_digit']) if i<revealed else '-',medium(33),GREEN if i<revealed else MUTE,anchor='mm')
 text(dr,(W/2,1169),'Prototype solution / candidate code / physical test pending',font(13),MUTE,anchor='mm')
 return im

frames=[];durations=[];holds=[]
for i,pose in enumerate(A['poses']):
 aa=np.array(pose['internal_absolute_angles_deg'],dtype=float)
 if i:
  previous=np.array(A['poses'][i-1]['internal_absolute_angles_deg'],dtype=float);delta=(aa-previous+180)%360-180
  for j in range(1,13):
   t=j/13;t=t*t*(3-2*t)
   frames.append(frame(previous+delta*t,i,i,'move'));durations.append(70)
 still=frame(aa,i,i+1,'hold');holds.append(still);frames.append(still);durations.append(2600)
frames.append(frame(np.array(A['poses'][-1]['internal_absolute_angles_deg']),3,4,'finish'));durations.append(3600)
# One shared palette avoids colour flashing between frames.
palette=holds[0].quantize(colors=128).getpalette();pal=Image.new('P',(1,1));pal.putpalette(palette)
indexed=[im.quantize(palette=pal,dither=Image.Dither.NONE) for im in frames]
out=O/'Canadarm_Solution.gif';indexed[0].save(out,save_all=True,append_images=indexed[1:],duration=durations,loop=0,disposal=2,optimize=False)
with Image.open(out) as check:
 assert check.n_frames==len(frames);assert check.size==(W,H)
 total=0
 for i in range(check.n_frames):check.seek(i);total+=check.info.get('duration',0)
 assert total==sum(durations)
# Compact four-state inspection sheet, not a player asset.
thumbs=Image.new('RGB',(1000,1190),BG)
for i,im in enumerate([frame(np.array(p['internal_absolute_angles_deg']),i,i+1) for i,p in enumerate(A['poses'])]):
 im.thumbnail((500,595));thumbs.paste(im,((i%2)*500,(i//2)*595))
thumbs.save(O/'Four_Poses_Check.png')
frames[0].save(O/'First_Frame.png');frames[-1].save(O/'Final_Frame.png')
(O/'animation-audit.json').write_text(json.dumps({'frames':len(frames),'duration_ms':sum(durations),'loop':True,'size_px':[W,H],
 'candidate_code':A['candidate_code'],'source_audit':'output/pdf/canadarm-sketch-v1/geometry-audit.json',
 'checks':['constant base and all three link lengths on every frame','exact four pose endpoints','shared palette and frame/duration reopening'],
 'physical_test':'not performed'},indent=2),encoding='utf-8')
print('GIF verified:',len(frames),'frames,',sum(durations)/1000,'seconds;',round(out.stat().st_size/1024),'KB; constant link lengths and exact four poses.')
