"""One user-requested withdrawal, not a new automatic cleanup policy.

Uses the project's quarantine layout/digest/manifest helpers. No deletion.
Only the fixed v08 model, render and generation-script directories are moved.
"""
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import json
import shutil
import sys

RUN = Path(__file__).resolve().parent.parent
ROOT = next(p for p in RUN.parents if (p/'AGENTS.md').exists())
sys.path.insert(0,str(ROOT/'tools'))
from project_cleanup import CleanupProject, path_digest, tree_stats, atomic_json

assert (RUN/'data/cleanup_scan.json').is_file(), 'Run project cleanup scan first'
project = CleanupProject()
source_root = ROOT/'outputs/art/assets/mantis_lux/2026-10-06_2216_propulsion_rework_v08'
targets = [source_root/n for n in ['workfiles','renders','scripts','previews']
           if (source_root/n).is_dir() and any((source_root/n).rglob('*'))]
assert targets, 'No original v08 outputs remain; do not create another withdrawal'
now = datetime.now(ZoneInfo(project.policy['timezone']))
batch_id = now.strftime('%Y-%m-%d_%H%M%S')
batch = project.quarantine/batch_id
assert not batch.exists()
entries = []
for p in targets:
    assert p.parent == source_root and not p.is_symlink()
    assert not any(child.is_symlink() for child in p.rglob('*'))
    size,_ = tree_stats(p)
    entries.append({'path':str(p.relative_to(ROOT)), 'size_bytes':size,
                    'rule':'explicit_user_withdrawal_v08_only',
                    'sha256':path_digest(p), 'moved':False})
manifest = {'schema_version':1,'project':'Red Horizon 3D',
            'created_at':now.isoformat(timespec='seconds'),'state':'moving',
            'policy':'config/cleanup_policy.json',
            'authorization':'用户：那按照计划你重新干一遍，并且把之前改的内容删除。范围为本聊天越阶段生成的v08改模产物；保留v06/v07和流程修正。',
            'mode':'explicit_manual_request_not_automatic_collection',
            'scan':str((RUN/'data/cleanup_scan.json').relative_to(ROOT)),
            'entries':entries}
mp = batch/'manifest.json'
atomic_json(mp,manifest)
for e in entries:
    src=ROOT/e['path'];dst=batch/'files'/e['path']
    assert path_digest(src)==e['sha256'] and not dst.exists()
    dst.parent.mkdir(parents=True,exist_ok=True)
    shutil.move(str(src),str(dst))
    e['moved']=True
    e['digest_verified']=path_digest(dst)==e['sha256']
    atomic_json(mp,manifest)
    assert e['digest_verified']
manifest['state']='quarantined';manifest['completed_at']=datetime.now(ZoneInfo(project.policy['timezone'])).isoformat(timespec='seconds')
atomic_json(mp,manifest)
receipt={'batch_id':batch_id,'manifest':str(mp.relative_to(ROOT)),
         'moved_count':len(entries),'file_count':sum(sum(p.is_file() for p in (batch/'files'/e['path']).rglob('*')) for e in entries),
         'bytes':sum(e['size_bytes'] for e in entries),
         'all_hashes_verified':all(e['digest_verified'] for e in entries),
         'retention_days':project.policy['quarantine_retention_days'],
         'restore_command':f'python3 tools/project_cleanup.py restore {batch_id} --apply',
         'preserved':'v08 reports/data/logs, v06/v07 original assets, workflow fixes; no permanent deletion'}
(RUN/'data/withdrawal.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2))
print(json.dumps(receipt,ensure_ascii=False,indent=2))
