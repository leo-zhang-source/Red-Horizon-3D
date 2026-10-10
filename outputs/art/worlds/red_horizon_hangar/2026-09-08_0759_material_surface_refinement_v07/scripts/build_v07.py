import bpy,bmesh,ast,json,math,hashlib,shutil
from pathlib import Path
from mathutils import Vector
B=Path(__file__).resolve().parents[1];A=json.loads((B/'data/source_audit.json').read_text());G=json.loads((B/'data/selection_review.json').read_text());S=Path(A['source']);D=Path(A['output'])
shutil.copy2(S,D);bpy.ops.wm.open_mainfile(filepath=str(D));bpy.context.view_layer.update()
R={'source':str(S),'output':str(D),'source_sha256':A['source_sha256'],'assignments':[],'smoothing':[],'bevels':[],'materials':{},'skipped':[]}
for k,c in {'armor':7,'armor_users':11,'dark':7,'round':52,'bevel':25,'rubber':10,'oil':6,'door':24,'rust_light':100,'rust_heavy':37}.items():
 assert len(G[k])==c,(k,len(G[k]),c)
 for n in G[k]:assert sorted(c.name for c in bpy.data.objects[n].users_collection)==sorted(A['objects'][n]['collections'])
assert all('Aircraft' in A['objects'][n]['collections'] and n.startswith('Aircraft_') for n in G['armor_users'])
def nd(m,t,label):n=m.node_tree.nodes.new(t);n.name=label;n.label=label;return n
def lk(m,a,b):m.node_tree.links.new(a,b)
def reset(m):
 m.node_tree.nodes.clear();bs=nd(m,'ShaderNodeBsdfPrincipled','Surface');out=nd(m,'ShaderNodeOutputMaterial','Output');lk(m,bs.outputs[0],out.inputs['Surface']);return bs
def clone(src,name):m=bpy.data.materials[src].copy();m.name=name;return m
def calc(m,op,a,b,label):
 n=nd(m,'ShaderNodeMath',label);n.operation=op
 for i,x in enumerate([a,b]):
  if isinstance(x,(int,float)):n.inputs[i].default_value=x
  else:lk(m,x,n.inputs[i])
 return n.outputs[0]
def ramp(m,f,a,b,label,ends=(0,1)):
 n=nd(m,'ShaderNodeValToRGB',label)
 for e,pos,c in zip(n.color_ramp.elements,ends,[a,b]):e.position=pos;e.color=(*c,1)
 lk(m,f,n.inputs[0]);return n.outputs[0]
def scalar(m,f,lo,hi,label):return ramp(m,f,(lo,)*3,(hi,)*3,label)
def noise(m,co,scale,label):
 n=nd(m,'ShaderNodeTexNoise',label);n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=2;lk(m,co,n.inputs['Vector']);return n.outputs['Fac']
def bump(m,bs,f,strength,distance):
 n=nd(m,'ShaderNodeBump','Fine relief only');n.inputs['Strength'].default_value=strength;n.inputs['Distance'].default_value=distance;lk(m,f,n.inputs['Height']);lk(m,n.outputs[0],bs.inputs['Normal'])
def finish(m,color,metal,rough,large,var,strength,distance,fine):
 bs=reset(m);tc=nd(m,'ShaderNodeTexCoord','Object coordinates / metres');co=tc.outputs['Object'];n=noise(m,co,large,'Metre-sized color variation');lk(m,ramp(m,n,tuple(x*(1-var) for x in color),tuple(x*(1+var) for x in color),'Restrained color limits'),bs.inputs['Base Color']);bs.inputs['Metallic'].default_value=metal
 f=noise(m,co,fine,'Independent small-scale surface');lk(m,scalar(m,f,*rough,'Roughness limits'),bs.inputs['Roughness']);bump(m,bs,f,strength,distance)
 R['materials'][m.name]={'base_color':color,'metallic':metal,'roughness_range':rough,'color_variation_fraction':var,'coordinate':'Object / local metres','color_noise_scale':large,'fine_noise_scale':fine,'bump_strength':strength,'bump_distance_m':distance};return bs,tc
def isolate(o):
 if o.data.users>1:o.data=o.data.copy()
def assign(name,mat,old=None):
 o=bpy.data.objects[name];isolate(o)
 for i,m in enumerate(o.data.materials):
  if old is None or m.name==old:R['assignments'].append({'object':name,'collections':[c.name for c in o.users_collection],'slot':i,'before':m.name,'after':mat.name});o.data.materials[i]=mat
finish(bpy.data.materials['Aircraft | main oxblood armor'],(.27,.065,.037),.65,(.50,.62),1.15,.11,.09,.010,18)
m=clone('Mechanisms | carbon black','Aircraft | dark engine gunmetal');finish(m,(.042,.052,.060),.72,(.44,.52),1.8,.07,.07,.004,25)
for n in G['dark']:assign(n,m)
# Smooth lateral surfaces only; preserve planar caps and 35-degree discontinuities.
for n in G['round']:
 o=bpy.data.objects[n];isolate(o);me=o.data;caps=[p for p in me.polygons if len(p.vertices)>4]
 if caps:axis=max(caps,key=lambda p:p.area).normal.copy()
 else:
  votes={}
  for p in me.polygons:
   nn=p.normal.copy()
   for val in nn:
    if abs(val)>1e-5:
     if val<0:nn=-nn
     break
   key=tuple(round(x,3) for x in nn);votes[key]=votes.get(key,0)+p.area
  axis=Vector(max(votes,key=votes.get))
 old=sum(p.use_smooth for p in me.polygons)
 for p in me.polygons:p.use_smooth=len(p.vertices)<=4 and abs(p.normal.dot(axis))<.85
 bm=bmesh.new();bm.from_mesh(me)
 for e in bm.edges:e.smooth=e.is_manifold and all(f.smooth for f in e.link_faces) and e.calc_face_angle()<math.radians(35)
 bm.to_mesh(me);bm.free();me.update();count=sum(p.use_smooth for p in me.polygons);assert 0<count<len(me.polygons),n
 R['smoothing'].append({'object':n,'before_smooth_faces':old,'after_smooth_faces':count,'total_faces':len(me.polygons),'axis':list(axis),'angle':35})
for n in G['bevel']:
 mods=[m for m in bpy.data.objects[n].modifiers if m.type=='BEVEL'];assert len(mods)==1
 m=mods[0];maximum=.018 if 'EngineBand' in n else (.020 if 'DorsalAccessPlate' in n else (.005 if 'WheelHub' in n else (.010 if 'WingServicePanel' in n else .008)))
 if m.width<=maximum+1e-6:R['skipped'].append(n+': v06 bevel already restrained; retained '+str(round(m.width,5))+' m');continue
 width=.012 if 'EngineBand' in n else (.003 if 'WheelHub' in n else .005)
 R['bevels'].append({'object':n,'before_width':m.width,'after_width':width,'segments':2});m.width=width;m.segments=2;m.limit_method='ANGLE';m.angle_limit=math.radians(30);m.use_clamp_overlap=True
assert {o.name for o in bpy.data.objects if hasattr(o.data,'materials') and 'Rubber | cracked tyre' in o.data.materials}==set(G['rubber'])
finish(bpy.data.materials['Rubber | cracked tyre'],(.018,.022,.024),.01,(.78,.94),5,.08,.10,.0018,80)
m=clone('Mechanisms | carbon black','Floor | dried hydraulic oil');bs=reset(m);tc=nd(m,'ShaderNodeTexCoord','Footprint mask and metre grain');sep=nd(m,'ShaderNodeSeparateXYZ','Normalized footprint');lk(m,tc.outputs['Generated'],sep.inputs[0]);x=calc(m,'SUBTRACT',sep.outputs['X'],.5,'Center X');y=calc(m,'SUBTRACT',sep.outputs['Y'],.5,'Center Y');rad=calc(m,'SQRT',calc(m,'ADD',calc(m,'MULTIPLY',x,x,'X squared'),calc(m,'MULTIPLY',y,y,'Y squared'),'Radius squared'),0,'Radius')
f=ramp(m,rad,(0,)*3,(1,)*3,'Wet centre dry edge',(.20,.51));no=noise(m,tc.outputs['Object'],16,'Weak residue breakup');rr=calc(m,'ADD',scalar(m,f,.38,.73,'Center edge roughness'),scalar(m,no,-.035,.035,'Weak roughness variation'),'Oil roughness');lk(m,rr,bs.inputs['Roughness']);lk(m,ramp(m,f,(.020,.014,.011),(.045,.032,.022),'Brown residue'),bs.inputs['Base Color']);bs.inputs['Metallic'].default_value=0
R['materials'][m.name]={'metallic':0,'center_color':[.020,.014,.011],'edge_color':[.045,.032,.022],'roughness_center':[.345,.415],'roughness_edge':[.695,.765],'mask':'footprint radius with restrained Object noise; no displacement'}
for n in G['oil']:assign(n,m)
m=clone('Armor | oxidised oxblood','Door | oxidised oxblood');finish(m,(.27,.065,.037),.60,(.56,.66),1,.07,.075,.008,16)
for n in G['door']:assign(n,m,'Armor | oxidised oxblood')
y='Markings | faded safety ochre';mp=clone(y,'Paint | safety ochre metal');finish(mp,(.70,.43,.095),.06,(.58,.72),1.4,.07,.07,.0025,25);fp=clone(y,'Markings | safety ochre floor');finish(fp,(.70,.43,.095),0,(.72,.88),1.4,.06,.05,.001,30)
for item in G['yellow']:
 if item['decision']!='retain':assign(item['name'],mp if item['decision']=='metal' else fp,y)
R['yellow_review']=G['yellow'];R['skipped']+=['Wheel chocks retain original material: ambiguous substrate; reviewed metal arms / safety pawls use metal paint.','No new radial segments: preserve v06 silhouette; inspect selectively smoothed existing 20–24 segment wheels/rims.','v06 centre exhaust cones are graphite, not the old rust discs; preserved that assignment.','No uniform paint chips added; existing leading edges and door LowerWearEdge retained.']
def rustmat(name,heavy):
 m=clone('Damage | rusted copper',name);bs=reset(m);tc=nd(m,'ShaderNodeTexCoord','Metre-scaled oxide grain')
 def att(name):n=nd(m,'ShaderNodeAttribute',name);n.attribute_name=name;return n.outputs['Fac']
 t=att('RH_RustLongitudinal');band=att('RH_RustBand');gain=att('RH_RustGain');end=calc(m,'MINIMUM',t,calc(m,'SUBTRACT',1,t,'Opposite end'),'Contact distance');f=calc(m,'MAXIMUM',calc(m,'SUBTRACT',1,calc(m,'DIVIDE',end,band,'Band distance'),'Contact falloff'),0,'Geometric source mask')
 ao=nd(m,'ShaderNodeAmbientOcclusion','Contact AO');ao.samples=8;ao.only_local=True;ao.inputs['Distance'].default_value=.15
 contact=calc(m,'ADD',.72,calc(m,'MULTIPLY',calc(m,'SUBTRACT',1,ao.outputs['AO'],'Cavity'),.18,'Restrained AO'),'Contact weight');no=noise(m,tc.outputs['Object'],24,'Secondary breakup only');f=calc(m,'MULTIPLY',calc(m,'MULTIPLY',calc(m,'MULTIPLY',f,scalar(m,no,.70,1,'Grain breakup'),'Location times grain'),contact,'Contact factor'),gain,'Area calibrated coverage')
 col=(.14,.125,.105) if heavy else (.16,.145,.12);lk(m,ramp(m,f,col,(.23,.085,.031),'Metal to oxide'),bs.inputs['Base Color']);lk(m,scalar(m,f,.80,.10,'Metallic metal oxide'),bs.inputs['Metallic']);lk(m,scalar(m,f,.43,.87,'Roughness metal oxide'),bs.inputs['Roughness']);bump(m,bs,calc(m,'MULTIPLY',no,f,'Only oxidized relief'),.10,.004 if heavy else .002)
 R['materials'][name]={'bare_metallic':.80,'oxide_metallic':.10,'bare_roughness':.43,'oxide_roughness':.87,'bare_color':col,'oxide_color':[.23,.085,.031],'bump_distance_m':.004 if heavy else .002,'mask':'area-calibrated physical joint/end bands, local AO, then secondary grain','estimated_coverage_target':.22 if heavy else .10};return m
light=rustmat('Damage | light contact oxidation',False);heavy=rustmat('Damage | localized fracture rust',True)
R['rust_coverage_estimates']=[]
for key,m in [('rust_light',light),('rust_heavy',heavy)]:
 for n in G[key]:
  o=bpy.data.objects[n];isolate(o);me=o.data;lo=[min(v.co[i] for v in me.vertices) for i in range(3)];hi=[max(v.co[i] for v in me.vertices) for i in range(3)];axis=max(range(3),key=lambda i:hi[i]-lo[i]);span=hi[axis]-lo[axis]
  at=me.attributes.new('RH_RustLongitudinal','FLOAT','POINT')
  for vert in me.vertices:at.data[vert.index].value=(vert.co[axis]-lo[axis])/span
  me.calc_loop_triangles();samples=[]
  for tri in me.loop_triangles:
   a,b,c=[me.vertices[i].co for i in tri.vertices];area=(b-a).cross(c-a).length/2;tv=[at.data[i].value for i in tri.vertices]
   for u,v in [(1/3,1/3),(.12,.12),(.76,.12),(.12,.76),(.45,.1),(.1,.45),(.45,.45)]:samples.append((tv[0]*u+tv[1]*v+tv[2]*(1-u-v),area/7))
  area=sum(w for t,w in samples)
  def coverage(band):return sum(max(0,1-min(t,1-t)/band)*w for t,w in samples)/area*.78*.85
  target=.22 if key=='rust_heavy' else .10;l,h=.005,.49
  for _ in range(22):
   mid=(l+h)/2
   if coverage(mid)<target:l=mid
   else:h=mid
  gain=min(1,target/max(coverage(h),1e-8))
  for aname,val in [('RH_RustBand',h),('RH_RustGain',gain)]:
   aa=me.attributes.new(aname,'FLOAT','POINT')
   for d in aa.data:d.value=val
  R['rust_coverage_estimates'].append({'object':n,'band':h,'gain':gain,'mean_coverage_estimate':coverage(h)*gain});assign(n,m,'Damage | rusted copper')
# Arrange editable shader graphs by dependency depth.
for name in R['materials']:
 m=bpy.data.materials[name];depth={n.name:0 for n in m.node_tree.nodes}
 for _ in range(20):
  for l in m.node_tree.links:depth[l.to_node.name]=max(depth[l.to_node.name],depth[l.from_node.name]+1)
 levels={}
 for n in m.node_tree.nodes:d=depth[n.name];n.location=(240*d,-240*levels.get(d,0));levels[d]=levels.get(d,0)+1
# Reuse read-only serialization definitions, without executing source-copy code.
T=ast.parse((B/'scripts/audit_v07.py').read_text())
for n in T.body:
 if isinstance(n,ast.FunctionDef) and n.name=='nodes':exec(compile(ast.Module(body=[n],type_ignores=[]),'audit','exec'))
R['actual_nodes']={n:nodes(bpy.data.materials[n]) for n in R['materials']};R['approved_armor_users']=G['armor_users'];R['selection_counts']={k:len(v) for k,v in G.items()}
assert hashlib.sha256(S.read_bytes()).hexdigest()==A['source_sha256'];(B/'data/material_changes_v07.json').write_text(json.dumps(R,indent=2,default=str));t=bpy.data.texts.new('material_surface_build_v07.py');t.write(Path(__file__).read_text());bpy.ops.wm.save_as_mainfile(filepath=str(D));print('BUILD_COMPLETE',len(R['assignments']),len(R['smoothing']),len(R['bevels']))
