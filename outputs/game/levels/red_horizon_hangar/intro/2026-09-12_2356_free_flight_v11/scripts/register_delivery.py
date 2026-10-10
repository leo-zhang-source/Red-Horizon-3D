from pathlib import Path
import json, os
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
RUN=Path(__file__).resolve().parents[1]
for name in ['flight_validation_camera_final.json','flight_input.json']:
    assert not json.loads((RUN/'data'/name).read_text())['failures']
assert (RUN/'previews/hangar_free_flight_final.mp4').exists()
registry=ROOT/'docs/run_registry.json'
data=json.loads(registry.read_text())
assert RUN.name not in data['runs'], 'Already registered; inspect before attempting another mutation'
data['runs'][RUN.name]={'title':'阶段5街机自由飞行、地形保护与平滑追尾','status':'completed','version':'v11','source_runs':['2026-09-12_2330_launch_assist_v10','2026-09-12_1824_infinite_terrain_v01'],'primary_outputs':['reports/delivery.md','reports/test_report.md','previews/hangar_free_flight_final.mp4','data/flight_validation_camera_final.json','data/flight_input.json','data/capture_framing_final.json'],'tags':['hangar','free_flight','stage5','chase_camera','verified','user_playtest_pending']}
data['current']['hangar_intro']=RUN.name
registry.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
link=ROOT/'current/hangar_intro'
(RUN/'data/previous_current.json').write_text(json.dumps({'target':os.readlink(link)},indent=2))
link.rename(RUN/'backups/hangar_intro_link')
link.symlink_to(os.path.relpath(RUN,link.parent),target_is_directory=True)
print('Registered',RUN.name)
