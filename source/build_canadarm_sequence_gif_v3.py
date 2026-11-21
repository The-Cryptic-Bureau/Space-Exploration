"""One relative joint movement at a time, using eased 20 fps motion."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import json,math,random
from shapely.geometry import LineString,Point
R=Path(__file__).resolve().parents[1];O=R/'output/gif/canadarm-sequence-v3';O.mkdir(parents=True,exist_ok=True)
A=json.loads((R/'output/pdf/canadarm-board-v3/geometry-audit.json').read_text(encoding='utf-8'))
F=R.parent/'EscapeBackpack/Fonts/IBM_Plex_Mono';font=lambda size:ImageFont.truetype(str(F/'IBMPlexMono-Regular.ttf'),size);bold=lambda size:ImageFont.truetype(str(F/'IBMPlexMono-Medium.ttf'),size)
INK='#263b4b';MUTE='#677b85';GREEN='#16765f';ORANGE='#c06b26';WHITE='#ffffff'
W,H=900,1120;S=1.5;X,Y=72,225

def xy(p):return (X+(p[0]-54)*S,Y+(650-p[1])*S)
def ellipse(d,p,r,fill=None,outline=INK,width=2):d.ellipse((p[0]-r,p[1]-r,p[0]+r,p[1]+r),fill=fill,outline=outline,width=width)
def text(d,p,s,f,color=INK,anchor='la'):d.text(p,s,font=f,fill=color,anchor=anchor)
def unit(deg):return np.array([math.cos(math.radians(deg)),math.sin(math.radians(deg))])
basept=np.array([306.,280.]);lengths=np.array(A['lengths_pt']);digits=[p['digit'] for p in A['checkpoints']]
def pose(q):
 pp=[basept]
 for length,angle in zip(lengths,np.cumsum(q)):pp.append(pp[-1]+length*unit(angle))
 pp=np.array(pp);assert np.allclose(np.linalg.norm(np.diff(pp,axis=0),axis=1),lengths)
 return pp
# Render the actual printable board, not a separately randomized approximation.
import subprocess
subprocess.run(['pdftoppm','-singlefile','-r','108','-png',str(R/'output/pdf/canadarm-board-v3/Canadarm_Number_Board.pdf'),str(O/'Board_Render')],check=True)
board=Image.open(O/'Board_Render.png').convert('RGB').crop((81,213,837,918))
base=Image.new('RGB',(W,H),WHITE);base.paste(board,(X,Y))

def gauge(draw,point,reference,outgoing,active=False):
 col=ORANGE if active else INK;r=23
 ellipse(draw,point,r,fill='#f9fbfc',outline=col,width=3 if active else 2)
 for a in range(0,360,30):
  u=unit(reference+a);inside=r-5 if a%90==0 else r-3
  p=(point[0]+inside*u[0],point[1]-inside*u[1]);q=(point[0]+r*u[0],point[1]-r*u[1]);draw.line([p,q],fill=MUTE,width=1)
 u=unit(reference);text(draw,(point[0]+14*u[0],point[1]-14*u[1]),'0',font(8),MUTE,anchor='mm')
 u=unit(outgoing);draw.line([point,(point[0]+20*u[0],point[1]-20*u[1])],fill=col,width=3)
 ellipse(draw,point,3,fill=col,outline=col,width=1)

def frame(q,revealed,title,subtitle,active=None,turn=None,progress=0,reading=False,final=False):
 im=base.copy();dr=ImageDraw.Draw(im);text(dr,(35,17),'CANADARM / MOVEMENT SEQUENCE',bold(25))
 text(dr,(35,62),title,bold(21),GREEN if reading or final else ORANGE)
 text(dr,(35,99),subtitle,font(16),MUTE)
 if active == 2:
  text(dr,(35,139),'A and B stay fixed. Swing C to the reachable number.',font(14),MUTE)
 elif active is not None:
  text(dr,(35,139),'Only '+['A','B','C'][active]+' turns; other joint settings stay fixed.',font(14),MUTE)
  dr.rounded_rectangle((35,177,865,187),radius=4,fill='#edf0f2')
  if progress>0:dr.rounded_rectangle((35,177,35+830*progress,187),radius=4,fill=ORANGE)
 else:text(dr,(35,143),'Continue from each position. Read only at the checkpoints.',font(14),MUTE)
 pp=pose(q);qq=[xy(p) for p in pp];aa=np.cumsum(q)
 if reading or final:ellipse(dr,qq[-1],30,outline=GREEN,width=4)
 for p,z in zip(qq,qq[1:]):
  dr.line([p,z],fill=INK,width=30);ellipse(dr,p,15,fill=INK);ellipse(dr,z,15,fill=INK)
  dr.line([p,z],fill='#f9fbfc',width=25);ellipse(dr,p,12,fill='#f9fbfc',outline='#f9fbfc');ellipse(dr,z,12,fill='#f9fbfc',outline='#f9fbfc')
  dr.line([p,z],fill='#c5d2d9',width=2)
 for i,point in enumerate(qq[:2]):gauge(dr,point,0 if i==0 else aa[i-1],aa[i],i==active)
 for i in range(3):
  mid=(np.array(qq[i])+np.array(qq[i+1]))/2
  text(dr,(mid[0]+13,mid[1]-16),'ABC'[i],bold(13),INK,anchor='mm')
 hand=qq[-1];ellipse(dr,hand,15*S,fill=WHITE,outline=INK,width=2)
 mask=Image.new('L',(W,H),0);md=ImageDraw.Draw(mask);ellipse(md,hand,9*S,fill=255,outline=255,width=1)
 im.paste(base,(0,0),mask);dr=ImageDraw.Draw(im);ellipse(dr,hand,9*S,outline=INK,width=2)
 if active is not None:
  joint=qq[active];ellipse(dr,joint,31,outline=ORANGE,width=3)
  # A swept arc shows the relative change at the one currently moving pivot.
  if turn and progress>0 and active<2:
   start=aa[active]-turn*progress;vals=np.linspace(start,aa[active],max(2,int(abs(turn*progress)/3)))
   arc=[(joint[0]+36*math.cos(math.radians(a)),joint[1]-36*math.sin(math.radians(a))) for a in vals]
   dr.line(arc,fill=ORANGE,width=3)
 dr.rectangle((0,956,W,H),fill=WHITE)
 caption='Read the digit in the hand' if reading else ('Read in checkpoint order' if final else 'Finish the stage, then find its number')
 text(dr,(W/2,979),caption,font(16),GREEN if reading or final else MUTE,anchor='mm')
 for i in range(4):
  x=303+i*98;dr.rounded_rectangle((x-34,1006,x+34,1066),radius=8,fill='#eaf5f0' if i<revealed else '#f5f7f8',outline=GREEN if i<revealed else '#cbd7dd',width=2)
  text(dr,(x,1036),str(digits[i]) if i<revealed else '-',bold(32),GREEN if i<revealed else MUTE,anchor='mm')
 text(dr,(W/2,1094),'Matches printed board v3 / candidate digits / illustrative joint scales',font(11),MUTE,anchor='mm')
 return im

start=np.array([90.,-90.,230.])
assert np.allclose(pose(start)[-1],A['checkpoints'][0]['target_pt'])
first=frame(start,1,'START POSITION','First reading: 5',reading=True)
mid=start.copy();mid[0]-=30
swatch=Image.new('RGB',(W*2,H),WHITE);swatch.paste(first,(0,0));swatch.paste(frame(mid,1,'MOVEMENT 1 / 5','A: 60 degrees clockwise',0,-60,.5),(W,0))
palette=swatch.quantize(colors=128);frames=[];durations=[];events=[];holds=[]
def emit(im,ms,event=None):
 frames.append(im.quantize(palette=palette,dither=Image.Dither.NONE));durations.append(ms)
 if event:events.append({'frame':len(frames)-1,**event})
def animate(q,j,delta,title,subtitle,revealed,steps=30):
 old=q.copy()
 emit(frame(q,revealed,title,subtitle,j,delta,0),650)
 for step in range(1,steps+1):
  t=step/steps;smooth=t*t*t*(t*(t*6-15)+10);now=old.copy();now[j]+=delta*smooth
  assert np.allclose(np.delete(now,j),np.delete(old,j))
  assert np.allclose(pose(now)[:j+1],pose(old)[:j+1])
  emit(frame(now,revealed,title,subtitle,j,delta,smooth),50)
 q=old.copy();q[j]+=delta
 events.append({'type':'turn','joint':'ABC'[j],'degrees':float(delta),'instruction':subtitle})
 return q
emit(first,2400,{'type':'reading','stop':0,'digit':5});holds.append(first)
q=start.copy();n=0
for stop,commands in enumerate([[(0,-60)],[(0,30),(1,60)],[(0,90),(1,-30)]],1):
 for j,delta in commands:
  n+=1;direction='counterclockwise' if delta>0 else 'clockwise'
  q=animate(q,j,delta,f'MOVEMENT {n} / 5',f'{"ABC"[j]}: {abs(delta)} degrees {direction}',stop)
  emit(frame(q,stop,'HOLD POSITION','Continue from here; do not reset.'),450)
 expected=A['checkpoints'][stop]
 assert np.allclose(q[:2],expected['relative_angles_A_B'])
 desired=expected['free_C_absolute_angle']
 delta=(desired-sum(q)+180)%360-180
 q=animate(q,2,delta,'FIND THE NUMBER WITH C','Swing C - no angle setting needed.',stop,24)
 assert np.allclose(pose(q)[-1],expected['target_pt'])
 im=frame(q,stop+1,f'CHECKPOINT {stop}',f'Read digit {digits[stop]} in the hand.',reading=True)
 emit(im,2200,{'type':'reading','stop':stop,'digit':digits[stop]});holds.append(im)
emit(frame(q,4,'SEQUENCE COMPLETE','Start + three checkpoints = four digits.',final=True),3000)
gif=O/'Canadarm_Sequential_Movements.gif'
frames[0].save(gif,save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2,optimize=False)
with Image.open(gif) as check:
 assert check.size==(W,H) and check.info['loop']==0
 elapsed=0
 for i in range(check.n_frames):check.seek(i);elapsed+=check.info['duration']
 assert elapsed==sum(durations)
 encoded=check.n_frames
sheet=Image.new('RGB',(900,1120),WHITE)
for i,im in enumerate(holds):
 thumb=im.resize((450,560),Image.Resampling.LANCZOS);sheet.paste(thumb,((i%2)*450,(i//2)*560))
sheet.save(O/'Checkpoints_Review.png');holds[0].save(O/'Start_Preview.png')
(O/'animation-audit.json').write_text(json.dumps({'frames':encoded,'duration_ms':sum(durations),'motion_frame_ms':50,'easing':'quintic smootherstep','controlled_movements':5,'free_C_sweeps':3,'readings':4,'candidate_digits':'5938','events':events,'board_source':'AS-053 printable PDF rendered directly','one_joint_setting_at_a_time':True,'all_checkpoint_target_centres_match':True,'physical_test':'not performed'},indent=2),encoding='utf-8')
print('Verified GIF:',encoded,'frames;',elapsed/1000,'seconds;',round(gif.stat().st_size/1024),'KB')
