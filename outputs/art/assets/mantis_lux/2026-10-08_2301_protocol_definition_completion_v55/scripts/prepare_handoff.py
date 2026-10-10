"""Finalize proposal metadata and resource/traceability report; no production evaluation."""
from pathlib import Path
import json,hashlib,sys
B=Path(__file__).resolve().parents[1]
ROOT=next(p for p in B.parents if (p/'AGENTS.md').is_file())
def save(n,v):
 p=B/'data'/n;assert not p.exists();p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
a=json.loads((B/'data/static_audit.json').read_text());test=json.loads((B/'data/literal_results.json').read_text())
assert test['passed']==len(test['checks'])==99 and test['failed']==0
mapping=json.loads((B/'data/reference_map_66.json').read_text())
doc=(B/'reports/REFERENCES.md').read_text()
names=sorted({r['namespace'] for t in mapping['tables'] for r in t['reference_fields']})
assert all(n in doc for n in names),[n for n in names if n not in doc]
regref=next(r for r in a['fixed_refs'] if r['path'].endswith('workfiles/registration_r2/data/registration_request.json'))
reg=json.loads((ROOT/regref['path']).read_text());registered={r['path']:r['sha256'] for r in reg['scripts']}
for r in a['source_refs']:assert registered[r['path']]==r['sha256']==sha(ROOT/r['path'])
save('source_registration_check.json',dict(registered_scripts_verified=20,production_imports=0,source_geometry_opened=0))
oldbudgetref=next(r for r in a['fixed_refs'] if r['path'].endswith('v53/data/budget_ledger.json'))
old=json.loads((ROOT/oldbudgetref['path']).read_text());R=M=4194304
ledger=[]
for t in old['logical_tables']:
 n=t['maximum_rows'];base=M+n*R;index=3*R*(n*R+M)
 ledger.append(dict(table=t['table'],maximum_records=n,record_includes='main row plus whole reference sidecar',
   record_limit=R,metadata_reserve_from_table=M,base_independent_demand=base,
   index_and_merge_independent_demand=index,total_independent_demand=base+index,
   allowed_logical_table=268435456,admission='exact safe preallocation or resource stop'))
save('budget_impact.json',dict(record_bytes=R,table_bytes=268435456,total_bytes=2147483648,
 global_metadata_bytes=M,table_metadata_reserved=66*M,remaining_shared_budget=2147483648-67*M,
 main_plus_sidecar_independent_demand=sum(t['base_independent_demand'] for t in ledger),
 including_indexes_independent_demand=sum(t['total_independent_demand'] for t in ledger),
 formula='M + N*R + 3*R*(N*R+M)',not_simultaneously_reachable_or_allocated=True,
 logical_tables=ledger,geometry_m={'geometry':'1/50000','storage':'1/12500','total':'1/10000','Eeval':None},
 future_completion_unknown=True))
categories={
 'scope_expectation':['upstream','scope_','root','table','stage','C_entire','C_A_and_B','six_scope','call_','omitted'],
 'typed_cross_reference_grammar':['domain','namespace','reference','target','shape_','scope_context','correspondence','emit_variants'],
 'fraction_equivalence_domain':['legacy','fraction','typed_','unsupported','key_projection','cyclic_value','type_sensitive'],
 'row_hash_wording':['unsigned','hash_must','row_extra','row_boolean'],
 'stream_order':['scope_stream','contiguous','index_','merge_'],
 'pre_marker_read':['marker','premarker','durable','creation_already']}
save('validation_matrix.json',dict(passed=99,failed=0,checks=[dict(r,gaps=[k for k,v in categories.items() if any(s in r['name'] for s in v)]) for r in test['checks']],
 mathematical_checks=False,production_implementation=False))
save('namespace_inventory.json',dict(names=names,count=len(names),complete_table_map_count=66,
 reference_definitions='reports/REFERENCES.md',implicit_rules=['all-node independent origin obligation','id declaration','legacy default derived_from','five table source bindings']))
control=json.loads((ROOT/'config/blender_workflow_control.json').read_text())
def find(x):
 if isinstance(x,dict):
  if 'P36_PROTOCOL_DEFINITION_COMPLETION' in x:return x['P36_PROTOCOL_DEFINITION_COMPLETION']
  for v in x.values():
   r=find(v)
   if r is not None:return r
 return None
scope=find(control);assert scope
save('control_scope_snapshot.json',dict(source='config/blender_workflow_control.json',scope=scope,
 not_execution_authorization=True,shared_control_not_modified=True))
save('state.json',dict(task='P36_PROTOCOL_DEFINITION_COMPLETION',role='B_SURFACE',project_stage_ref='P36 TASK_CONTRACT',
 method_stage=['M1','M2'],status='definitions_fixed_pending_P_C',inputs='38 fixed inputs plus contract and 20 static script bindings',
 synthetic_attempts=1,synthetic_passed=99,synthetic_corrections=0,production_numeric=0,model=0,Blender=0,render=0,
 old_B48_used=1,old_B41_used=1,new_production_budget=0,old_B53='read_only',C_review='pending',A_final_scope_decision='after_C_closure',
 visual='not_applicable',mathematics='unverified',future_capacity='unknown',
 next_action='P verify -> C independent definition closure; same-scope P/B/C revision loop; no production'))
save('scene_manifest.json',dict(model_objects=[],geometry_created=0,protected_inputs=a['fixed_refs'],protected_scripts=a['source_refs'],
 writes='B55 definition and literal evidence only; journal append',models_untouched=True))
save('registry_metadata.json',dict(run_id=B.name,title='B55 EP1 definition completion: independent scopes, 66-table references and legacy value equivalence',
 status='pending_review',version='v55',source_runs=['2026-10-08_2233_evidence_protocol_proposal_v53','2026-10-08_2301_protocol_definition_completion_plan_v36'],
 primary_outputs=['reports/PROPOSAL.md','reports/SCOPES_AND_COMPLETENESS.md','reports/REFERENCES.md','reports/EQUIVALENCE_AND_HASH.md','reports/STREAM_AND_MARKER.md','data/reference_map_66.json','data/fixed_handoff.json'],
 tags=['mantis_lux','protocol_definition','static','synthetic_only','no_production','pending_C']))
runtime=Path(sys.executable)
save('environment.json',dict(executable=str(runtime),executable_sha256=sha(runtime),python=sys.version,
 dependencies='standard library',Blender='not_started',renderer='not_used',clock='only owner-process duration',production_numeric=0))
stat=json.loads((B/'data/01_resource.json').read_text());syn=json.loads((B/'data/02_resource.json').read_text())
assert syn['script_sha256']==sha(B/'scripts/literal_controls.py')
text=f'''# B55验证报告

P36纯定义/静态/literal范围。38固定输入+合同39项一致，20生产脚本仅AST静态读取；66表、79直接emit、6 pair_tree、29阶段。20脚本SHA另与冻结R2注册逐项核一致，未导入生产代码或访问原几何。

|命令|结果|完整子进程退出且子日志关闭的同域观察量|RSS采样峰|
|---|---|---:|---:|
|01 build_contract.py|39引用/20源码/66表/79site/6调用|{stat['elapsed_through_child_log_close_seconds']}秒|{stat['sampled_peak_tree_rss_bytes']}字节|
|02 literal_controls.py|99通过，0失败|{syn['elapsed_through_child_log_close_seconds']}秒|{syn['sampled_peak_tree_rss_bytes']}字节|

完整命令模式：`python3 tools/project_journal.py run --timeout 300 --log <本批新日志> -- /Library/Developer/CommandLineTools/usr/bin/python3 -B <本批>/scripts/bounded_check.py <序号> <脚本>`。01/02_resource保存入口实际SHA、runtime SHA、样本数/退出码；journal JSON另有收据写完后的elapsed_after_receipt_save_seconds。每命令300秒/1GiB，285秒预停，0.05秒采样，瞬时峰未知，不能称硬内存钳制。无监控异常/强制终止。fixture共{syn['synthetic_artifact_bytes']}字节，低于64MiB。

runtime为macOS CPython3.9.6，SHA `{sha(runtime)}`，未升级。所有最终脚本和definition_model摘要在固定包；初始build_contract代码保留为build_contract_initial.py，对应log01的SHA。其后只补两个引用路径，最终AST映射一致性另核，未改变生产脚本或运行数学。

99项详见literal_results/validation_matrix：C整个B scope遗漏自洽hash仍拒绝；独立上游/六类scope/空调用、遗漏表或stage、循环/缺父；错root；namespace/context/唯一基数及前向终态；旧Fraction/tuple/set/dict key/$字面key/负零准确投影，旧不支持类型与冲突拒绝；五个unsigned字段逐项篡改；连续流/结束/重开/索引预占；marker前hash与parse分界、持久前/损坏/历史消费均不二跑。

合成的旧编码参考端单独使用标准库JSONEncoder加旧default规则，不以新codec自比；应有scope来自独立literal原料，非observed catalog。代码导入完后audit hook限制文件open到B55，禁止subprocess，实际opened_batch_paths已存；production_files_opened与production_imports均空。

这些是定义反例，不是生产数学：I0–I5真实独立枚举、66 adapter、外排大索引/有界producer、三进程监督/OS故障都未实现。树/角色小例子只说明规则可拒绝遗漏，未读真实集合。新typed AST小样用递归实现，不冒充生产内存安全。marker为纯状态对象，无真实生产marker。没有新数值/模型/Blender/render。

03整理、04冻结、05只读包核验为静态后处理；各有独立日志与资源收据。C尚待独检；同范围技术缺项继续由P/B/C闭环，本报告不自签定义最终通过。
'''
(B/'reports/VALIDATION.md').write_text(text)
print(json.dumps(dict(prepared=True,namespace_count=len(names),tables=66,literal_passed=99,registered_sources=20,production_numeric=0)))
