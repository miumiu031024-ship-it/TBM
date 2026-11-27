from pathlib import Path
import numpy as np,csv,json,sys,gzip
from scipy.spatial import cKDTree
R=Path(__file__).resolve().parent;O=Path('/workspace/TBM/structure-comparison-100-20261127');group=sys.argv[1] if len(sys.argv)>1 else 'structure'
models=['B00','C01','C02'] if group=='structure' else ['B00','I01','I02'];assert all((O/m/'summary100.json').exists() for m in models)
D=O if group=='structure' else O/'inlet-comparison';D.mkdir(exist_ok=True)
meta={q['name']:q for q in json.loads((R/'sampling/sampling-manifest.json').read_text())}
def save(p,rows):
 with p.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def classify(model,xyz):
 p=xyz*1000;left=-23.199977677315708;right=23.199999069163503;base=1 if model=='C01' else -1 if model=='C02' else 0
 a=np.radians(-base);b=np.radians(base);L=(p[:,0]-left)*np.cos(a)+p[:,1]*np.sin(a);Q=(p[:,0]-right)*np.cos(b)+p[:,1]*np.sin(b)
 return np.where(L<0,0,np.where(Q>0,2,1))
cache={};fixed={};labels={};xyz=np.load(R/'sampling/shell_r464.npy')
for m in models:
 paths=sorted((O/m/'surfaces').glob('shell_r464-*.npz'),key=lambda p:int(p.stem.split('-')[-1]));cache[m]={}
 for p in paths:
  t=int(p.stem.split('-')[-1]);z=np.load(p);cache[m][t]=dict(U=z['U'],p=z['p_kinematic'],valid=z['valid']);assert len(z['valid'])==len(xyz)
 tree=cKDTree(xyz)
 for td in (R/m/'postProcessing/primaryAndRoots').glob('*'):
  if not td.is_dir() or not td.name.replace('.','',1).isdigit():continue
  t=int(float(td.name))
  if t in cache[m]:continue
  ps=list(td.glob('shell_r464_p_U.xy.gz'))
  if not ps:continue
  with gzip.open(ps[0],'rt') as f:raw=np.loadtxt(f)
  dist,ids=tree.query(raw[:,:3]);assert dist.max()<5e-10
  counts=np.bincount(ids,minlength=len(xyz));aligned=np.full((len(xyz),4),np.nan);sums=np.zeros_like(aligned)
  for k in range(4):np.add.at(sums[:,k],ids,raw[:,k+3])
  valid=counts>0;aligned[valid]=sums[valid]/counts[valid,None];cache[m][t]=dict(U=aligned[:,1:4],p=aligned[:,0],valid=valid)
 assert 50 in cache[m] and 100 in cache[m]
 fixed[m]=np.logical_and.reduce([z['valid'] for z in cache[m].values()]);labels[m]=classify(m,xyz)
common=np.logical_and.reduce([fixed[m] for m in models]);(D/'common-masks').mkdir(exist_ok=True)
np.savez_compressed(D/'common-masks/shell_r464.npz',common=common,**{m+'_own':fixed[m] for m in models})
area_rows=[];sample_rows=[];iou_rows=[];weight=meta['shell_r464']['equal_point_area_mm2'];region_names=['Water_Xminus','Water_Center','Water_Xplus']
for region in [-1,0,1,2]:
 name='ALL' if region==-1 else region_names[region];cm=common.copy()
 if region!=-1:cm&=np.logical_and.reduce([labels[m]==region for m in models])
 for m in models:
  own=fixed[m] if region==-1 else fixed[m]&(labels[m]==region)
  for t,z in cache[m].items():
   u=np.linalg.norm(z['U'],axis=1)
   for label,mask in [('model_water',own),('common_water',cm)]:
    row=dict(model=m,iteration=t,region=name,mask=label,water_area_mm2=float(mask.sum()*weight),points=int(mask.sum()))
    for th,tag in [(.2,'0p2'),(.5,'0p5')]:
     low=mask&(u<th);row[f'low_area_lt_{tag}_mm2']=float(low.sum()*weight);row[f'low_fraction_lt_{tag}_percent']=float(100*low.sum()/mask.sum())
    area_rows.append(row)
  u50=np.linalg.norm(cache[m][50]['U'],axis=1);u100=np.linalg.norm(cache[m][100]['U'],axis=1);a=cm&(u50<.5);b=cm&(u100<.5);union=(a|b).sum();iou_rows.append(dict(model=m,region=name,common_low_mask_IoU50_100=float((a&b).sum()/union) if union else 1,area50_mm2=float(a.sum()*weight),area100_mm2=float(b.sum()*weight)))
  for label,mask in [('model_water',own),('common_water',cm)]:
   u=np.linalg.norm(cache[m][100]['U'],axis=1);lo=mask&(u<.5);half=np.arange(len(mask))%2==0
   full=100*lo.sum()/mask.sum();sparse=100*(lo&half).sum()/(mask&half).sum();sample_rows.append(dict(model=m,region=name,mask=label,full100k_fraction_percent=float(full),subset50k_fraction_percent=float(sparse),difference_percentage_points=float(sparse-full),note='Surface quadrature sensitivity only, NOT mesh independence'))
save(D/'low-speed-area-history.csv',area_rows);save(D/'low-mask-migration50-100.csv',iou_rows);save(D/'surface-quadrature-sensitivity.csv',sample_rows)
endpoint=[r for r in area_rows if r['iteration']==100];save(D/'low-speed-area100.csv',endpoint)
summaries={m:json.loads((O/m/'summary100.json').read_text()) for m in models};hists={m:list(csv.DictReader((O/m/'boundary-history.csv').open())) for m in models};hists={m:{int(float(q['iteration'])):{k:float(v) for k,v in q.items()} for q in rows} for m,rows in hists.items()}
comparisons=[]
for m in models[1:]:
 for region in ['ALL',*region_names]:
  x={r['iteration']:r for r in area_rows if r['model']==m and r['region']==region and r['mask']=='common_water'};b={r['iteration']:r for r in area_rows if r['model']=='B00' and r['region']==region and r['mask']=='common_water'}
  times=sorted(set(x)&set(b));times=[t for t in times if 50<=t<=100];a=np.array([x[t]['low_fraction_lt_0p5_percent']-b[t]['low_fraction_lt_0p5_percent'] for t in times])
  comparisons.append(dict(model=m,metric='low_fraction_lt_0p5_percentage_points',region=region,comparison='paired iterations50..100 against B00,common-region water mask',endpoint_difference=x[100]['low_fraction_lt_0p5_percent']-b[100]['low_fraction_lt_0p5_percent'],window_median_difference=float(np.median(a)),window_min_difference=float(a.min()),window_max_difference=float(a.max()),window_direction='lower at every saved point' if a.max()<0 else 'higher at every saved point' if a.min()>0 else 'sign changes or tie'))
 for region in region_names:
  a=np.array([hists[m][t][region+'_spread_percent']-hists['B00'][t][region+'_spread_percent'] for t in range(50,101)])
  comparisons.append(dict(model=m,metric='outlet_spread_percentage_points',region=region,comparison='paired iterations50..100 against B00',endpoint_difference=float(a[-1]),window_median_difference=float(np.median(a)),window_min_difference=float(a.min()),window_max_difference=float(a.max()),window_direction='lower at every saved point' if a.max()<0 else 'higher at every saved point' if a.min()>0 else 'sign changes or tie'))
 a=np.array([hists[m][t]['total_pressure_loss_Pa']-hists['B00'][t]['total_pressure_loss_Pa'] for t in range(50,101)])
 comparisons.append(dict(model=m,metric='total_pressure_loss_Pa',region='ALL',comparison='paired iterations50..100 against B00',endpoint_difference=float(a[-1]),window_median_difference=float(np.median(a)),window_min_difference=float(a.min()),window_max_difference=float(a.max()),window_direction='lower at every saved point' if a.max()<0 else 'higher at every saved point' if a.min()>0 else 'sign changes or tie'))
save(D/'paired-differences-against-B00.csv',comparisons)
metrics=[]
for m in models:
 s=summaries[m];last=s['final_boundary'];tail=[hists[m][t] for t in range(50,101)];low=next(q for q in endpoint if q['model']==m and q['region']=='ALL' and q['mask']=='common_water')
 row=dict(model=m,iteration=100,left_spread_percent=last['Water_Xminus_spread_percent'],center_spread_percent=last['Water_Center_spread_percent'],right_spread_percent=last['Water_Xplus_spread_percent'],left_OUT06_minus_OUT01_g_s=(last['outlet06_kg_s']-last['outlet01_kg_s'])*1000,right_OUT13_minus_OUT18_g_s=(last['outlet13_kg_s']-last['outlet18_kg_s'])*1000,common_low_area_lt0p5_mm2=low['low_area_lt_0p5_mm2'],common_low_fraction_lt0p5_percent=low['low_fraction_lt_0p5_percent'],total_pressure_loss_Pa=last['total_pressure_loss_Pa'],static_pressure_difference_Pa=last['static_pressure_difference_Pa'],global_mass_imbalance_percent=last['net_imbalance_percent'],max_outlet_window_range_percent=max(q['window50_100_range_percent'] for q in s['outlet_statistics']),window_pressure_range_percent=100*(max(q['total_pressure_loss_Pa'] for q in tail)-min(q['total_pressure_loss_Pa'] for q in tail))/abs(np.median([q['total_pressure_loss_Pa'] for q in tail])),model_not_convergence_validated=True)
 metrics.append(row)
save(D/'comparison100.csv',metrics);(D/'comparison-summary.json').write_text(json.dumps(dict(models=models,metrics=metrics,paired_differences=comparisons,area_definition='Equal-area Fibonacci hemisphere sampling r46.4mm. Common masks intersect model and iteration-valid water regions. Main speed threshold0.5m/s;0.2m/s sensitivity. Window is numerical iterations, not physical time.',E01_E02_on_hold=True),indent=2,ensure_ascii=False));print(group,'comparison metrics prepared',metrics,flush=True)
