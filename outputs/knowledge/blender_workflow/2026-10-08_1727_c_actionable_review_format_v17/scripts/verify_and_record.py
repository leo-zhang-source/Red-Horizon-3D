from pathlib import Path
import json,hashlib
p=Path(__file__).resolve().parents[1];r=next(x for x in p.parents if (x/'AGENTS.md').is_file())
f=p/'data/edited_files.json';a=json.loads(f.read_text())
for x in a:
 q=Path(x['path']);s=q.read_text();assert 'C_MODEL_REVIEW_FORMAT.md' not in s;assert 'C报告必须给出逐项整改清单' not in s;assert 'C报告开头必须有编号整改清单' not in s;x['sha256_after']=hashlib.sha256(q.read_bytes()).hexdigest()
f.write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n')
g=r/'docs/C_MODEL_REVIEW_GUIDANCE.md';assert g.is_file();assert not (r/'docs/C_MODEL_REVIEW_FORMAT.md').exists();assert '不新增固定报告格式' in g.read_text()
reg=r/'docs/run_registry.json';d=json.loads(reg.read_text());d['runs'][p.name]={'title':'C质量检查参考（按用户澄清撤回强制格式）','status':'complete','version':'v17','source_runs':[],'primary_outputs':['reports/CHANGE_REPORT.md','data/edited_files.json'],'tags':['blender_workflow','C_review_guidance','user_clarification']};reg.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
print('Active rules contain advisory checks only; obsolete mandatory template links absent; before/after hashes recorded.')
