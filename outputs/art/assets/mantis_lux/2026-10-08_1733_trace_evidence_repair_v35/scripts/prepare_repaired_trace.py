"""Text/AST preparation only; never executes the numeric trace."""
from pathlib import Path
import hashlib,json,ast,difflib
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());old=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_1723_shield_domain_diagnosis_v33/scripts/trace_failed_node.py';assert hashlib.sha256(old.read_bytes()).hexdigest()=='d9c7b8cc1cefbac9922da05c370dabb659de66278fbf8725a819af274fdae290';s=old.read_text();before=s
old_desc="def describe(g):\n return {'geometry':mapping(g),'wkb_sha256':hashlib.sha256(g.wkb).hexdigest(),'area':g.area,'length':g.length,'bounds':list(g.bounds),'valid':g.is_valid}"
new_desc="""def describe(g):
 # Evidence representation only. Do not change or filter the mathematical inputs.
 if g is None:return {'representation_status':'missing_none','geometry':None,'reason':'pre_union boundary is None; no exact spatial ancestry can be inferred from this entry'}
 try:
  if g.is_empty:return {'representation_status':'empty','geometry':mapping(g),'wkb_sha256':hashlib.sha256(g.wkb).hexdigest(),'area':g.area,'length':g.length,'bounds':[],'valid':g.is_valid}
  return {'representation_status':'represented','geometry':mapping(g),'wkb_sha256':hashlib.sha256(g.wkb).hexdigest(),'area':g.area,'length':g.length,'bounds':list(g.bounds),'valid':g.is_valid}
 except (AttributeError,TypeError,ValueError,NotImplementedError) as error:
  return {'representation_status':'unsupported','geometry':None,'python_type':type(g).__name__,'error_type':type(error).__name__,'error':str(error),'reason':'Evidence serializer cannot represent this item; no spatial ancestry is claimed'}"""
assert old_desc in s;s=s.replace(old_desc,new_desc)
old_line="   line=m['pre_union'];distance=edge.distance(line)"
new_line="""   line=m['pre_union'];line_description=describe(line)
   if line_description['representation_status']!='represented':
    row={k:v for k,v in m.items() if k not in ['original','pre_union','unrounded_extended_line']}
    row.update(line_index=li,pre_union=line_description,exact_overlap_length=None,edge_length_not_within_1_5_grid_buffer=None,min_distance=None,original=describe(m['original']) if 'original' in m else m.get('original_edge'),provenance_status='unmatched_missing_empty_or_unsupported_metadata',limitation='Entry preserved in original lines/network; serializer skips spatial comparison only. Inclusion here does not establish ancestry of this edge.')
    if 'unrounded_extended_line' in m:row['unrounded_extended_line']=describe(m['unrounded_extended_line'])
    origins.append(row)
    continue
   distance=edge.distance(line)"""
assert old_line in s;s=s.replace(old_line,new_line)
s=s.replace("'cell_count':len(cells),'source_count':len(sources)","'unrepresented_line_metadata':[dict({k:v for k,v in m.items() if k not in ['original','pre_union','unrounded_extended_line']},line_index=i,pre_union=describe(m['pre_union']),original=describe(m['original']) if 'original' in m else m.get('original_edge')) for i,m in enumerate(line_metadata) if describe(m['pre_union'])['representation_status']!='represented'],'provenance_limitation':'Missing/empty/unsupported pre_union entries remain unchanged in the mathematical network. Their IDs and available original metadata are recorded, but exact edge ancestry is not inferred from absence or proximity.','cell_count':len(cells),'source_count':len(sources)")
s=s.replace('No node heights, model mesh, Blender or replacement algorithm executed.','Earlier numeric nodes were evaluated; no production mesh, Blender or replacement algorithm executed.')
# Verify the entire frozen computational body is identical except explanatory stdout.
a=before.split('allout={};summaries=[]',1)[1];b=s.split('allout={};summaries=[]',1)[1];assert a.replace('No node heights, model mesh, Blender or replacement algorithm executed.','Earlier numeric nodes were evaluated; no production mesh, Blender or replacement algorithm executed.')==b
ast.parse(s);p=R/'scripts/trace_failed_node.py';p.write_text(s);(R/'data/instrumentation_diff.txt').write_text(''.join(difflib.unified_diff(before.splitlines(True),s.splitlines(True),fromfile='frozen_B33_trace_failed_node.py',tofile='B35_trace_failed_node.py')));d=json.loads((R/'data/dispatch.json').read_text());(R/'data/inputs.json').write_text(json.dumps(d['inputs']+[d['contract']],indent=2));print(json.dumps({'script_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'numeric_computational_body_unchanged':True,'AST_parsed':True,'trace_executed':False}))
