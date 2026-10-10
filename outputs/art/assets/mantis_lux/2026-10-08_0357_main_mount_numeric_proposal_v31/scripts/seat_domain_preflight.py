from pathlib import Path
import json,sys,math
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0201_main_seat_repair_v24/scripts'));import deck_math as M
P=json.loads((RUN/'data/proposed_parameters.json').read_text());planes=P['fixed_seat']['upper_planes'];out=[]
evalp=lambda pl,v:pl[0]*v[0]+pl[1]*v[1]+pl[2]
for source in P['fixed_seat']['load_domain']['cells']:
 floor=source['source_plane'].copy();floor[2]+=2
 values=list(planes.values())+[floor];cells=[source['polygon']]
 for i,a in enumerate(values):
  for b in values[i+1:]:
   line=[u-v for u,v in zip(a,b)];nextcells=[]
   for c in cells:
    vv=[evalp(line,v) for v in c]
    if min(vv)<-1e-7 and max(vv)>1e-7:nextcells.extend(q for sign in [1,-1] if(q:=M.cut(c,line,sign)))
    else:nextcells.append(c)
   cells=nextcells
 for c in cells:
  center=[sum(v[k] for v in c)/len(c) for k in [0,1]]
  key=min(planes,key=lambda k:evalp(planes[k],center));upper=planes[key]
  if evalp(floor,center)>evalp(upper,center):key='source_following_edge';upper=floor
  bottom=source['source_plane'].copy();bottom[2]+=.008
  out.append({'polygon':c,'source_triangle':source['source_triangle'],'bottom_plane':bottom,'top_plane':upper,'top_label':key,'area':M.area(c),'thickness_extrema':[min(evalp(upper,v)-evalp(bottom,v) for v in c),max(evalp(upper,v)-evalp(bottom,v) for v in c)]})
area=sum(c['area'] for c in out);assert abs(area-P['fixed_seat']['load_domain']['area_m2'])<.002
assert min(c['thickness_extrema'][0] for c in out)>0
# Complete lower-bearing plane gap is a construction specification, not Blender realization.
poly=lambda r:[[r*math.cos(i*math.tau/64),-736+r*math.sin(i*math.tau/64)] for i in range(64)]
foundation=poly(46);hole=poly(12);contacts=[]
for c in out:
 patch=M.clip(c['polygon'],foundation)
 if not patch:continue
 # outer convex patch minus concentric hole area; exact linear equality for all patch vertices
 inner=M.clip(patch,hole);a=M.area(patch)-(M.area(inner) if inner else 0)
 if a>1e-7:contacts.append({'area':a,'top_z_deviation':max(abs(evalp(c['top_plane'],p)-112) for p in patch),'source_triangle':c['source_triangle']})
contactarea=sum(c['area'] for c in contacts)
summary={'domain_area':area,'cells':len(out),'selected_source_triangles':sorted({tuple(c['source_triangle']) for c in out}),'thickness_range':[min(c['thickness_extrema'][0] for c in out),max(c['thickness_extrema'][1] for c in out)],'nominal_full_source_gap':.008,'source_max_min_used_everywhere':True,'top_labels':{n:sum(c['area'] for c in out if c['top_label']==n) for n in ['plateau','aft_ramp','right_chamfer','left_chamfer','source_following_edge']},'foundation_contact_area':contactarea,'foundation_expected_area':P['interfaces']['seat_foundation'],'foundation_max_height_deviation':max(c['top_z_deviation'] for c in contacts),'limitations':['analytical double precision arrangement, not float32 mesh conformity/closedness/self-intersection','many numerical subdivisions retain only five design surface types, not radial fan shaping']}
(RUN/'data/seat_exact_domains.json').write_text(json.dumps({'summary':summary,'cells':out,'contact_cells':contacts},indent=2));print(json.dumps(summary,indent=2));assert abs(contactarea-P['interfaces']['seat_foundation'])<.01 and summary['foundation_max_height_deviation']<1e-6
