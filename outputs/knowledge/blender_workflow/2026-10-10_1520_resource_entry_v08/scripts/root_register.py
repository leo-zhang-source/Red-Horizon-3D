"""Register the closed failed experiment and its plan without promotion."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
B = Path(__file__).resolve().parents[1]
P = ROOT / 'outputs/knowledge/blender_workflow/2026-10-10_1520_resource_entry_plan_v51'
load = lambda p: json.loads(p.read_text())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
close = load(B / 'data/closeout_receipt.json')
handoff = load(P / 'data/final_handoff_receipt.json')
assert sha(P / 'data/final_handoff_receipt.json') == 'd72ef04482abb2bb9514560e557e978c485eaf077d0b633ade9a9ce711f30e63'
assert 'pending' not in handoff['status'], 'P signed binding required'
registry_path = ROOT / 'docs/run_registry.json'
registry = load(registry_path)
registered = []
for batch in (B, P):
    assert batch.name not in registry['runs'], 'do not overwrite prior registration'
    meta = load(batch / 'data/registry_metadata.json')
    meta.pop('global_registration', None)
    hashes = {rel: sha(batch / rel) for rel in meta['primary_outputs']}
    registry['runs'][batch.name] = meta
    registered.append({'batch': batch.name, 'status': meta['status'], 'primary_output_sha256': hashes})
registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + '\n')
receipt = {'registered_at': datetime.now(timezone.utc).isoformat(), 'batches': registered,
           'decision': close['decision'], 'P_handoff_sha256': sha(P / 'data/final_handoff_receipt.json'),
           'installed': False, 'production_paused': True, 'model_operations': 0}
with (B / 'data/root/registration_receipt.json').open('x') as f:
    json.dump(receipt, f, ensure_ascii=False, indent=2); f.write('\n')
print(json.dumps(receipt, ensure_ascii=False))
