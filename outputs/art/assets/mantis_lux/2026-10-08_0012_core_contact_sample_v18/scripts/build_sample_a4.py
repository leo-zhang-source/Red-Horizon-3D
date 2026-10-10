"""P01_CORE_CONTACT_SAMPLE. One two-sector foundation and brace, no propagation."""
import sys,time,resource
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent));from model_utils_a3_final import *
T=time.monotonic();I=json.loads((RUN/'data/inputs.json').read_text())
for ref in [I['baseline'],I['candidate']]:assert hashlib.sha256((ROOT/ref['path']).read_bytes()).hexdigest()==ref['sha256']
bpy.ops.wm.open_mainfile(filepath=str(ROOT/I['baseline']['path']))
shell={o.name:evaluated(o) for o in bpy.data.objects if o.name in ['hull.upper','hull.lower','ext.repair_skin.upper','ext.repair_skin.lower']};roof=upper_triangles(shell)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/I['candidate']['path']));original=snapshot();(RUN/'data/source_snapshot_a4.json').write_text(json.dumps(original,indent=2))
assert all(n in bpy.data.objects for n in I['module_ids']);assert list(bpy.data.objects['B14.core.root'].matrix_world.translation)[:2]==[0,-67.5]
brace0=bpy.data.objects['B14.core.brace.0'];oldv=evaluated(brace0)[0];assert min(p[1] for p in oldv)>40
C=bpy.data.collections.new('B18_CORE_CONTACT_SAMPLE');bpy.context.scene.collection.children.link(C)
# Only target meshes move into the isolated editable collection; all other R3 objects remain reference-only.
for n in I['module_ids']:
 o=bpy.data.objects[n]
 for c in list(o.users_collection):c.objects.unlink(o)
 C.objects.link(o)
purple=bpy.data.materials['B14.ceramic_violet'];dark=bpy.data.materials['B14.titanium'];bronze=bpy.data.materials['B14.muted_bronze'];new=[];contact=[]
for k in [5,6]:
 a0=math.tau*(k+.025)/24;a1=math.tau*(k+.975)/24
 cells=annular_cells(151,178,a0,a1)+annular_cells(178,193,a0,a1)
 def top(p):
  r=math.hypot(p.x,p.y+67.5)
  if r<=178:return 239+(234-239)*(r-151)/27
  return 234+(p.z+6-234)*(r-178)/15
 vs,fs=surface_solid(roof,cells,top);name='B14.core.base.%02d'%k;assign_mesh(name,vs,fs,purple);contact.append({'object':name,'kind':'base_underside','target':'complete_source_shell','selector':'all downward lower surface faces','gap_target':.005})
bpy.context.view_layer.update();bases={n:evaluated(bpy.data.objects[n]) for n in ['B14.core.base.05','B14.core.base.06']};base_roof=upper_triangles(bases)
# Contact shoes are split by the real two-sector base gap; no fictitious support in the seam.
for k in [5,6]:
 a0=math.tau*(k+.025)/24;a1=math.tau*(k+.975)/24
 cells=annular_cells(152,162,a0+.01,a1-.01)
 vs,fs=surface_solid(base_roof,cells,lambda p:239.0);name='B16.core.contact.carrier.%02d'%k;assign_mesh(name,vs,fs,dark,C);new.append(name);contact.append({'object':name,'kind':'shoe_underside','target':'sample_bases','gap_target':.005})
 # C-shaped backing leaves red outer band visible r164..165 and supports its top/bottom.
 profile=[(124,239.005),(164,239.005),(164,242.995),(149.8,242.995),(149.8,249.005),(164,249.005),(164,254.995),(124,254.995)]
 aa=a0+.008;bb=a1-.008;steps=8;vs=[(r*math.cos(aa+(bb-aa)*j/steps),-67.5+r*math.sin(aa+(bb-aa)*j/steps),z) for j in range(steps+1) for r,z in profile];n=len(profile);fs=[]
 for j in range(steps):
  for q in range(n):fs.append((j*n+q,j*n+(q+1)%n,(j+1)*n+(q+1)%n,(j+1)*n+q))
 fs+=[tuple(reversed(range(n))),tuple(range(steps*n,(steps+1)*n))];name='B16.core.band_backing.%02d'%k;assign_mesh(name,vs,fs,dark,C);new.append(name)
# Outer foot shoe footprint stays within original brace tangential width and r<=192.8.
foot_cells=[]
for side in [-1,1]:
 cell=[(side*1.4,114.0),(side*12.5,114.0),(side*12.5,125.5),(side*1.4,125.5)]
 # coordinates are world x/y: y117.5..124.5 => core-relative185..192; additional radial trim guarantees r<=192.8.
 def foot_top(p):
  fall=max(max(0,117.5-p.y)/3.5,max(0,p.y-124.5),max(0,abs(p.x)-11.5))
  fall=min(1,fall)
  seat=232.0-1.1*max(0,min(7,p.y-117.5))
  return seat*(1-fall)+(p.z+.8)*fall
 shoe_cells=[[(side*x0,y0),(side*x1,y0),(side*x1,y1),(side*x0,y1)] for x0,x1 in [(1.4,11.5),(11.5,12.5)] for y0,y1 in [(114,117.5),(117.5,124.5),(124.5,125.5)]]
 radial_bound=[(192.8*math.cos(math.tau*j/256),-67.5+192.8*math.sin(math.tau*j/256)) for j in range(256)]
 shoe_cells=[[(p.x,p.y) for p in clip([Vector((x,y,0)) for x,y in cell],radial_bound)] for cell in shoe_cells]
 shoe_cells=[cell for cell in shoe_cells if len(cell)>=3]
 vs,fs=surface_solid(base_roof,shoe_cells,foot_top);name='B16.core.contact.outer.'+str(side);assign_mesh(name,vs,fs,purple,C);new.append(name);contact.append({'object':name,'kind':'shoe_underside','target':'sample_bases','gap_target':.005})
# Radial-profile wide brace, clipped to original x/y footprint. Three explicit load patches.
profile=[(113,240.005,250),(121,240.005,251),(123.5,268.005,277),(124,268.005,278),(140,268.005,278),(158,268.005,278),(164.3,268.005,278),(176,244,258),(182,235,247),(185,232.005,244),(192,224.305,234.3),(196,224.305,230.3)]
# Use y stations rather than circular r on outer contact shoe for exact sloped seat; all inner/shoulder radius-safe.
vs=[]
for x in [-12.5,-11.5,-1.4,0,1.4,11.5,12.5]:
 for r,z0,z1 in profile:
  y=math.sqrt(r*r-x*x) if r<185 else r
  if y<112:y=112
  vs.extend([(x,-67.5+y,z0),(x,-67.5+y,z1)])
W=7;L=len(profile);fs=[]
idx=lambda w,j,h:(w*L+j)*2+h
for w in range(W-1):
 for j in range(L-1):
  fs.append((idx(w,j,0),idx(w,j+1,0),idx(w+1,j+1,0),idx(w+1,j,0)));fs.append((idx(w,j,1),idx(w+1,j,1),idx(w+1,j+1,1),idx(w,j+1,1)))
 for j in [0,L-1]:fs.append((idx(w,j,0),idx(w+1,j,0),idx(w+1,j,1),idx(w,j,1)))
for w in [0,W-1]:
 for j in range(L-1):fs.append((idx(w,j,0),idx(w,j,1),idx(w,j+1,1),idx(w,j+1,0)))
assign_mesh('B14.core.brace.0',vs,fs,bronze)
# Dark inset is clipped from the evaluated true brace top, so different tessellations cannot intersect.
bpy.context.view_layer.update();strap_top=upper_triangles({'B14.core.brace.0':evaluated(bpy.data.objects['B14.core.brace.0'])})
vs,fs=surface_solid(strap_top,[[(-5.5,54), (5.5,54), (5.5,124.5), (-5.5,124.5)]],lambda p:p.z+1.005)
assign_mesh('B14.core.brace.inset.0',vs,fs,dark)
contact.append({'object':'B14.core.brace.0','kind':'brace_load_patches','patches':[{'name':'inner','z':240.005,'radius':[113,121],'target':'B14.core.basin.05/06'},{'name':'shoulder','z':268.005,'radius':[124,164],'target':'B14.core.pressure.05/06'},{'name':'outer','z_equation':'232.005 - 1.1*(local_y-185)','local_y':[185,192],'local_x_absolute':[1.4,11.5],'target':'B16.core.contact.outer.-1/1'}],'free_spans':'all other underside faces, seam strip, and toe192..196 explicitly free; no global-contact claim'})
bpy.context.view_layer.update();manifest={'task':'P01_CORE_CONTACT_SAMPLE','input':I['candidate'],'owned_collection':C.name,'changed_allowed':I['module_ids'],'new_ids':new,'reference_only':'all objects outside owned_collection; do not append these during assembly','contact_declarations':contact,'emitter_interface_preserved':{'radius':[150,165],'z':[243,249]},'historical_visual_repairs':3,'new_method_attempt':4}
# Preserve zero-user materials in unused slots of an authorized target mesh; all original material attributes remain unchanged.
retained_materials=['ext | Violet edge','ext | Ceramic violet','ext | Titanium']
for n in retained_materials:bpy.data.objects['B14.core.base.05'].data.materials.append(bpy.data.materials[n])
manifest['retention_only_unused_material_slots']={'target':'B14.core.base.05','materials':retained_materials,'no_faces_assigned':True}
(RUN/'data/scene_manifest_a4.json').write_text(json.dumps(manifest,indent=2));bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(RUN/'workfiles/core_contact_a4.blend'))
(RUN/'data/build_metrics_a4.json').write_text(json.dumps({'seconds':time.monotonic()-T,'peak_rss_bytes_macos':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'new_objects':len(new),'total_objects':len(bpy.data.objects),'blend_sha256':hashlib.sha256((RUN/'workfiles/core_contact_a4.blend').read_bytes()).hexdigest()},indent=2));print('SAVED core_contact_a4.blend')
