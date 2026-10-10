"""Static source binding and hand-authored EP1.1 reference maps; no imports from production."""
from pathlib import Path
import ast,json,hashlib
B=Path(__file__).resolve().parents[1]
ROOT=next(p for p in B.parents if (p/'AGENTS.md').is_file())
OLD=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_2118_bridge_coherent_numeric_v48/workfiles/registration_r2/scripts'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(n,v):
 p=B/'data'/n;assert not p.exists();p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
dispatch=json.loads((B/'data/dispatch.json').read_text());refs=dispatch['inputs']+[dispatch['contract']]
for r in refs:assert sha(ROOT/r['path'])==r['sha256'],r['path']
sites=[];sources=[];calls=[];stages=None
for path in sorted(OLD.glob('*.py')):
 text=path.read_text();tree=ast.parse(text);sources.append(dict(path=str(path.relative_to(ROOT)),sha256=sha(path)))
 parents={child:node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
 for node in ast.walk(tree):
  if isinstance(node,ast.Assign) and path.name=='worker.py' and any(isinstance(t,ast.Name) and t.id=='STAGES' for t in node.targets):stages=ast.literal_eval(node.value)
  if not isinstance(node,ast.Call):continue
  if isinstance(node.func,ast.Attribute) and node.func.attr=='emit':
   assert isinstance(node.args[0],ast.Constant)
   cursor=node
   while cursor in parents and not isinstance(cursor,(ast.FunctionDef,ast.AsyncFunctionDef)):cursor=parents[cursor]
   sites.append(dict(table=node.args[0].value,site=path.name+':'+str(node.lineno),function=cursor.name,
     script_sha256=sha(path),expression=ast.get_source_segment(text,node)))
  if isinstance(node.func,ast.Name) and node.func.id=='pair_tree':
   calls.append(dict(site=path.name+':'+str(node.lineno),script_sha256=sha(path),expression=ast.get_source_segment(text,node)))
assert len(sites)==79 and len({s['table'] for s in sites})==66 and len(calls)==6 and len(stages)==29
save('static_audit.json',dict(fixed_refs=refs,verified_fixed_refs=len(refs),source_refs=sources,
 direct_emit_sites=sites,pair_tree_calls=calls,required_stages=stages,production_numeric=0))

# Syntax: JSON pointer glob = namespace : shape. Shapes are closed in REFERENCES.md.
# '+' means ordered nonempty list; '*' means ordered possibly empty list. Inline
# composite selector rules below preserve source records and polymorphic references.
M={
'K_pair_coverage':'/left=FACE_INDEX:+;/right=FACE_INDEX:+;/children=TREE_PATH:two_optional',
'K_source_pair_coverage':'/left=FACE_INDEX:+;/right=SOURCE_INDEX:+;/children=TREE_PATH:two_optional',
'Q_boundary_strata':'/old_closed_owners=BRIDGE_SURFACE:*;/boundary_source=Q_BOUNDARY_EDGE:one',
'arrangement_steps':'/constraint_id=QUALIFICATION_BOUNDARY:one',
'atlas_cells':'/part_id=PART:one;/references=TARGET:+;/highest_ids=SOURCE:+;/foot_id=FOOT:nullable;/candidate_region=K_REGION:nullable',
'atlas_domain_partition':'/cell_ids=ATLAS_CELL:*;/boundary_constraint_ids=QUALIFICATION_BOUNDARY:*',
'attachment_mappings':'/attachment_id=ATTACHMENT:one;/attachment_triangle_id=VIRTUAL_FACE:one;/attachment_topology_id=FOOT_TOPOLOGY:one;/exterior_face_id=FACE:must_null;/reference_ids=TARGET:+',
'attachment_topology':'/foot_id=FOOT:one;/attachment_ids=ATTACHMENT:*;/foot_wall_faces=FACE:*;/exterior_face_ids_for_internal_area=FACE:empty',
'attachment_triangles':'/foot_id=FOOT:one;/boundary_vertex_ids=VERTEX_INDEX:three;/exterior_face_id=FACE:must_null',
'boundary_highest':'/cell_id=ATLAS_CELL:one;/highest_ids=SOURCE:+;/all_covering_heights/*/1=SOURCE:one',
'bridge_correspondence':'/original_surface_id=BRIDGE_SURFACE:one;/reference_ids=TARGET:two;/mapping_ids=MAPPING:*;/component_id=PART:one',
'bridge_plane_audit':'/surface=BRIDGE_SURFACE:one',
'bridge_plate_original_interface_errors':'/original_reference_id=TARGET:one',
'bridge_side_correspondence':'/original_side_segment=INPUT_SIDE_RECORD:inline;/ordered_edge_segments/*/2=VERTEX_INDEX:one;/ordered_edge_segments/*/3=VERTEX_INDEX:one',
'completion_target':'/patch_id=PATCH:one;/derived_from/P=CHART:one;/derived_from/h_patch=PATCH:one;/derived_from/original_owner_ids=BRIDGE_SURFACE:+',
'contact_regions':'/face_id=FACE:one;/source_id=SOURCE:one',
'containment':'/point_component=COMPONENT_INDEX:one;/against_component=COMPONENT_INDEX:one;/crossings/*/face=FACE_INDEX:one',
'declared_sources':'/part_id=PART:one;/source=INPUT_SOURCE_SELECTOR:inline;/derived_ids=TARGET:two',
'ear_collinear_removal':'/atom=EAR_ATOM:one;/occurrence/key=EAR_OCCURRENCE:tuple5',
'ear_hole_connections':'/atom=EAR_ATOM:one;/hole=EAR_RING:one;/selected_key/2=EAR_OCCURRENCE:tuple5;/selected_key/3=EAR_OCCURRENCE:tuple5;/candidate_keys/*/2=EAR_OCCURRENCE:tuple5;/candidate_keys/*/3=EAR_OCCURRENCE:tuple5',
'edge_classification_v2':'/part_id=PART:optional;/left/cell=ATLAS_CELL:optional;/right/cell=ATLAS_CELL:optional;/left/references=TARGET:optional_list;/right/references=TARGET:optional_list;/sources=PARAMETER_SEGMENT:optional_list;/left_reference_ids=BRIDGE_SURFACE:optional_list;/right_reference_ids=BRIDGE_SURFACE:optional_list;/original_one_sided/*/left_id=BRIDGE_SURFACE:one;/original_one_sided/*/right_id=BRIDGE_SURFACE:one;/role=PHYSICAL_LAYER:one;/actual_edge_ids=VERTEX_INDEX:two_optional;/actual_chain/*/2=VERTEX_INDEX:one;/actual_chain/*/3=VERTEX_INDEX:one;/K_one_sided/*/face=FACE:one;/actual_finite_edge_ids=VERTEX_INDEX:two_optional;/actual_finite_chain/*/2=VERTEX_INDEX:one;/actual_finite_chain/*/3=VERTEX_INDEX:one;/K_fields/*/face_id=FACE:one;/G_fields/*/patch_id=PATCH:one;/shared_storage_ids=VERTEX_INDEX:two_optional;/actual_face_ids=FACE:optional_list;/original_protected_identity=ORIGINAL_EDGE:must_null_optional',
'edge_maps':'/sides/*/0=FACE:one;/sides/*/1=VERTEX_INDEX:one;/sides/*/2=VERTEX_INDEX:one;/shared_storage_ids=VERTEX_INDEX:two',
'error_bounds':'/mapping_id=ERROR_DOMAIN:one;/reference_id=ERROR_REFERENCE:one',
'expected_M':'/parts/*/id=PART:one;/parts/*/feet=FOOT:*;/bridge/part_id=PART:one;/bridge/original_surfaces=BRIDGE_SURFACE:+;/bridge/side_segments/@key=SIDE_ENUM:key;/derived_from=INPUT_TOPOLOGY_BINDINGS:inline',
'expected_plate_interfaces':'/part_id=PART:one;/left/cell=ATLAS_CELL:one;/right/cell=ATLAS_CELL:one;/left/references=TARGET:+;/right/references=TARGET:+',
'exterior_band_actual_support':'/stage=STORAGE_STAGE:one',
'finite_faces':'/role=FACE_ROLE:one;/part_id=PART:one;/references=TARGET:+;/vertex_ids=VERTEX_INDEX:three',
'finite_vertices':'/key/0=PART:one;/key/1=VERTEX_LAYER:one;/ideal_selected_reference=NOMINATION_TARGET:one;/all_nomination_references=TARGET:+;/parent=MODEL_PARENT:must_null',
'fixed_K_region_definition':'/patch_regions/@key=PATCH_DECIMAL_KEY:key;/patch_regions/*=K_REGION:one',
'geometry_error':'/role_id=ROLE_MAPPING:one',
'h_ear_sequence':'/atom=EAR_ATOM:one;/selected_key/3=EAR_OCCURRENCE:tuple5;/selected_key/4=EAR_OCCURRENCE:tuple5;/selected_key/5=EAR_OCCURRENCE:tuple5;/valid_keys/*/3=EAR_OCCURRENCE:tuple5;/valid_keys/*/4=EAR_OCCURRENCE:tuple5;/valid_keys/*/5=EAR_OCCURRENCE:tuple5;/rejections/*/key/3=EAR_OCCURRENCE:tuple5;/rejections/*/key/4=EAR_OCCURRENCE:tuple5;/rejections/*/key/5=EAR_OCCURRENCE:tuple5',
'halfedges':'/edge=VERTEX_INDEX:two;/incident/*/0=VERTEX_INDEX:one;/incident/*/1=VERTEX_INDEX:one;/incident/*/2=FACE_INDEX:one',
'highest_splits':'/left=SOURCE:one;/right=SOURCE:one',
'independent_Q_certificate':'/id=COMPLETION:one',
'independent_h_partition_pairs':'/left=PATCH:+;/right=PATCH:+;/children=TREE_PATH:two_optional',
'independent_original_edge_semantics':'/id=ORIGINAL_EDGE:one;/left=BRIDGE_SURFACE:*;/right=BRIDGE_SURFACE:*',
'internal_attachments':'/foot_id=FOOT:one;/part_id=PART:one;/reference_ids=TARGET:+;/source_id=SOURCE:one;/attachment_topology_id=FOOT_TOPOLOGY:one;/exterior_face_id=FACE:must_null',
'internal_shell_intersection_subset':'/internal_id=INTERNAL_FACE:one;/face_id=FACE:one;/intervals/*/2=ALLOWED_SEGMENT_INDEX:one;/union_trace/*/2=ALLOWED_SEGMENT_INDEX:one',
'mappings':'/atlas_cell_id=ATLAS_CELL:one;/face_id=FACE:one;/reference_ids=TARGET:+',
'minimum_distance_pairs':'/foot_id=FOOT:one;/face_id=FACE:one;/source_id=SOURCE:one',
'original_edge_classification':'/sources=PARAMETER_SEGMENT:+;/left_reference_ids=BRIDGE_SURFACE:*;/right_reference_ids=BRIDGE_SURFACE:*;/original_one_sided/*/left_id=BRIDGE_SURFACE:one;/original_one_sided/*/right_id=BRIDGE_SURFACE:one',
'original_sources':'/object_id=SOURCE_OBJECT:one;/triangle_index=INPUT_TRIANGLE_INDEX:one;/polygon_index=INPUT_POLYGON_INDEX:one;/vertex_indices=INPUT_VERTEX_INDEX:three',
'parameter_chart':'/id=CHART:one',
'parameter_segment_pair_coverage':'/left=PARAMETER_SEGMENT_INDEX:+;/right=PARAMETER_SEGMENT_INDEX:+;/children=TREE_PATH:two_optional;/evidence/source_ids=PARAMETER_SEGMENT:two_optional',
'parameter_support_edges':'/id=PARAMETER_SEGMENT:one',
'parameter_zero_strata':'/sources/*=PARAMETER_SEGMENT:*',
'partition_pairs':'/face_id=FACE:one;/left=FACE_MAPPING_INDEX:+;/right=FACE_MAPPING_INDEX:+;/children=TREE_PATH:two_optional',
'partitions':'/owner_id=FACE:one;/member_ids=MAPPING:*',
'physical_edges':'/source=INPUT_SIDE_RECORD:inline_optional;/part_id=PART:optional;/field/1=K_REGION:common_region_only',
'physical_regions':'/role=FACE_ROLE:one;/members=ATLAS_CELL:+;/field/1=K_REGION:common_region_only',
'protected_ring_correspondence':'/part_id=PART:one;/layer=VERTEX_LAYER:one;/ordered_chain/*/2=VERTEX_INDEX:one;/ordered_chain/*/3=VERTEX_INDEX:one',
'reference_coverage':'/reference_id=TARGET:one;/surface_role=TARGET_ROLE:one;/external_mapping_ids=MAPPING:*;/internal_attachment_ids=ATTACHMENT:*;/derived_from=TARGET_ORIGIN:one',
'references':'/part_id=PART:one;/surface_role=TARGET_ROLE:one;/source_id=SOURCE:nullable;/original_surface_id=BRIDGE_SURFACE:optional;/patch_id=PATCH:optional;/candidate_region=K_REGION:optional;/derived_from=TARGET_ORIGIN:one',
'role_inventory_result':'/counts/@key=SURFACE_ROLE:key',
'role_mapping':'/surface_role=SURFACE_ROLE:one;/derived_from=ROLE_REFERENCE:one;/actual_storage_basis_ids=VERTEX_INDEX:+;/geometry_error_id=GEOMETRY_ERROR:optional;/extra/original_surface_id=BRIDGE_SURFACE:optional;/extra/P_chart_id=CHART:optional;/extra/h_patch=PATCH:optional;/weights/*/@key=VERTEX_DECIMAL_KEY:dictionary_only',
'role_partition_pairs':'/role=PARTITION_TAG:one;/left=ROLE_PIECE_INDEX:+;/right=ROLE_PIECE_INDEX:+;/children=TREE_PATH:two_optional',
'side_chain':'/side=SIDE_ENUM:one;/index=INPUT_SIDE_INDEX:one;/raw=INPUT_SIDE_RECORD:inline',
'source_relations':'/scope_id=ATLAS_CELL:one;/reference_id=TARGET:one;/candidate_sources=SOURCE:+;/highest_ids=SOURCE:+;/source_differences/*/source=SOURCE:one;/declared_source=SOURCE:nullable;/vertical_source_ids=SOURCE:*',
'source_sheet_connectivity':'/triangles/*/id=SOURCE:one;/triangles/*/sheet_id=SOURCE_SHEET:one',
'structural_node':'/all_source_keys/*/0=BRIDGE_SURFACE:one;/all_source_keys/*/1=SOURCE_CORNER_OR_EDGE_INDEX:one;/all_source_keys/*/2=SOURCE_TYPE:one;/auxiliary_arrangement_sources=PARAMETER_OR_SIDE_ENDPOINT:+;/closed_U_container_ids=BRIDGE_SURFACE:+;/all_original_Z_values/*/0=BRIDGE_SURFACE:one;/selected_min_integer_id=BRIDGE_SURFACE:one',
'thickness_pair':'/upper_id=UPPER_FACE:optional;/lower_id=LOWER_FACE:optional',
'topology':'/part_ids=PART:one_list;/face_ids=FACE_INDEX:+;/expected_M_spec_sha256=FIXED_SPEC_SHA:one',
'vertex_links':'/vertex_id=VERTEX_INDEX:one;/link_edges/*=VERTEX_INDEX:two',
'volume_side_occupancy':'/id=INTERNAL_FACE:one;/surface_role=SURFACE_ROLE:one;/actual_storage_basis_ids=VERTEX_INDEX:+;/weights/*/@key=VERTEX_DECIMAL_KEY:dictionary_only;/inside_crossings/*/face=FACE:one',
'whole_foot_minimum_distance':'/foot_id=FOOT:one;/witness/foot_id=FOOT:one;/witness/face_id=FACE:one;/witness/source_id=SOURCE:one',
'world_chart':'/atom_id=PARAMETER_ATOM:one;/P_id=CHART:one;/owner_ids=BRIDGE_SURFACE:+'}
assert set(M)=={s['table'] for s in sites}
tables=[]
for table,rules in sorted(M.items()):
 parsed=[]
 for r in rules.split(';'):
  pointer,rhs=r.split('=');namespace,shape=rhs.split(':')
  parsed.append(dict(pointer=pointer,namespace=namespace,shape=shape))
 tables.append(dict(table=table,sites=[s for s in sites if s['table']==table],reference_fields=parsed,
   common_rules=['id_declaration','injected_derived_from_precedence','five_source_binding_fields','semantic_origin_trace_for_every_leaf'],
   unknown_field='Reject unless reproduced at exact frozen emit-site and classified by universal origin rule; no name guessing',
   optional='Only absent where independently enumerated site variant omits it; present-null is not absence'))
save('reference_map_66.json',dict(version='EP1.1',tables=tables,count=66,
 pointer_language='RFC6901 escaped segments, * one array index or map value; @key matches map keys; no recursive wildcard',
 every_reference_target_cardinality='Exactly one declaration in selected namespace and owner context; list form applies per element',
 normative=['reports/REFERENCES.md','reports/SCOPES_AND_COMPLETENESS.md'],
 sidecar='one per logical row, exact leaf-origin total coverage plus listed semantic reference bindings; included in logical record byte cap'))
save('schema.json',dict(version='EP1.1_definition_only',row_keys=['seq','scope','meta','previous','payload','sha256'],
 unsigned_keys=['seq','scope','meta','previous','payload'],row_hash='SHA256(canonical_ASCII_JSON(object of exactly five unsigned keys))',
 lifted_fields=['authoritative_inputs','input_path','input_sha256','json_pointer','status'],
 equality_domain='Legacy JSON parsed values with type-sensitive scalar equality and binary64 hex equality; not original Python identity',
 projection='reports/EQUIVALENCE_AND_HASH.md',typed_encoding='Tagged JSON AST of the legacy projection, never original Python identity',
 sidecar_file='references sidecar within owner logical table budget; sealed with rows',
 table_scope_order='contiguous scope blocks in independent expected-call order, nonpair single whole-table scope',
 scope_end='mandatory even for empty root, no reopen, no interleave in same table',
 all_tables='All 66 manifests mandatory even if zero emissions, with independently justified empty applicability',
 all_stages=stages,production_permission=False))
print(json.dumps(dict(fixed_refs=len(refs),source_files=len(sources),tables=len(tables),emit_sites=len(sites),pair_calls=len(calls),production_numeric=0)))
