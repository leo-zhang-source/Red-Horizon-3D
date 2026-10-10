"""Definition-only metadata. Does not import or execute geometry code."""
from pathlib import Path
import json
import hashlib

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
BATCH = Path(__file__).resolve().parents[1]
DATA = BATCH / 'data'

def read(path):
    return json.loads(path.read_text())

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def write(name, obj):
    (DATA / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')

dispatch = read(DATA / 'dispatch.json')
refs = {}
def add(ref):
    path = ref['path']
    actual = digest(ROOT / path)
    assert actual == ref['sha256'], path
    if path in refs:
        assert refs[path]['sha256'] == actual
    refs[path] = {'path': path, 'sha256': actual, 'bytes': (ROOT / path).stat().st_size}

for ref in [dispatch['contract']] + dispatch['inputs']:
    add(ref)
packet_ref = next(r for r in dispatch['inputs'] if r['path'].endswith('/fixed_handoff.json'))
packet = read(ROOT / packet_ref['path'])
for ref in packet['files'] + packet['inputs']:
    add(ref)
plan = ROOT / 'outputs/knowledge/blender_workflow/2026-10-08_2048_bridge_rule_precision_plan_v27'
aref = read(plan / 'data/A_decision_reference.json')
add(aref)
for path in [plan / 'data/A_decision_reference.json', plan / 'reports/A_DECISION_ADDENDUM.md']:
    add({'path': str(path.relative_to(ROOT)), 'sha256': digest(path)})
write('inputs.json', {'mode': 'immutable_input_binding', 'references': sorted(refs.values(), key=lambda r: r['path'])})

roles = [
 ('original_bridge_lower','bridge.orig.i.lower','references.bridge_bottom'),
 ('original_bridge_upper','bridge.orig.i.upper','references.bridge_top'),
 ('completion_bridge_lower','bridge.completion.c.lower','completion_targets.lower'),
 ('completion_bridge_upper','bridge.completion.c.upper','completion_targets.upper'),
 ('side_lower_curve','bridge.side.side.j.lower_curve','protected_boundary'),
 ('side_upper_curve','bridge.side.side.j.upper_curve','protected_boundary'),
 ('bridge_vertical_band','bridge.side.side.j.vertical','plate_side/bridge_side'),
 ('original_plate_lower','plate.part.k.lower','plate_declared.lower'),
 ('original_plate_upper','plate.part.k.upper','plate_declared.upper'),
 ('plate_exterior_vertical','plate.part.edge.vertical','plate_side'),
 ('internal_bridge_plate','interface.bridge_plate.segment','internal_attachment'),
 ('foot_sole','foot.f.sole','foot_sole'),
 ('foot_upper_attachment','foot.f.upper','foot_upper'),
 ('foot_wall','foot.f.edge.wall','foot_side'),
 ('plate_foot_attachment','interface.plate_foot.f','attachment_topology')]
common = ['id','input_path','input_sha256','json_pointer','derived_from','status']
def table(fields, invariants):
    return {'required': common + fields, 'invariants': invariants, 'records': None}

schema = {
 'schema_version': 2, 'mode': 'definition_only', 'geometry_instances_created': 0,
 'authority': {'A_decision': aref, 'semantic_decision': 'conditionally_approved', 'current_production_authorized': False, 'next_gates': ['C_precision_review','P_new_task_registration']},
 'normative_documents': ['reports/FULL_RULE_SPEC.md','reports/ROLE_AND_ERROR_LEDGER.md','reports/EVIDENCE_SCHEMA_AND_PSEUDOCODE.md'],
 'exact_type': {'numerator': 'signed_decimal_integer_string', 'denominator': 'positive_decimal_integer_string', 'reduced': True, 'order': 'rational_numeric_not_string', 'source_float_bits': 'separate_immutable_field'},
 'current_budget': {'numeric':0,'model':0,'blender':0,'render':0},
 'reference_counts': {'original_bridge_bottom':1840,'original_side_segments':18,'feet':12,'plate_source_declarations':87,'physical_components':4,'source_triangles':3863},
 'frozen_selection': {
  'extrema': 'exact_min_max_of_all_saved_local_tw',
  'L_order': [0,1,2,3], 'closure': 'remove_only_exact_duplicate_L4_L0',
  'corner_pairs': [['r00','L0'],['r10','L1'],['r11','L2'],['r01','L3']],
  'charts': [['r00','r10','r11'],['r00','r11','r01']], 'diagonal':['r00','r11'],
  'sides': {'left':{'R':'(t0+q*dt,w0)','L':[0,1],'ccw_sign':1},'right':{'R':'(t0+q*dt,w1)','L':[3,2],'ccw_sign':-1},'start':{'R':'(t0,w0+q*dw)','L':[0,3],'ccw_sign':-1},'end':{'R':'(t1,w0+q*dw)','L':[1,2],'ccw_sign':1}},
  'node_key':['exact_t','exact_w'], 'source_key':['original_integer_surface_id','original_corner_or_edge_integer_index','source_type_enum'],
  'source_type_enum':['original_vertex','original_edge','edge_intersection','side_endpoint','chart_boundary'],
  'occurrence_key':['canonical_atom_id','ring_id','original_occurrence_index','virtual_bridge_id','direction_enum'],
  'direction_enum':['forward','reverse'],
  'canonical_ring':'min_full_cyclic_node_sequence_then_source_sequence; outer_CCW_hole_CW',
  'canonical_atom_id':'zero_based_order_by_outer_ring_key_then_sorted_hole_ring_keys; merge_geometric_duplicates_keep_all_sources',
  'ring_id':'outer_0_then_sorted_holes_from_1',
  'original_occurrence_index':'zero_based_canonical_ring_position_never_renumber_after_deletion',
  'virtual_bridge_id':'none_0_then_selected_bridges_in_hole_order_from_1',
  'occurrence_id':'same_as_occurrence_key_tuple',
  'hole_order':'canonical_ring_key',
  'hole_bridge_key':['outer.node_key','hole.node_key','outer.occurrence_key','hole.occurrence_key'],
  'collinear_removal_key':['node_key','occurrence_id'],
  'ear_key':['b.node_key','a.node_key','c.node_key','b.occurrence_key','a.occurrence_key','c.occurrence_key'],
  'ear_output':['a','b','c'],'ear_remove':'b','ear_recompute':True,
  'height_owner':'minimum_original_integer_surface_id_over_all_closed_U_containers',
  'later_proof_nodes':'evaluate_frozen_h_only', 'fallbacks':[]},
 'side_chain_alignment': {'required_equal':['b_j=a_next','world_b_XY_j=world_a_XY_next'],'Z_equality_required':False,'Z_policy':'preserve_all_left_and_right_original_closed_endpoint_references','q':'(a_j+s*(b_j-a_j)-first_a)/(last_b-first_a)','length_field':'preserved_not_used_for_normalization','cross_side_corners':'independent_all_original_reference_error_checks'},
 'candidate_scope': {'new_targets':'Q_only_W_and_W_plus_3','candidate_selection_replaced':'whole_L_and_bridge_plate_interface','supersedes':'B40_section3_original_or_minID_ideal_candidate_selection_in_this_scope_only','old_references':'unchanged_full_domains_including_T_outside_L','bridge_fill_from_H':False},
 'role_definitions':[{'surface_role':r,'id_pattern':i,'B40_B44_table':b} for r,i,b in roles],
 'edge_classes':['protected_fold','protected_identity_interface','diagnostic_same_field','diagnostic_chart_line','candidate_only_tangent_discontinuity','storage_only_tangent_change'],
 'error_limits_m':{'geometry':'1/50000','storage64_plus_32':'1/12500','total':'1/10000','Eeval':None},
 'future_conditional_limits':{'numeric_calls':1,'model':0,'process_tree_seconds':1800,'process_tree_bytes':8589934592,'worker_seconds':1680,'supervisor_seconds':1740,'supervisor_bytes':6442450944,'proof_triangles':100000,'events_maps_edges_each':200000,'K_triangles':20000,'K_vertices':15000,'fraction_bits':2048,'each_pair_category':2000000,'bernstein_levels':8,'file_bytes':268435456,'total_evidence_bytes':2147483648,'first_failure_stop':True},
 'tables':{}
}
t = schema['tables']
t['parameter_chart'] = table(['source_corner_ids','target_L_indices','affine_coefficients','inverse_coefficients','determinant','shared_trace_id','domain_partition_id'], ['fixed_two_charts_only','positive_determinant','exact_nonoverlapping_union_R_and_L','shared_diagonal_trace_equal'])
t['structural_node'] = table(['node_key','all_source_keys','closed_U_container_ids','all_original_Z_values','selected_min_integer_id','h_exact','shared_edge_parameters'], ['all_structural_nodes_once','all_sources_retained','later_proof_nodes_cannot_reselect_h'])
t['h_triangle'] = table(['canonical_atom_id','rings','hole_bridge_sequence','collinear_removal_sequence','ear_candidate_keys_and_rejections','chosen_ear_key','node_ids','h_coefficients','shared_edge_node_sequences','partition_certificate'], ['unique_lexicographic_admissible_ear','positive_area','no_skipped_protected_or_retained_nodes','full_partition_and_trace_equality','no_alternate_method'])
t['side_chain'] = table(['side','segment_index','raw_a_b_length_XY_Z','reference_direction','oriented_boundary_direction','A_B','q_coefficients','R_side_id','join_parameter_XY_equal','all_closed_endpoint_reference_ids','P_h_K_split_ids','whole_XYZ_error_ids'], ['a_less_b','only_parameter_and_XY_join_gate','preserve_two_Zs_even_if_equal','complete_ordered_q_partition_0_1','cross_side_corners_separately_checked'])
t['world_chart'] = table(['P_chart_id','h_triangle_id','W_coefficients','inverse_domain','old_T_labels','domain_stratum','partition_certificate'], ['whole_L_counted_once','positive_line_point_strata_retained','no_epsilon_culling'])
t['completion_target'] = table(['Q_cell_id','stratum','W_chart_ids','lower_id','upper_id','h_node_provenance','full_domain','full_boundary_ids'], ['only_Q_gets_new_targets','old_1840_not_relabelled_as_full_coverage','upper_lower_exact_3_ez'])
t['role_mapping'] = table(['surface_role','reference_parameter_domain','reference_S','candidate_G','K_star_mapping','K_sim_mapping','whole_domain_partition_id','whole_boundary_ids','geometry_error_id','storage_error_id','topology_or_attachment_id','exterior_or_internal','frozen_adjacency_proof','physical_component_id'], ['all_15_role_types_as_applicable','1840_lower_upper_pairs','18_segments_each_lower_upper_vertical','all_12_feet_whole_domains','external_finite_faces_or_internal_attachment_full_positive_domain','no_empty_internal_domain_shortcut'])
t['edge_classification_v2'] = table(['role_ids','original_edge_id','original_semantics','original_all_left_right_reference_ids','original_left_right_fields','original_left_right_jacobians','original_trace_tangent_normal_coefficients','G_left_right_fields','G_trace_tangent_normal_coefficients','K_star_left_right_fields','K_star_actual_finite_edge_chain_ids','K_sim_shared_vertex_edge_ids','K_sim_left_right_fields_normals','common_curve_identity_certificate','same_tangent_plane_certificate','classification','bend_frame_orientation','original_and_candidate_triple_product_signs','storage_error_ids'], ['all_true_folds_identity_interfaces_P_diagonal_h_chords_K_new_edges','same_plane_cross_zero_dot_positive','protected_fold_actual_noncollapsed_chain_and_distinct_planes_Kstar_Ksim','protected_identity_actual_edge_or_node','candidate_only_kink_must_not_be_new_ideal_ridge','unknown_semantics_stop','new_to_old_inheritance_requires_exact_full_identity','storage_only_requires_ideal_coplanarity_shared_vertices_and_80um_bound'])
t['geometry_error'] = table(['role_id','full_partition_id','S_coefficients','G_coefficients','K_star_coefficients','G_minus_S_coefficients','K_star_minus_G_coefficients','K_star_minus_S_coefficients','bernstein_vectors','exact_norm_bound','bound_composition','closed_boundary_certificate_ids'], ['all_XYZ_components','one_total_20um_budget','if_two_bounds_their_sum_le_20um','no_reference_replacement_by_G','whole_domain_including_closed_sides'])
t['storage_error'] = table(['role_id','actual_storage_basis_ids','weights','ideal_exact_vertices','binary64_bits','binary32_bits','E64_bound','E32_bound','Egeom_plus_store_bound','Eeval'], ['same_shared_vertex_table','weights_nonnegative_sum_one','E64_plus_E32_le_80um','total_le_100um','Eeval_null_until_actual_model_measurement'])
t['thickness_pair'] = table(['lower_role_id','upper_role_id','paired_parameter_refinement','S_difference_coefficients','G_difference_coefficients','K_star_difference_coefficients','K_sim_difference_coefficients','nominal_vector','actual_vector_residual_bound','paired_storage_error_ids','XY_rounding_correspondence'], ['bridge_plate_ideal_3_ez_everywhere','foot_ideal_49_over_200_ez_everywhere','virtual_plate_bottom_datum_if_internal','actual_quantized_vector_not_claimed_exact_3','no_new_independent_thickness_budget'])
t['volume_side_occupancy'] = table(['internal_role_id','attachment_triangles','attachment_mappings','actual_storage_basis_ids','nonnegative_weights','whole_positive_domain_partition','ordered_boundary_edge_ids','two_sided_component_occupancy','containment_certificate','load_connection_certificate'], ['no_duplicate_internal_exterior_faces','no_fake_stored_vertices','positive_image_full_area_and_correct_volume','frozen_adjacency_not_candidate_authorization'])
t['physical_checks'] = table(['K_sim_digest','source_3863_coverage','all_role_ids','nonadjacent_3D_pairs','component_containment','four_closed_components','positive_volumes','whole_12_sole_and_upper_certificates','resource_counters','first_failure'], ['use_actual_Ksim_not_S_G','source_vertical_line_point_projections_included','whole_sole_gap_0_to_0_02','all_caps_count_new_evidence_tables','first_failure_no_retry'])
write('evidence_schema.json', schema)
write('reference_manifest.json', {'input_count':len(refs),'original_source_fields':'immutable','roles':schema['role_definitions'],'normative_documents':schema['normative_documents'],'prior_B41_executions':1,'prior_budget_reset':False,'new_geometry_instances':0})
write('state.json', {'task':dispatch['assignment'],'role':'B_SURFACE','stage':'rule_definition_revision','status':'ready_for_C_precision_review_via_P','A_semantic_decision':'conditionally_approved','A_decision':aref,'P_new_production_registration':'not_issued','C_precision_review':'pending','current_budget':schema['current_budget'],'executions':schema['current_budget'],'new_targets_created':0,'geometry_implementation_created':False,'prior_B41_used':1,'prior_budget_reset':False,'programmatic_static_check':'pending','visual_review':'not_applicable_definition_only','whole_bridge_feasibility':'unverified','user_visual_acceptance':'not_tested','next_action':'P forwards fixed definition packet to C; only after C and P registration may a new numeric task run'})
print(json.dumps({'input_references_verified':len(refs),'schema_tables':len(t),'role_types':len(roles),'geometry_instances_created':0}))
