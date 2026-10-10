import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
B=Path(__file__).resolve().parents[1];data=json.loads((B/'data/blender_pose_reference.json').read_text())['Robot_Maintenance_Full_OneShot']['1'];im=Image.new('RGB',(1400,950),'#111923');d=ImageDraw.Draw(im)
font='/System/Library/Fonts/Supplemental/Arial.ttf'
def f(n):return ImageFont.truetype(font,n)
def text(p,s,size=23,fill='#c7d3de'):d.text(p,s,font=f(size),fill=fill)
def xy(n):
 x,y,z=data[n]['position'];return (70+(x-4.8)*230,810-z*145)
text((55,32),'RIG_RobotArm  /  FOLDED REST POSE',34,'#f3f7fa');text((55,82),'32 bones  |  92 rigid parts  |  3 hoses, 6 bones each  |  24 fps',23)
for i in range(9):
 z=i*.5;y=810-z*145;d.line((55,y,840,y),fill='#263544',width=1);text((15,y-10),str(z),17)
text((55,844),'Side projection: X / Z in metres',21);text((55,877),'Root bone: world origin, identity rotation and scale.',21)
chain=['BaseYaw','BasePitch','Shoulder','Elbow','Wrist','ToolRoll']
for a,b in zip(chain,chain[1:]):d.line((xy(a),xy(b)),fill='#dca751',width=9)
for jaw in ['Jaw_L','Jaw_R']:d.line((xy('ToolRoll'),xy(jaw)),fill='#dca751',width=4)
for i in range(3):
 pts=[xy(f'HOSE_{i}_{k}') for k in range(6)];d.line(pts,fill='#65bfc4',width=4)
 for x,y in pts:d.ellipse((x-4,y-4,x+4,y+4),fill='#65bfc4')
for key in ['Shoulder','Elbow']:
 a,b=xy(f'HYD_{key}_Barrel'),xy(f'HYD_{key}_Rod');d.line((a,b),fill='#759ee6',width=7)
 for x,y in [a,b]:d.ellipse((x-7,y-7,x+7,y+7),fill='#759ee6')
for idx,n in enumerate(chain):
 x,y=xy(n);d.ellipse((x-9,y-9,x+9,y+9),fill='#e8b85e',outline='#fff4d2',width=2)
 offset={'BaseYaw':(30,24),'BasePitch':(28,-20),'Shoulder':(20,-40),'Elbow':(-20,-45),'Wrist':(-88,12),'ToolRoll':(-130,25)}[n];text((x+offset[0],y+offset[1]),n,20,'#f2d29d')
x,y=xy('SOCKET_FX_EngineContact');d.ellipse((x-8,y-8,x+8,y+8),fill='#ef847a');d.line((x,y,x-35,y+75),fill='#ef847a',width=2);text((x-190,y+78),'FX contact socket',20,'#efa29a')
text((900,165),'BONE GROUPS',26,'#f3f7fa')
items=[('Core rigid FK',9,'#e8b85e'),('Hydraulic barrel / rod',4,'#759ee6'),('Flexible hose controls',18,'#65bfc4'),('Engine contact socket',1,'#ef847a')]
for i,(name,count,color) in enumerate(items):
 y=225+i*64;d.rectangle((900,y,916,y+16),fill=color);text((930,y-5),name,22);text((1300,y-5),str(count),23,color)
text((900,550),'REST ANGLES',26,'#f3f7fa')
for i,s in enumerate(['BasePitch     +40 deg','Shoulder       -20 deg','Elbow             -30 deg','Wrist              -70 deg']):text((900,605+i*40),s,23)
text((900,824),'Positions read from baked Blender data.',19);text((900,854),'Author meshes and curves remain editable.',19)
im.save(B/'renders/preview/rig_bones_v09.png')
