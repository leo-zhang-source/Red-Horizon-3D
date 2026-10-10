"""Prepare an instrumented, truncated source copy. Does not execute numeric geometry."""
from pathlib import Path
import json,hashlib,ast,difflib
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());dispatch=json.loads((R/'data/dispatch.json').read_text());original=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0354_shield_final_correction_v30/scripts/compile_mesh.py';s=original.read_text();assert hashlib.sha256(original.read_bytes()).hexdigest()=='211d349617884837d2912b0c542c453dc86206daf857595c95000a7480434666'
prefix=s.split('  # Single shared world-space height per graph vertex')[0]
prefix=prefix.replace("P=json.loads((R/'data/parameters.json').read_text())", "P=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0354_shield_final_correction_v30/data/parameters.json').read_text())")
# Additional preflight and pure diagnostic helpers, before the frozen outer algorithm.
helper=(R/'scripts/trace_helpers.txt').read_text();prefix=prefix.replace('allout={};summaries=[]',helper+'\nallout={};summaries=[]')
prefix=prefix.replace("  lines=[domain.boundary]", "  lines=[domain.boundary];line_metadata=[{'kind':'approved_root_outer','original':orig,'pre_union':domain.boundary}]")
prefix=prefix.replace("  for q in sources:\n   h=", "  for source_idx,q in enumerate(sources):\n   h=")
prefix=prefix.replace("   if not h.is_empty:lines.append(h.boundary)", "   if not h.is_empty:\n    lines.append(h.boundary);line_metadata.append({'kind':'source_piece_boundary','source_index':source_idx,'source':q['source'],'original':q['g'],'pre_union':h.boundary})")
prefix=prefix.replace("  for f in feet:\n   cc=", "  for foot_index,f in enumerate(feet):\n   cc=")
prefix=prefix.replace("    if not line.is_empty:lines.append(line)", "    if not line.is_empty:\n     lines.append(line);line_metadata.append({'kind':'extended_foot_edge','foot_index':foot_index,'original_edge':[a,b],'unrounded_extended_line':LineString([(a[0]-dx,a[1]-dy),(b[0]+dx,b[1]+dy)]).intersection(domain),'pre_union':line})")
prefix=prefix.replace("  for cell in cells:\n   cp=", "  for cell_index,cell in enumerate(cells):\n   cp=")
old="patches.append({'ring':dense,'triangles':tris,'source_index':si,'foot_code':fc,'bridge':ref['bridge'],'poly':cell})"
new="patches.append({'ring':dense,'triangles':tris,'source_index':si,'foot_code':fc,'bridge':ref['bridge'],'poly':cell,'trace_id':'root.cell.%04d'%cell_index,'trace_representative':[cp.x,cp.y],'trace_tree_hits':[int(i) for i in hits],'trace_covers':[int(i) for i in covers],'trace_branch':'covers_max_height' if covers else 'nearest','trace_raw_ring':ring})"
assert old in prefix;prefix=prefix.replace(old,new)
# Preserve the exact original consistency calculation and assertion, then stop at the known event.
stop='''  nodez={};maxheightspread=0.;maxfloat=0.
  for xy,indices in nodes.items():
   world=(xy[0]*G,xy[1]*G);zz=[field(sources[i]['plane'],world) for i in set(indices)];spread=max(zz)-min(zz);maxheightspread=max(maxheightspread,spread)
   try:
    assert spread<=P['position_tolerance_m'],(part['id'],'height interface',world,spread)
   except AssertionError:
    write_failed_trace(part,orig,domain,sources,feet,line_metadata,network,cells,patches,xy,indices,zz,spread)
    expected=(part['id']=='B26.root.1' and world==EXPECTED_XY and abs(spread-EXPECTED_SPREAD)<1e-12)
    if not expected:raise
    print('Recorded the expected original assertion and stopped. No node heights, model mesh, Blender or replacement algorithm executed.')
    raise SystemExit(0)
   value=float(np.float32((min(zz)+max(zz))*.5));nodez[xy]=value;maxfloat=max(maxfloat,max(abs(value-z) for z in zz));assert maxfloat<=P['position_tolerance_m']
  raise RuntimeError('Known failed root event was not reproduced; stop without advancing to any other part')
'''
text=prefix+stop;ast.parse(text);(R/'scripts/trace_failed_node.py').write_text(text);(R/'data/instrumentation_diff.txt').write_text(''.join(difflib.unified_diff(s.splitlines(True),text.splitlines(True),fromfile='frozen_B30_compile_mesh.py',tofile='B33_trace_failed_node.py')));(R/'data/inputs.json').write_text(json.dumps(dispatch['inputs']+[dispatch['contract']],indent=2));print(json.dumps({'script':'scripts/trace_failed_node.py','sha256':hashlib.sha256(text.encode()).hexdigest(),'numeric_algorithm_executed':False,'AST':'parsed'}))
