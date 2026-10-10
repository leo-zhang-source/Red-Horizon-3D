from pathlib import Path
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());B=next(p for p in Path(__file__).resolve().parents if (p/'data/dispatch.json').is_file())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def main():
 p=B/'data/final_handoff_r2.json';d=json.loads(p.read_text());refs=d['files']+d['inputs'];assert len({r['path'] for r in refs})==len(refs)
 for r in refs:
  f=Path(r['path']) if r.get('absolute') else ROOT/r['path'];assert sha(f)==r['sha256'],r['path']
 print(json.dumps({'verified_unique_references':len(refs),'fixed_handoff_sha256':sha(p),'numeric_executions':d['numeric_executions'],'remaining_budget':0,'additional_geometry_executions':0}))
if __name__=='__main__':main()
