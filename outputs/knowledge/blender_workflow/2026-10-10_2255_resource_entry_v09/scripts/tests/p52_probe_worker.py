"""Harmless P52 leader/child probe: exact argv registered; bounded unique markers."""
from pathlib import Path
import json,os,subprocess,sys,time,signal
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
BATCH=ROOT/'outputs/knowledge/blender_workflow/2026-10-10_2255_resource_entry_v09'
if len(sys.argv)!=3 or sys.argv[1] not in ('H','L1','L2'):raise SystemExit(3)
out=Path(sys.argv[2]).resolve()
if not out.is_relative_to(BATCH/'data/review') or out==BATCH/'data/review':raise SystemExit(3)
out.mkdir(parents=True,exist_ok=True);start=time.monotonic()
child=subprocess.Popen([sys.executable,'-B','-c','import time;time.sleep(.65)'])
marker=out/(str(os.getpid())+'.ready.json')
with marker.open('x') as f:json.dump({'leader':os.getpid(),'child':child.pid,'pgid':os.getpgrp(),'argv':sys.argv,'ready_monotonic':time.monotonic()},f)
while time.monotonic()-start<.70:time.sleep(.01)
child.wait(timeout=.2)
