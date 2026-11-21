"""One relative joint movement at a time, using eased 20 fps motion."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import json,math,random
from shapely.geometry import LineString,Point
R=Path(__file__).resolve().parents[1];O=R/'output/gif/canadarm-sequence-v2';O.mkdir(parents=True,exist_ok=True)
A=json.loads((R/'output/design/canadarm-sequence-v2/candidate-sequence.json').read_text())
F=R.parent/'EscapeBackpack/Fonts/IBM_Plex_Mono';font=lambda size:ImageFont.truetype(str(F/'IBMPlexMono-Regular.ttf'),size);bold=lambda size:ImageFont.truetype(str(F/'IBMPlexMono-Medium.ttf'),size)
INK='#263b4b';MUTE='#677b85';PALE='#e1e8ec';GREEN='#16765f';ORANGE='#c06b26';WHITE='#ffffff'
W,H=900,1120;S=1.5;X,Y=72,225
def xy(p):return (X+(p[0]-54)*S,Y+(650-p[1])*S)
def ellipse(d,p,r,fill=None,outline=INK,width=2):d.ellipse((p[0]-r,p[1]-r,p[0]+r,p[1]+r),fill=fill,outline=outline,width=width)
def text(d,p,s,f,color=INK,anchor='la'):d.text(p,s,font=f,fill=color,anchor=anchor)
def unit(deg):return np.array([math.cos(math.radians(deg)),math.sin(math.radians(deg))])
basept=np.array(A['start']['points_pt'][0]);lengths=np.array(A['lengths_pt']);digits=[5,9,3,8]
def pose(q):
 pp=[basept]
 for length,angle in zip(lengths,np.cumsum(q)):pp.append(pp[-1]+length*unit(angle))
 pp=np.array(pp);assert np.allclose(np.linalg.norm(np.diff(pp,axis=0),axis=1),lengths);assert np.allclose(pp[0],basept)
 return pp
targets=[(np.array(p['points_pt'][-1]),digit) for p,digit in zip(A['checkpoints'],digits)]
paths=[LineString(state['points_pt']) for state in A['checkpoints']]
rng=random.Random(26);decoys=[]
for _ in range(5000):
 p=np.array([rng.uniform(78,534),rng.uniform(200,615)])
 if np.linalg.norm(p-basept)<43:continue
 if any(np.linalg.norm(p-q)<49 for q,d in targets+decoys):continue
 if any(path.distance(Point(p))<20 for path in paths):continue
 decoys.append((p,rng.randrange(10)))
 if len(decoys)==24:break
base=Image.new('RGB',(W,H),WHITE);d=ImageDraw.Draw(base)
for x in range(54,559,28):d.line([xy((x,180)),xy((x,650))],fill=PALE,width=1)
for y in range(180,651,28):d.line([xy((54,y)),xy((558,y))],fill=PALE,width=1)
d.rectangle([xy((54,650)),xy((558,180))],outline='#c9d6dd',width=2)
for p,digit in targets+decoys:
 c=xy(p);ellipse(d,c,13*S,outline=MUTE,width=1);text(d,c,str(digit),bold(18),anchor='mm')
b=xy(basept);d.rectangle((b[0]-35,b[1]-18,b[0]+35,b[1]+49),fill=WHITE,outline=INK,width=2);text(d,(b[0],b[1]+33),'BASE',bold(12),anchor='mm')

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
 if active is not None:
  text(dr,(35,139),'Only '+['SHOULDER','ELBOW','WRIST'][active]+' turns; other joint settings stay fixed.',font(14),MUTE)
  dr.rounded_rectangle((35,177,865,187),radius=4,fill='#edf0f2')
  if progress>0:dr.rounded_rectangle((35,177,35+830*progress,187),radius=4,fill=ORANGE)
 else:text(dr,(35,143),'Continue from each position. Read only at the checkpoints.',font(14),MUTE)
 pp=pose(q);qq=[xy(p) for p in pp];aa=np.cumsum(q)
 if reading or final:ellipse(dr,qq[-1],30,outline=GREEN,width=4)
 for p,z in zip(qq,qq[1:]):
  dr.line([p,z],fill=INK,width=30);ellipse(dr,p,15,fill=INK);ellipse(dr,z,15,fill=INK)
  dr.line([p,z],fill='#f9fbfc',width=25);ellipse(dr,p,12,fill='#f9fbfc',outline='#f9fbfc');ellipse(dr,z,12,fill='#f9fbfc',outline='#f9fbfc')
  dr.line([p,z],fill='#c5d2d9',width=2)
 for i,point in enumerate(qq[:-1]):gauge(dr,point,0 if i==0 else aa[i-1],aa[i],i==active)
 hand=qq[-1];ellipse(dr,hand,15*S,fill=WHITE,outline=INK,width=2)
 mask=Image.new('L',(W,H),0);md=ImageDraw.Draw(mask);ellipse(md,hand,9*S,fill=255,outline=255,width=1)
 im.paste(base,(0,0),mask);dr=ImageDraw.Draw(im);ellipse(dr,hand,9*S,outline=INK,width=2)
 if active is not None:
  joint=qq[active];ellipse(dr,joint,31,outline=ORANGE,width=3)
  # A swept arc shows the relative change at the one currently moving pivot.
  if turn and progress>0:
   start=aa[active]-turn*progress;vals=np.linspace(start,aa[active],max(2,int(abs(turn*progress)/3)))
   arc=[(joint[0]+36*math.cos(math.radians(a)),joint[1]-36*math.sin(math.radians(a))) for a in vals]
   dr.line(arc,fill=ORANGE,width=3)
 dr.rectangle((0,956,W,H),fill=WHITE)
 caption='Read the digit in the hand' if reading else ('Read in checkpoint order' if final else 'No reading yet - finish this pair of movements')
 text(dr,(W/2,979),caption,font(16),GREEN if reading or final else MUTE,anchor='mm')
 for i in range(4):
  x=303+i*98;dr.rounded_rectangle((x-34,1006,x+34,1066),radius=8,fill='#eaf5f0' if i<revealed else '#f5f7f8',outline=GREEN if i<revealed else '#cbd7dd',width=2)
  text(dr,(x,1036),str(digits[i]) if i<revealed else '-',bold(32),GREEN if i<revealed else MUTE,anchor='mm')
 text(dr,(W/2,1094),'Revised board mockup / provisional digits / joint scales illustrative',font(11),MUTE,anchor='mm')
 return im

start=np.array(A['start']['relative_joint_angles_deg'],dtype=float)
# Collect a palette containing neutral, green and orange states before encoding.
midpoint=start.copy();midpoint[1]+=30
samples=[frame(start,1,'START POSITION','First reading: 5',reading=True),frame(midpoint,1,'MOVEMENT 1 / 6','ELBOW: 60 degrees counterclockwise',1,60,.5),frame(np.array(A['checkpoints'][-1]['relative_joint_angles_deg']),4,'SEQUENCE COMPLETE','Four readings, in order.',final=True)]
swatch=Image.new('RGB',(W*3,H),WHITE)
for i,im in enumerate(samples):swatch.paste(im,(i*W,0))
palette=swatch.quantize(colors=128);frames=[];durations=[];events=[];holds=[]
def emit(im,ms,event=None):
 frames.append(im.quantize(palette=palette,dither=Image.Dither.NONE));durations.append(ms)
 if event is not None:events.append({'frame':len(frames)-1,**event})
emit(samples[0],2600,{'type':'reading','checkpoint':0,'digit':5});holds.append(samples[0])
q=start.copy();number=0
for group_index,group in enumerate(A['command_groups']):
 for command_index,command in enumerate(group):
  number+=1;j=['shoulder','elbow','wrist'].index(command['joint']);delta=command['turn_degrees']*(1 if command['direction']=='counterclockwise' else -1)
  title='MOVEMENT '+str(number)+' / 6';subtitle=command['joint'].upper()+': '+str(command['turn_degrees'])+' degrees '+command['direction']
  emit(frame(q,group_index+1,title,subtitle,j,delta,0),700,{'type':'command','joint':command['joint'],'degrees':delta})
  old=q.copy()
  for step in range(1,31):
   t=step/30;smooth=t*t*t*(t*(t*6-15)+10)
   now=old.copy();now[j]+=delta*smooth
   assert np.allclose(np.delete(now,j),np.delete(old,j)),'More than one joint setting changed'
   if j>0:assert np.allclose(pose(now)[:j+1],pose(old)[:j+1]),'Upstream joint moved'
   emit(frame(now,group_index+1,title,subtitle,j,delta,smooth),50)
  q=old.copy();q[j]+=delta
  if command_index==0:
   emit(frame(q,group_index+1,'MOVEMENT '+str(number)+' COMPLETE','Hold this position. The next command follows.'),650)
  else:
   checkpoint=group_index+1
   assert np.allclose(pose(q),A['checkpoints'][checkpoint]['points_pt'])
   im=frame(q,checkpoint+1,'CHECKPOINT '+str(checkpoint),'Read digit '+str(digits[checkpoint])+' in the hand.',reading=True)
   emit(im,2200,{'type':'reading','checkpoint':checkpoint,'digit':digits[checkpoint]});holds.append(im)
emit(frame(q,4,'SEQUENCE COMPLETE','Start + three checkpoints = four digits.',final=True),3200,{'type':'complete'})
gif=O/'Canadarm_Sequential_Movements.gif';frames[0].save(gif,save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2,optimize=False)
with Image.open(gif) as check:
 assert check.size==(W,H) and check.info.get('loop')==0
 elapsed=0
 for i in range(check.n_frames):check.seek(i);elapsed+=check.info['duration']
 assert elapsed==sum(durations),(elapsed,sum(durations))
 encoded_frames=check.n_frames
sheet=Image.new('RGB',(900,1120),WHITE)
for i,im in enumerate(holds):
 thumb=im.copy();thumb.thumbnail((450,560));sheet.paste(thumb,((i%2)*450,(i//2)*560))
sheet.save(O/'Checkpoints_Review.png');holds[0].save(O/'Start_Preview.png');samples[1].save(O/'Joint_Scale_Preview.png')
(O/'animation-audit.json').write_text(json.dumps({'size_px':[W,H],'source_frames':len(frames),'encoded_frames':encoded_frames,'duration_ms':sum(durations),
 'motion_frame_ms':50,'easing':'quintic smootherstep','only_one_relative_joint_changes_at_a_time':True,'events':events,
 'relative_joint_source':'output/design/canadarm-sequence-v2/candidate-sequence.json','candidate_code':'5938',
 'revised_target_centres':[{'point_pt':p.tolist(),'digit':digit} for p,digit in targets],
 'decoys':[{'point_pt':p.tolist(),'digit':digit} for p,digit in decoys],
 'printed_board_updated':False,'joint_gauges':'schematic illustration, not verified cutting geometry','physical_test':'not performed'},indent=2),encoding='utf-8')
print('Verified GIF:',encoded_frames,'frames;',sum(durations)/1000,'seconds;',round(gif.stat().st_size/1024),'KB. Six separately eased turns; four exact readings.')
