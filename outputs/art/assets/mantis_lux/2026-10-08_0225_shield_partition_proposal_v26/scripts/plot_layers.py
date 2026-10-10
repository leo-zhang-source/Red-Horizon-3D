from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());data=json.loads((R/'data/source_partitions.json').read_text());raw=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0135_shield_source_probe_v23/data/source_probe.json').read_text())
for name,p in data.items():
 fig,ax=plt.subplots(figsize=(10,7));colors=plt.cm.tab10.colors
 for i,g in enumerate(p['regions']):
  if g['area']<1:continue
  for pp in g['polygons']:
   xy=pp['boundary'];ax.fill([v[0] for v in xy],[v[1] for v in xy],color=colors[i%10],alpha=.45);ax.plot([v[0] for v in xy],[v[1] for v in xy],color=colors[i%10],lw=1)
  xy=max(g['polygons'],key=lambda pp:len(pp['boundary']))['boundary'];x=sum(v[0] for v in xy)/len(xy);y=sum(v[1] for v in xy)/len(xy);ax.text(x,y,f"{g['id']} ({100*g['fraction']:.2f}%)",fontsize=9)
 for t in raw[name]['source_pool']:
  if t['source_object']=='hull.upper' and t['triangle_index'] in [159,688]:
   xy=t['vertices']+[t['vertices'][0]];ax.plot([v[0] for v in xy],[v[1] for v in xy],'r-',lw=2);ax.text(sum(v[0] for v in xy)/4,sum(v[1] for v in xy)/4,str(t['triangle_index']),color='red')
 xy=p['original_polygon']+[p['original_polygon'][0]];ax.plot([v[0] for v in xy],[v[1] for v in xy],'k--',lw=2);ax.set_aspect('equal');ax.set_xlabel('World X (m)');ax.set_ylabel('World Y (m)');ax.set_title(name+' | Measured source layer groups (NOT A MODEL)');fig.tight_layout();fig.savefig(R/'previews'/('source_layers_'+name.split('.')[-2]+'.png'),dpi=140);plt.close(fig)
print('Two numerical source-layer plots saved')
