import sys,math,json,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent));from scene_records import *
import bmesh
from mathutils import Matrix
from mathutils.geometry import tessellate_polygon
T=time.monotonic();bpy.context.view_layer.update()
for n in json.loads((RUN/'data/removal_targets.json').read_text()):
 if n in bpy.data.objects:bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
C=bpy.data.collections.new('B14_APPROVED_DESIGN_BLOCKOUT');bpy.context.scene.collection.children.link(C)
new=[]
def mesh(n,vs,fs,mat,module,parent=None):
 d=bpy.data.meshes.new(n);d.from_pydata(vs,[],fs);d.update();bm=bmesh.new();bm.from_mesh(d);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.002);bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=.0001);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(d);bm.free()
 o=bpy.data.objects.new('B14.'+n,d);C.objects.link(o);o['asset_id']=o.name;o['module']=module;new.append(o)
 if mat:d.materials.append(mat)
 if parent:o.parent=parent
 return o
def empty(n,loc=(0,0,0),parent=None):
 o=bpy.data.objects.new('B14.'+n,None);C.objects.link(o);o.location=loc;o['asset_id']=o.name;o['module']='interface';new.append(o)
 if parent:o.parent=parent
 return o
def material(n,c,metal=.6,rough=.34,emit=0):
 m=bpy.data.materials.new('B14.'+n);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;p.inputs['Emission Color'].default_value=(*c,1);p.inputs['Emission Strength'].default_value=emit;return m
purple=material('ceramic_violet',(.125,.068,.185));violet=material('edge_violet',(.205,.13,.28));dark=material('titanium',(.025,.033,.043),.8);bronze=material('muted_bronze',(.32,.23,.12),.7);red=material('coral',(.8,.035,.022),.4,.25,2);cyan=material('ion',(.015,.55,.8),.3,.2,3);glass=material('ruby_lens',(.19,.006,.012),.65,.17);bright=material('core_light',(1,.22,.09),.1,.2,4)
hull=bpy.data.objects['hull.upper'];lower=bpy.data.objects['hull.lower']
def surf(x,y):
 ok,p,n,ix=hull.ray_cast(Vector((x,y,2000)),Vector((0,0,-1)))
 if not ok:return None
 return p.z

def loft(n,rings,mat,module,parent=None,caps=True):
 N=len(rings[0]);vs=[p for r in rings for p in r];fs=[]
 for j in range(len(rings)-1):
  for i in range(N):fs.append((j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i))
 if caps:fs += [tuple(reversed(range(N))),tuple(range((len(rings)-1)*N,len(rings)*N))]
 return mesh(n,vs,fs,mat,module,parent)
def octring(w,h,y,z=0,x=0):
 return [(x+w*a/2,y,z+h*b/2) for a,b in [(-.64,-1),(.64,-1),(1,-.60),(1,.60),(.64,1),(-.64,1),(-1,.60),(-1,-.60)]]
def tube(n,w,h,y,depth,z,th,mat,module,parent=None,x=0):
 return loft(n,[octring(w,h,y,z,x),octring(w,h,y+depth,z,x),octring(w-2*th,h-2*th,y+depth,z,x),octring(w-2*th,h-2*th,y,z,x),octring(w,h,y,z,x)],mat,module,parent,False)
def disk(n,r,z,depth,mat,module,parent=None,N=48):
 return loft(n,[[(r*math.cos(a*math.tau/N),r*math.sin(a*math.tau/N),zz) for a in range(N)] for zz in [z,z+depth]],mat,module,parent)
def sector(n,rin,rout,z0,z1,a0,a1,mat,module,parent=None,steps=10):
 rings=[]
 for j in range(steps+1):
  a=a0+(a1-a0)*j/steps;rings.append([(r*math.cos(a),r*math.sin(a),z) for r,z in [(rin,z0),(rout,z0),(rout,z1),(rin,z1)]])
 return loft(n,rings,mat,module,parent,caps=abs(a1-a0-math.tau)>1e-5)
def beamshape(n,outline,width,mat,module,parent=None):
 # extrude x around a y/z outline
 return loft(n,[[(x,y,z) for y,z in outline] for x in [-width/2,width/2]],mat,module,parent)

# Intersect source roof triangles with each designed plate footprint. This preserves
# the source piecewise surface exactly rather than resampling across its creases.
hull.data.calc_loop_triangles()
roof_tris=[]
for tr in hull.data.loop_triangles:
 vv=[hull.matrix_world@hull.data.vertices[i].co for i in tr.vertices]
 normal=(vv[1]-vv[0]).cross(vv[2]-vv[0])
 center=(vv[0]+vv[1]+vv[2])/3
 actual=surf(center.x,center.y)
 if abs(normal.z)>1e-5 and actual is not None and abs(actual-center.z)<.05:roof_tris.append(vv)
def clip2(subject,clip):
 area=sum(clip[i].x*clip[(i+1)%3].y-clip[(i+1)%3].x*clip[i].y for i in range(3))
 if area<0:clip=clip[::-1]
 out=subject
 for i in range(3):
  a,b=clip[i],clip[(i+1)%3];inp=out;out=[]
  if not inp:break
  def f(p):return (b.x-a.x)*(p.y-a.y)-(b.y-a.y)*(p.x-a.x)
  prev=inp[-1];fp=f(prev)
  for cur in inp:
   fc=f(cur)
   if (fc>=-1e-6)!=(fp>=-1e-6):
    den=fp-fc
    if abs(den)>1e-12:out.append(prev+(cur-prev)*(fp/den))
   if fc>=-1e-6:out.append(cur)
   prev=cur;fp=fc
 return out

def plate(n,poly,mat,module='armor',height=3):
 planar=[Vector((x,y,0)) for x,y in poly];ct=tessellate_polygon([planar]);ct=[[planar[int(v)] if isinstance(v,(int,float)) else v for v in t] for t in ct]
 vs=[];fs=[]
 xmin=min(p[0] for p in poly);xmax=max(p[0] for p in poly);ymin=min(p[1] for p in poly);ymax=max(p[1] for p in poly)
 for rt in roof_tris:
  if max(v.x for v in rt)<xmin or min(v.x for v in rt)>xmax or max(v.y for v in rt)<ymin or min(v.y for v in rt)>ymax:continue
  for c in ct:
   clipped=clip2(rt,c)
   if len(clipped)<3:continue
   base=len(vs);vs.extend([(v.x,v.y,v.z+height) for v in clipped]);fs.append(tuple(range(base,len(vs))))
 o=mesh(n,vs,fs,mat,module)
 sol=o.modifiers.new('Plate thickness','SOLIDIFY');sol.thickness=2.6;sol.offset=-1
 bevel=o.modifiers.new('Edge softness','BEVEL');bevel.width=.6;bevel.segments=2
 o.modifiers.new('Panel normals','WEIGHTED_NORMAL')
 return o

# Armor: explicit long spear, curved shield and swept interlocking shoulder regions.
for s in [-1,1]:
 def P(n,p,mat=purple):return plate(n+str(s),[(s*x,y) for x,y in p],mat)
 P('spear.inner.',[(10,825),(38,610),(94,365),(76,158),(35,140),(25,425)])
 P('spear.outer.',[(51,600),(136,403),(232,218),(159,80),(102,171),(116,350)])
 P('spear.flank.',[(244,208),(365,70),(444,-36),(247,-6),(176,72)])
 # bowed shield panels arranged along wing sweep, with changing aspect/curvature
 P('shield.root.',[(256,-20),(464,-55),(590,-149),(461,-206),(238,-181)])
 P('shield.upper.',[(474,-48),(656,-140),(799,-263),(679,-267),(533,-204),(599,-151)],violet)
 P('shield.outer.',[(814,-278),(1003,-441),(1131,-591),(998,-544),(902,-409),(724,-300)])
 P('shield.tip.',[(1144,-604),(1251,-786),(1172,-756),(1038,-666),(991,-562)],violet)
 P('shield.lower.',[(686,-321),(886,-431),(972,-542),(884,-522),(723,-435),(585,-385)])
 P('shield.inner.',[(246,-215),(464,-238),(561,-340),(460,-438),(263,-371)])
 # P('shoulder.forward.',[(274,-390),(447,-453),(505,-558),(393,-601),(251,-505)],violet)
 # P('shoulder.rear.',[(238,-518),(371,-620),(341,-699),(252,-741),(175,-613)])
 P('shoulder.inner.',[(180,-322),(251,-385),(228,-506),(146,-573),(89,-401)])

# Continuous broad low spines - cross-section smoothly flows into shell.
for n,y0,y1,width in [('bow',150,817,75),('stern',-680,-290,96)]:
 rings=[]
 for j in range(25):
  t=j/24;y=y0+(y1-y0)*t;w=width*(math.sin(math.pi*t)**.45)+2
  row=[]
  for u in [-1,-.67,0,.67,1]:
   z=surf(w*u,y);row.append((w*u,y,(z if z is not None else 0)+.6+19*math.sin(math.pi*t)*(1-u*u)**1.5))
  rings.append(row)
 vs=[p for row in rings for p in row];fs=[]
 for j in range(24):
  for i in range(4):a=j*5+i;fs.append((a,a+1,a+6,a+5))
 o=mesh('spine.'+n,vs,fs,purple,'spine');sol=o.modifiers.new('Solid shell','SOLIDIFY');sol.thickness=2
 for p in o.data.polygons:p.use_smooth=True
 # narrow bronze inlay, not a frame
 vv=[]
 for j in range(25):
  p=rings[j][2];vv.extend([(p[0]-1.5,p[1],p[2]+.25),(p[0]+1.5,p[1],p[2]+.25)])
 inlay=mesh('spine.inlay.'+n,vv,[(2*j,2*j+1,2*j+3,2*j+2) for j in range(24)],bronze,'spine');inlay.modifiers.new('Inlay thickness','SOLIDIFY').thickness=.25

# Swept fins: long fusiform roots, narrow aft-swept blades and graduated height.
fin_params=[(104,485,182,38,45),(241,168,224,61,85),(758,-288,250,74,88),(989,-500,205,60,52)]
for s in [-1,1]:
 for k,(cx,cy,L,W,H) in enumerate(fin_params):
  rings=[]
  track=[(cy+L*.52-L*t,s*(cx+[.35,.65,.95,1.0][k]*(L*t-L*.52))) for t in [0,.5,1]]
  zs=[surf(x,y) or (surf(s*cx,cy) or 30) for y,x in track]
  def zl(t):return zs[0]*(2*t*t-3*t+1)+zs[1]*(4*t-4*t*t)+zs[2]*(2*t*t-t)
  correction=max((surf(s*(cx+[.35,.65,.95,1.0][k]*(L*t-L*.52)),cy+L*.52-L*t) or zl(t))-zl(t) for t in [j/16 for j in range(17)])+2
  for j in range(17):
   t=j/16;y=cy+L*.52-L*t;x=s*(cx+[.35,.65,.95,1.0][k]*(cy-y));w=max(.5,W*math.sin(math.pi*t)**.9);h=H*(t/.78)**1.5 if t<=.78 else H*((1-t)/.22)
   row=[]
   for u,hh in [(-1,0),(-.40,.26),(0,1),(.40,.26),(1,0)]:
    xx=x+s*w*u/2;zz=surf(xx,y)
    if zz is None:
     zz=surf(x,y) or (surf(s*cx,cy) or 30)
    centerz=zl(t)+correction
    row.append((xx,y,zz+.8 if hh==0 else centerz+3+h*hh))
   rings.append(row)
  vs=[p for row in rings for p in row];fs=[]
  for j in range(16):
   for i in range(4):a=j*5+i;fs.append((a,a+1,a+6,a+5))
  ob=mesh('fin.%s.%s'%(s,k),vs,fs,purple,'fin');sol=ob.modifiers.new('Blade thickness','SOLIDIFY');sol.thickness=1.5
  for p in ob.data.polygons:p.use_smooth=False
  ob.modifiers.new('Blade normals','WEIGHTED_NORMAL')

# Propulsion - flattened mouth under broad continuous surface-matched cowl.
for s in [-1,1]:
 cx=s*360;mod='propulsion';mount=empty('drive.root.'+str(s));mount['exhaust_direction']='-Y'
 # shoulder loft roof from sampled deck to flattened outlet, no hanging cylinder
 rings=[]
 for j in range(15):
  t=j/14;y=-452-347*t;w=148*(1-t)+100*t;row=[]
  for k in range(17):
   u=-1+2*k/16;x=cx+w*u;z0=surf(x,y)
   mouth=8+34*math.sqrt(max(0,1-u*u));skin=z0 if z0 is not None else mouth-5
   z=max(skin+.5,skin*(1-t**3)+mouth*t**3+13*math.sin(math.pi*t)*(1-u*u))
   row.append((x,y,z+2))
  rings.append(row)
 vs=[v for row in rings for v in row];fs=[]
 for j in range(14):
  for k in range(16):a=j*17+k;fs.append((a,a+1,a+18,a+17))
 o=mesh('drive.shoulder.'+str(s),vs,fs,purple,mod);so=o.modifiers.new('Shoulder skin','SOLIDIFY');so.thickness=4
 for p in o.data.polygons:p.use_smooth=True
 # thick octagonal D mouth, deep inset throat and stepped inner lining
 tube('drive.lip.'+str(s),174,55,-815,18,11,7,dark,mod,x=cx)
 tube('drive.edge.'+str(s),174,55,-816,3,11,2,violet,mod,x=cx)
 cavity=loft('drive.cavity.'+str(s),[octring(160,41,-815,11,cx),octring(145,32,-802,13,cx),octring(130,24,-791,17,cx)],dark,mod,caps=False);cavity.modifiers.new('Cavity wall','SOLIDIFY').thickness=1
 tube('drive.throat.'+str(s),128,23,-794,4,17,3,cyan,mod,x=cx)
 loft('drive.deep.'+str(s),[octring(123,17,-789,17,cx),octring(123,17,-786,17,cx)],dark,mod)
 # lower load-bearing swept wedge meets shell beneath and exit lower lip
 loft('drive.keel.'+str(s),[octring(155,9,-807,-19,cx),octring(175,15,-667,-14,cx),octring(160,15,-558,-20,cx)],purple,mod)

# Weapons share faceted longitudinal section grammar and short nested energy apertures.
def weapon(label,worldloc,scale,is_main,parent_name):
 mount=bpy.data.objects[parent_name]
 xx,yy,zz=worldloc
 samples=[surf(xx+scale*57*math.cos(i*math.tau/48),yy+scale*57*math.sin(i*math.tau/48)) for i in range(48)]
 zz=max([v for v in samples if v is not None]+[zz])+2
 root=empty(label+'.platform',(xx,yy,zz));root.parent=mount;root.matrix_parent_inverse=mount.matrix_world.inverted();root.scale=(scale,)*3
 rings=[]
 for level in [0,1]:
  row=[]
  for i in range(48):
   a=i*math.tau/48;r=60 if level==0 else 55;x=r*math.cos(a);y=r*math.sin(a);z=(surf(xx+x*scale,yy+y*scale) or zz)-zz+.1 if level==0 else 0
   row.append((x,y,z/scale))
  rings.append(row)
 loft(label+'.fitted_plinth',rings,purple,'weapon',root)
 disk(label+'.foundation',56,0,10,purple,'weapon',root);disk(label+'.bearing',48,10,7,dark,'weapon',root);sector(label+'.bearing_inlay',46,48,17,19,0,math.tau,bronze,'weapon',root,64)
 yaw=empty(label+'.yaw',(0,0,19),root);pitch=empty(label+'.pitch',(0,0,48),yaw)
 # wide U arms: side plates rise from the rotating base and cradle a cross-axis
 for s in [-1,1]:
  o=beamshape(label+'.yoke.'+str(s),[(-31,0),(28,0),(28,19),(14,57),(-11,69),(-30,60)],12,dark,'weapon',yaw);o.location.x=s*47
  o=beamshape(label+'.yoke_trim.'+str(s),[(-27,2),(23,2),(23,18),(8,53),(-8,59),(-21,53)],3,bronze,'weapon',yaw);o.location.x=s*54
  o=disk(label+'.trunnion.'+str(s),17,-5,10,bronze,'weapon',pitch,32);o.rotation_euler[1]=math.pi/2;o.location.x=s*48
  o=disk(label+'.axle_cap.'+str(s),12,-3,6,dark,'weapon',pitch,32);o.rotation_euler[1]=math.pi/2;o.location.x=s*55
 if is_main:
  loft(label+'.optical_hull',[octring(64,67,60),octring(84,82,34),octring(90,83,-19),octring(73,74,-54)],purple,'weapon',pitch)
  tube(label+'.rear_collar',82,80,36,11,0,6,dark,'weapon',pitch)
  tube(label+'.muzzle_armor',81,81,-72,18,0,9,violet,'weapon',pitch)
  tube(label+'.focus_bezel',69,69,-77,10,0,5,bronze,'weapon',pitch)
  tube(label+'.focus_outer',57,57,-77,19,0,5,dark,'weapon',pitch)
  tube(label+'.focus_red',47,47,-66,6,0,3,red,'weapon',pitch)
  loft(label+'.recessed_lens',[octring(36,36,-56),octring(36,36,-53)],glass,'weapon',pitch)
  tube(label+'.inner_optic',26,26,-57,3,0,2,red,'weapon',pitch)
  # top & side armor caps have slopes and separate changing volumes
  loft(label+'.dorsal_cap',[octring(52,10,43,40),octring(62,13,25,46),octring(59,10,-34,44)],violet,'weapon',pitch)
 else:
  loft(label+'.armored_body',[octring(71,48,48),octring(89,60,22),octring(83,56,-31),octring(66,48,-47)],purple,'weapon',pitch)
  for s in [-1,1]:
   x=s*22
   tube(label+'.sleeve.'+str(s),37,36,-57,40,0,6,dark,'weapon',pitch,x=x)
   tube(label+'.muzzle_guard.'+str(s),32,32,-70,17,0,5,violet,'weapon',pitch,x=x)
   tube(label+'.energy_rim.'+str(s),23,23,-73,4,0,3,bronze,'weapon',pitch,x=x)
   tube(label+'.energy.'+str(s),17,17,-70,5,0,2,red,'weapon',pitch,x=x)
   loft(label+'.optic.'+str(s),[octring(12,12,-62,0,x),octring(12,12,-60,0,x)],glass,'weapon',pitch)
  disk(label+'.top_lens',17,31,3,red,'weapon',pitch)
 yaw['axis']='local Z yaw';pitch['axis']='local X pitch';yaw['test_range_deg']='-25..25';pitch['test_range_deg']='0..20'
 return root
# Root mount protected; physical gimbal at the existing broad-end optical region.
weapon('laser',(0,-786,77),1.0,True,'laser.mount')
for k in range(2):
 loc=bpy.data.objects['weapon.%s.mount'%k].matrix_world.translation
 weapon('turret'+str(k),(loc.x,loc.y,loc.z+2),.86,False,'weapon.%s.mount'%k)

# Energy core: fitted low base; stepped inner basin; broken thick pressure armor; broad braces.
core=empty('core.root',(0,-67.5,0));N=24
for k in range(N):
 a0=math.tau*(k+.025)/N;a1=math.tau*(k+.975)/N
 # bevelled sloping base with actual hull samples along outer feet
 rings=[]
 for j in range(9):
  a=a0+(a1-a0)*j/8;x=193*math.cos(a);y=-67.5+193*math.sin(a);z=surf(x,y) or 205
  rings.append([(r*math.cos(a),r*math.sin(a),zz) for r,zz in [(192,z+.8),(193,z+6),(178,234),(153,239),(151,231),(179,z+1)]])
 loft('core.base.%02d'%k,rings,purple,'core',core)
 sector('core.emitter.%02d'%k,150,165,243,249,a0+.015,a1-.015,red,'core',core,6)
 sector('core.pressure.%02d'%k,124,164,255,268,a0+.008,a1-.008,dark if k%3==0 else violet,'core',core,6)
 sector('core.basin.%02d'%k,80,123,234,240,a0,a1,dark,'core',core,6)
 sector('core.innerlight.%02d'%k,93,98,241,244,a0,a1,red,'core',core,6)
# supports are broad straps across outer base to inner compression edge, spanning vertical levels
for k in range(8):
 a=math.tau*k/8;root=empty('core.brace.root.%s'%k,(0,0,0),core);root.rotation_euler.z=a
 outline=[(188,218),(196,226),(177,244),(171,272),(139,280),(112,264),(114,254),(138,267),(158,261),(165,236)]
 beamshape('core.brace.%s'%k,outline,25,bronze,'core',root)
 beamshape('core.brace.inset.%s'%k,[(181,229),(185,232),(169,249),(163,268),(145,272),(142,267),(158,261),(164,241)],11,dark,'core',root)
# shallow faceted ruby lens, much smaller than outer diameter
rings=[]
for r,z in [(0,279),(18,278),(40,273),(63,262),(77,248),(79,242)]:
 rings.append([(r*math.cos(a*math.tau/64),r*math.sin(a*math.tau/64),z) for a in range(64)])
lens=loft('core.shallow_lens',rings,glass,'core',core)
for p in lens.data.polygons:p.use_smooth=True
disk('core.bright_center',10,279,1.8,bright,'core',core,40)
sector('core.lens_constraint',78,87,242,248,0,math.tau,dark,'core',core,64)
sector('core.lens_red_boundary',75,78,247,250,0,math.tau,red,'core',core,64)
# subtle radial channels inside basin only, no weapon barrels
for k in range(12):
 a=k*math.tau/12;sector('core.channel.%s'%k,85,118,240.2,242,a-.017,a+.017,bronze,'core',core,2)

bpy.context.view_layer.update()
manifest=json.loads((RUN/'data/scene_manifest.json').read_text());manifest['new']=[{'name':o.name,'id':o['asset_id'],'module':o['module'],'parent':o.parent.name if o.parent else None} for o in new];(RUN/'data/scene_manifest.json').write_text(json.dumps(manifest,indent=2))
# candidate preserves original scene lighting, environment and existing cameras
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(RUN/'workfiles/candidate_r3.blend'))
(RUN/'data/build_stats_r3.json').write_text(json.dumps({'new_objects':len(new),'total_objects':len(bpy.data.objects),'elapsed_seconds':time.monotonic()-T},indent=2));print('BUILT',len(new),len(bpy.data.objects))
