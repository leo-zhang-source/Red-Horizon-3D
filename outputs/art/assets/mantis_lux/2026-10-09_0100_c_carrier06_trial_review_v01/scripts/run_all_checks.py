"""Run the three independent C audits under the existing P38 supervisor."""
import json
import subprocess
import sys
from pathlib import Path

RUN = Path(__file__).resolve().parent.parent
ROOT = next(p for p in RUN.parents if (p / "AGENTS.md").is_file())
scripts = ["audit_structure.py", "audit_contact.py", "audit_pairs.py"]
results = []
for name in scripts:
    code = subprocess.run([sys.executable, str(RUN / "scripts" / name)], cwd=ROOT, check=False).returncode
    results.append({"script": name, "exit_code": code})
    print(json.dumps(results[-1]), flush=True)
(RUN / "data/all_checks_result.json").write_text(json.dumps({"results": results, "passed": all(r["exit_code"] == 0 for r in results)}, indent=2) + "\n")
raise SystemExit(0 if all(r["exit_code"] == 0 for r in results) else 1)
