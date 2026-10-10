"""P-directed static replay of existing first-extraction JSON; no Blender/geometry generation."""
from pathlib import Path
import json,hashlib,ast,copy,collections,sys
sys.dont_write_bytecode=True
from reference_identity import compare_reference
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
D=json.loads((RUN/'data/actual_geometry.json').read_text());old=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0357_main_mount_numeric_proposal_v31/data/full_actual_geometry.json';assert hashlib.sha256(old.read_bytes()).hexdigest()=='701acfb9aca85d98f97c46b30d1bf1853be7e849df6d4220de02133d6b81cf68';F=json.loads(old.read_text());dispatch=json.loads((RUN/'data/dispatch.json').read_text());M=json.loads((ROOT/dispatch['module_manifest']['path']).read_text());rows=[];controls=[]
for n,ref in F['restored'].items():
 assert n in D['restored'];actual=D['restored'][n];issues=compare_reference(actual,ref);rows.append({'id':n,'type':ref['type'],'actual_fields':sorted(actual),'reference_fields':sorted(ref),'issues':issues});assert not issues,(n,issues)
 for key in ['type','parent','matrix']+(['materials','vertices','triangles'] if ref['type']=='MESH' else []):
  broken=copy.deepcopy(actual);broken.pop(key);result=compare_reference(broken,ref);assert result,(n,key,'missing field not detected');controls.append({'id':n,'missing_field':key,'detected':result})
 if ref['type']=='EMPTY':
  broken=copy.deepcopy(actual);broken['vertices']=[[0,0,0]];result=compare_reference(broken,ref);assert result;controls.append({'id':n,'invalid_EMPTY_vertices_detected':result})
 for key in ['parent','matrix']:
  broken=copy.deepcopy(actual)
  if key=='parent':broken[key]='nonmatching.test.parent'
  else:broken[key][0][3]+=1
  result=compare_reference(broken,ref);assert result;controls.append({'id':n,'changed_field':key,'detected':result})
owned=set(M['roots']+M['support_geometry_ids']+M['body_rigid_only_ids']);assert set(D['candidate'])-owned==set(M['protected_non_target_ids']);assert set(D['candidate'])==set(D['source']);assert not(set(F['restored'])&set(D['candidate']));ext={n:o for n,o in D['candidate'].items() if n not in owned and o['type']=='MESH'};ext.update({n:D['restored'][n] for n,o in F['restored'].items() if o['type']=='MESH'});assert len(ext)==1857 and sum(len(v['triangles']) for v in ext.values())==96573
s=(RUN/'scripts/extract_check_r3.py').read_text();tree=ast.parse(s);paths=sorted({n.value for n in ast.walk(tree) if isinstance(n,ast.Constant) and isinstance(n.value,str) and n.value.startswith('data/')});expected=sorted('data/'+n+'_r3.json' for n in ['actual_geometry','actual_pose_matrices','reopened_snapshot','support_topology','reopen_check']);outputs=[p for p in paths if p.endswith('_r3.json')];assert outputs==expected;assert all(not (RUN/p).exists() for p in outputs)
for p in ['scripts/extract_check.py','scripts/extract_check_r2.py','data/registration_extract.json','data/registration_extract_r2.json']:assert (RUN/p).exists()
assert "bpy.ops.wm.save" not in s;assert 'compare_reference(orig[n],frozen[n])' in s;assert 'list(eo.matrix_world@v.co)' in s
source_types=dict(collections.Counter(d['type'] for d in D['candidate'].values()));schemas={typ:sorted({tuple(sorted(v)) for v in D['candidate'].values() if v['type']==typ}) for typ in source_types};report={'status':'static_schema_identity_replay_pass_only','reference_rows':rows,'type_counts':dict(collections.Counter(r['type'] for r in rows)),'missing_and_invalid_controls':controls,'protected_non_target_count':len(M['protected_non_target_ids']),'all_current_types':source_types,'current_schemas':schemas,'external_actual_meshes':len(ext),'external_actual_triangles':sum(len(v['triangles']) for v in ext.values()),'independent_new_output_paths':outputs,'old_R2_outputs_exist':any((RUN/('data/'+n+'_r2.json')).exists() for n in ['actual_geometry','actual_pose_matrices','reopened_snapshot','support_topology','reopen_check']),'limits':['Uses first extraction data already on disk; does not rerun Blender or approve corrected actual extraction','No collision/sweep/interface calculation or model modification','Current candidate full1938 objects and exact22 references retained, no ROI']};(RUN/'data/static_schema_replay.json').write_text(json.dumps(report,indent=2));print('PASS refs',len(rows),report['type_counts'],'controls',len(controls),'protected',len(M['protected_non_target_ids']),'external',len(ext),report['external_actual_triangles'],'outputs',outputs)
