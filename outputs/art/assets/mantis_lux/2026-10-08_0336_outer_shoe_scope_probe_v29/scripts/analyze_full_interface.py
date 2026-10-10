import json,hashlib,math
from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());R=Path(__file__).resolve().parent.parent
m=json.loads((R/'data/interface_metrics.json').read_text());a=json.loads((R/'data/actual_geometry.json').read_text());c=json.loads((R/'data/interface_map.json').read_text());shoe=a['B16.core.contact.outer.1']['evaluated'];ovs=m['brace_top_overlays']
def area(p):return abs(sum(p[i][0]*p[(i+1)%len(p)][1]-p[(i+1)%len(p)][0]*p[i][1] for i in range(len(p)))/2) if len(p)>=3 else 0
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def height(t,p):
 a,b,c=t['xyz'];d=cross(a,b,c);u=cross(p,b,c)/d;v=cross(a,p,c)/d;return u*a[2]+v*b[2]+(1-u-v)*c[2]
def cut(p,fun,threshold,above):
 out=[]
 for u,v in zip(p,p[1:]+p[:1]):
  a=fun(u)-threshold;b=fun(v)-threshold;ina=a>=0 if above else a<=0;inb=b>=0 if above else b<=0
  if ina!=inb:
   t=a/(a-b);out.append([u[i]+t*(v[i]-u[i]) for i in range(2)])
  if inb:out.append(v)
 return out
brace=a['B14.core.brace.0']['evaluated']['triangles'];tris=shoe['triangles'];regions=[]
for ov in ovs:
 up=tris[ov['shoe_triangle']];br=brace[ov['brace_triangle']];fn=lambda p:height(br,p)-height(up,p)
 for kind,t,above in [('gap_above02',.02,True),('penetration_below_minus02',-.02,False),('any_negative',0,False)]:
  poly=cut(ov['xy'],fn,t,above);ar=area(poly)
  if ar>1e-10:regions.append({'kind':kind,'shoe_triangle':up['id'],'brace_triangle':br['id'],'area':ar,'xy':poly,'gaps':[fn(p) for p in poly]})
# Recorded triangle face sets exhaust the actual mesh. Sidewall elements explicitly inherit bottom moves.
sets=c['triangle_ids'];allids=[i for v in sets.values() for i in v];top=set(c['vertex_ids']['upper']);low=set(c['vertex_ids']['lower']);wallfaces=c['polygon_ids']['vertical'];incident=[x for x in c['sidewall_mapping'] if x['lower_vertices']]
full_gap=[g for x in ovs for g in x['gap_at_vertices']];ar=sum(x['area'] for x in ovs)
res={'all_triangle_classification_exact':len(allids)==len(set(allids))==len(tris),'upper_vertex_ids':sorted(top),'lower_vertex_ids':sorted(low),'upper_polygon_ids':c['polygon_ids']['upper'],'lower_polygon_ids':c['polygon_ids']['lower'],'sidewall_polygon_ids':wallfaces,'upper_boundary_vertex_ids':sorted(set(v for e in c['upper_perimeter'] for v in e['v'])),'lower_boundary_vertex_ids':sorted(set(v for e in c['lower_perimeter'] for v in e['v'])),'sidewall_incident_to_bottom_triangle_ids':[x['triangle'] for x in incident],'sidewall_unclassified_vertices':sorted(set(v for x in c['sidewall_mapping'] for v in x['other_vertices'])),'shared_upper_lower_vertices':sorted(top&low),'top_area':m['top_projected_area'],'brace_overlay_sum_area':ar,'top_uncovered_area_if_no_overlay_overlap':m['top_projected_area']-ar,'all_overlay_gap_range':[min(full_gap),max(full_gap)],'contact_area':m['brace_contact_projected_union_area'],'gap_area_above02':sum(x['area'] for x in regions if x['kind']=='gap_above02'),'penetration_area_below_minus02':sum(x['area'] for x in regions if x['kind']=='penetration_below_minus02'),'negative_gap_area':sum(x['area'] for x in regions if x['kind']=='any_negative'),'regions':regions,'claim':'Entire top protected; only bounded subset is within .02 brace contact. No new appearance/contact acceptance. Gap sign defined brace underside minus shoe top.'}
# Reuse only pure numeric polygon helpers; never import or execute Blender.
import ast
module=ast.parse((R/'scripts/read_utils.py').read_text());wanted={'cross','area','ccw','clip','interval','merged_intervals','union_analysis'};env={'AREA_EPS':1e-8,'XY_EPS':1e-4};exec(compile(ast.Module(body=[n for n in module.body if isinstance(n,ast.FunctionDef) and n.name in wanted],type_ignores=[]),'numeric_polygon_helpers','exec'),env)
full_union=env['union_analysis']([x['xy'] for x in ovs]);upper_union=env['union_analysis']([t['xy'] for t in tris if t['role']=='upper']);lower_union=env['union_analysis']([t['xy'] for t in tris if t['role']=='lower'])
res['full_overlay_union_area']=full_union['union_area'];res['full_overlay_positive_overlap_pairs']=full_union['overlaps'];res['top_uncovered_area']=max(0,upper_union['union_area']-full_union['union_area']);res['upper_positive_overlap_pairs']=upper_union['overlaps'];res['lower_positive_overlap_pairs']=lower_union['overlaps'];res['upper_union_area']=upper_union['union_area'];res['lower_union_area']=lower_union['union_area']
assert not full_union['overlaps'] and not upper_union['overlaps'] and not lower_union['overlaps'];assert res['top_uncovered_area']<1e-6
(R/'data/full_interface_analysis.json').write_text(json.dumps(res,indent=2));print(json.dumps({k:v for k,v in res.items() if k not in ['regions'] and not isinstance(v,list)}));print('full_gap_range',res['all_overlay_gap_range']);print('vertex_ranges',min(low),max(low),min(top),max(top));print('polygon_ranges',[(k,min(c['polygon_ids'][k]),max(c['polygon_ids'][k]),len(c['polygon_ids'][k])) for k in sets])
