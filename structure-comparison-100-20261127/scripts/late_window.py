from pathlib import Path
import csv,json,numpy as np,hashlib
R=Path(__file__).resolve().parent;O=Path('/workspace/TBM/structure-comparison-100-20261127');rows=[];settings=[]
for m in ['B00','C01','C02','I01','I02']:
 d=O/m
 if not (d/'summary100.json').exists():continue
 h=list(csv.DictReader((d/'boundary-history.csv').open()));h={int(float(q['iteration'])):{k:float(v) for k,v in q.items()} for q in h};s=json.loads((d/'summary100.json').read_text())
 for first in [50,80,90]:
  w=[h[i] for i in range(first,101)];p=np.array([q['total_pressure_loss_Pa'] for q in w]);q=np.array([[a[f'outlet{j:02d}_kg_s'] for j in range(1,19)] for a in w]);r=dict(model=m,window_start=first,window_end=100,pressure_min_Pa=float(p.min()),pressure_max_Pa=float(p.max()),pressure_median_Pa=float(np.median(p)),pressure_range_percent=float(100*np.ptp(p)/abs(np.median(p))),pressure_start_to_end_percent=float(100*(p[-1]-p[0])/abs(p[0])),max_outlet_range_percent=float(np.max(100*np.ptp(q,axis=0)/q.mean(axis=0))),max_outlet_start_to_end_percent=float(np.max(100*np.abs(q[-1]-q[0])/q[0])))
  rows.append(r)
 for f in ['system/fvSchemes','system/fvSolution','constant/transportProperties','constant/turbulenceProperties']:
  p=R/m/f;settings.append(dict(model=m,file=f,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
for name,a in [('late-window-statistics.csv',rows),('shared-settings-sha256.csv',settings)]:
 with (O/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(a[0]));w.writeheader();w.writerows(a)
for f in {r['file'] for r in settings}:assert len({r['sha256'] for r in settings if r['file']==f})==1,(f,'Settings differ; investigate')
print('Shared numerical/physical dictionaries identical; late-window statistics saved',flush=True)
