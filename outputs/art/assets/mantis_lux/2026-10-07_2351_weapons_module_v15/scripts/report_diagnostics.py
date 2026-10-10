from pathlib import Path
import json, hashlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
D=json.loads((RUN/'data/inspection_r3.json').read_text());(RUN/'reports/figures').mkdir(exist_ok=True)
fig,axes=plt.subplots(2,3,figsize=(15,9),layout='constrained')
for col,(name,w) in enumerate(D['weapons'].items()):
 pts=[p for p in w['contact_samples'] if p['kind']=='bottom_cap_grid'];valid=[p for p in pts if p['gap_m'] is not None];missing=[p for p in pts if p['gap_m'] is None];cx=w['platform_matrix'][0][3];cy=w['platform_matrix'][1][3]
 ax=axes[0,col];sc=ax.scatter([p['point'][0]-cx for p in valid],[p['point'][1]-cy for p in valid],c=[p['gap_m'] for p in valid],s=14,cmap='coolwarm',norm=TwoSlopeNorm(vmin=-10,vcenter=0,vmax=45));
 if missing:ax.scatter([p['point'][0]-cx for p in missing],[p['point'][1]-cy for p in missing],marker='x',c='black',s=15,label='No hull ray hit');ax.legend(fontsize=8)
 ax.set(title=name+' actual lower-cap gaps',xlabel='World X offset (m)',ylabel='World Y offset (m)');ax.set_aspect('equal');fig.colorbar(sc,ax=ax,label='Cap Z minus hull Z (m)')
 ax=axes[1,col];center=sorted([p for p in pts if abs(p['point'][0]-cx)<0.01],key=lambda p:p['point'][1]);ax.plot([p['point'][1] for p in center],[p['point'][2] for p in center],'o-',label='R3 lower cap')
 hull=[p for p in center if p['hull_hit']];ax.plot([p['hull_hit'][1] for p in hull],[p['hull_hit'][2] for p in hull],'o-',label='v06 hull + repair skin')
 ax.set(title='Center-X section (sampled)',xlabel='World Y (m)',ylabel='World Z (m)');ax.legend(fontsize=8);ax.grid(alpha=.2)
fig.suptitle('Frozen R3 weapon diagnosis — measured surfaces, not a rendered visual acceptance',fontsize=14)
fig.savefig(RUN/'reports/figures/contact_sections.png',dpi=130);plt.close(fig)
interface={'status':'diagnostic_existing_R3_only_not_assembly_approved','candidate':D['candidate'],'coordinate_system':'world metres, +Y bow, -Y stern, +Z up','mounts':D['mount_checks'],'weapons':{},'C_review':'pending','continuous_sweep':'not_tested'}
for name,w in D['weapons'].items():
 interface['weapons'][name]={k:w[k] for k in ['bounds','platform_matrix','yaw_matrix','pitch_matrix','sampled_moving_envelope','materials']}
 interface['weapons'][name].update(contact_footprint={'status':'failed_current_surface','bottom_radius_world_m':60 if name=='laser' else 51.6,'report':'data/inspection_r3.json','contact_summary':w['contact_summary']},adjacent_keepout={'kind':'sampled_moving_body_AABB','bounds':w['sampled_moving_envelope'],'warning':'Only 6 samples, not full sweep; fixed U supports in whole module bounds; no safety margin asserted.'},pose_range={'yaw_deg':[-25,0,25],'elevation_deg':[0,20],'approved_full_range':False,'double_turret_range_status':'diagnostic inherited samples only, P/A confirmation pending' if name!='laser' else 'design target, sampled only'})
(RUN/'data/interfaces.json').write_text(json.dumps(interface,indent=2))
print('Written measured contact chart and diagnostic interfaces; no model edits.')
