from pathlib import Path
import sys,re,csv,json,gzip,hashlib,numpy as np
from scipy.spatial import cKDTree
from foam_io import boundary_field,bytes_field,internal_field
R=Path(__file__).resolve().parent;O=Path('/workspace/TBM/structure-comparison-100-20261127');rho=746.200955901462;n=sys.argv[1];C=R/n;D=O/n;D.mkdir(exist_ok=True)
def csvsave(p,rows):
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def monitor(key):
 out={};area=None
 for root in ['baseline20-postProcessing','postProcessing']:
  for p in (C/root/key).glob('*/surfaceFieldValue.dat'):
   text=p.read_text();m=re.search(r'#\s*Area\s*:\s*([\deE+.-]+)',text)
   if m:area=float(m.group(1))
   for line in text.splitlines():
    if line and not line.startswith('#'):
     a=line.split();out[int(float(a[0]))]=float(a[1])
 return out,area
mon={};areas={}
for side in ['inlet','outlet']:
 for j in range(1,19):
  p=f'{side}{j:02d}'
  for tag in ['Flux','Pressure','TotalPressure']:
   a,area=monitor(p+tag);assert 20 in a and 100 in a,(n,p,tag,sorted(a));mon[p+tag]=a
   if area is not None:areas[p]=area
oldpath=Path('/workspace/TBM/mesh-repair-pilot-20261125')/n/'boundary-history20.csv'
# I cases later use their own cold-start1..100 monitors, not the baseline original history.
history=[]
if n in ['B00','C01','C02']:
 old=list(csv.DictReader(oldpath.open()))
 for q in old:
  if int(q['iteration'])>=20:continue
  row={k:float(v) for k,v in q.items()};history.append(row)
for t in range(1 if n.startswith('I') else 20,101):
 assert all(t in a for a in mon.values()),(n,t,'monitor missing')
 qi=np.array([-mon[f'inlet{j:02d}Flux'][t]*rho for j in range(1,19)]);qo=np.array([mon[f'outlet{j:02d}Flux'][t]*rho for j in range(1,19)])
 pin=rho*np.average([mon[f'inlet{j:02d}Pressure'][t] for j in range(1,19)],weights=[areas[f'inlet{j:02d}'] for j in range(1,19)])
 pout=rho*np.average([mon[f'outlet{j:02d}Pressure'][t] for j in range(1,19)],weights=[areas[f'outlet{j:02d}'] for j in range(1,19)])
 ptin=np.average([mon[f'inlet{j:02d}TotalPressure'][t] for j in range(1,19)],weights=qi);ptout=np.average([mon[f'outlet{j:02d}TotalPressure'][t] for j in range(1,19)],weights=qo)
 row=dict(iteration=t,inlet_kg_s=float(qi.sum()),outlet_kg_s=float(qo.sum()),net_imbalance_kg_s=float(qo.sum()-qi.sum()),net_imbalance_percent=float(100*(qo.sum()-qi.sum())/qi.sum()),inlet_mean_static_Pa=float(pin),outlet_mean_static_Pa=float(pout),static_pressure_difference_Pa=float(pin-pout),inlet_flux_weighted_total_Pa=float(ptin),outlet_flux_weighted_total_Pa=float(ptout),total_pressure_loss_Pa=float(ptin-ptout),nominal_hydraulic_power_W=float(.23/rho*(ptin-ptout)))
 for k,label in enumerate(['Water_Xminus','Water_Center','Water_Xplus']):
  s=slice(6*k,6*k+6);row[label+'_imbalance_percent']=float(100*(qo[s].sum()-qi[s].sum())/qi[s].sum());row[label+'_spread_percent']=float(100*np.ptp(qo[s])/qo[s].mean());row[label+'_CV_percent']=float(100*qo[s].std()/qo[s].mean())
  ids=range(6*k+1,6*k+7)
  pti=np.average([mon[f'inlet{j:02d}TotalPressure'][t] for j in ids],weights=qi[s]);pto=np.average([mon[f'outlet{j:02d}TotalPressure'][t] for j in ids],weights=qo[s]);row[label+'_total_pressure_loss_Pa']=float(pti-pto)
  psi=rho*np.average([mon[f'inlet{j:02d}Pressure'][t] for j in ids],weights=[areas[f'inlet{j:02d}'] for j in ids]);pso=rho*np.average([mon[f'outlet{j:02d}Pressure'][t] for j in ids],weights=[areas[f'outlet{j:02d}'] for j in ids]);row[label+'_static_pressure_difference_Pa']=float(psi-pso)
 row.update({f'outlet{j:02d}_kg_s':float(q) for j,q in enumerate(qo,1)});history.append(row)
keys=list(history[-1]);history=[{k:q.get(k,float('nan')) for k in keys} for q in history];csvsave(D/'boundary-history.csv',history)
log=(C/('log.simpleFoam-0-100' if n.startswith('I') else 'log.simpleFoam-20-100')).read_text();assert re.findall(r'^Time = (\d+)',log,re.M)==list(map(str,range(1 if n.startswith('I') else 21,101)));assert '\nEnd\n' in log
res=[]
for block in re.split(r'\nTime = ',log)[1:]:
 t=int(block.splitlines()[0]);row=dict(iteration=t)
 for v,x,y,z in re.findall(r'Solving for (\w+), Initial residual = ([\deE+.-]+), Final residual = ([\deE+.-]+), No Iterations (\d+)',block):
  row.setdefault(v,float(x));row.setdefault(v+'_linear_final',float(y));row.setdefault(v+'_linear_iterations',int(z))
 assert all(k in row for k in ['p','Ux','Uy','Uz','k','omega']);res.append(row)
csvsave(D/'residuals.csv',res)
tail=[q for q in history if q['iteration']>=50];outstats=[]
for j in range(1,19):
 x=np.array([q[f'outlet{j:02d}_kg_s'] for q in tail]);outstats.append(dict(outlet=f'OUT{j:02d}',iteration100_kg_s=history[-1][f'outlet{j:02d}_kg_s'],window50_100_median_kg_s=float(np.median(x)),window50_100_min_kg_s=float(x.min()),window50_100_max_kg_s=float(x.max()),window50_100_range_percent=float(100*np.ptp(x)/x.mean())))
csvsave(D/'18-outlet-statistics.csv',outstats)
# Ignore sign changes inside a +/-0.01 g/s numerical tie band.
flips=[];pairhist=[]
for region,a,b in [('left',1,6),('right',18,13)]:
 last=None
 for h in history:
  d=h[f'outlet{b:02d}_kg_s']-h[f'outlet{a:02d}_kg_s'];sgn=1 if d>1e-5 else -1 if d<-1e-5 else 0
  pairhist.append(dict(iteration=int(h['iteration']),region=region,difference_definition=f'OUT{b:02d}-OUT{a:02d}',difference_kg_s=d,sign_with_0p01_gs_tie_band=sgn))
  if sgn:
   if last and sgn!=last[1]:flips.append(dict(region=region,from_iteration=last[0],to_iteration=int(h['iteration']),from_sign=last[1],to_sign=sgn))
   last=(int(h['iteration']),sgn)
raw_crossings=[]
for region in ['left','right']:
 previous=None
 for h in [q for q in pairhist if q['region']==region]:
  rawsign=1 if h['difference_kg_s']>0 else -1 if h['difference_kg_s']<0 else 0
  if rawsign:
   if previous and rawsign!=previous[1]:raw_crossings.append(dict(region=region,from_iteration=previous[0],to_iteration=h['iteration'],difference_at_to_kg_s=h['difference_kg_s'],within_0p01_gs_tie_band=abs(h['difference_kg_s'])<=1e-5))
   previous=(h['iteration'],rawsign)
(D/'selected-outlet-zero-crossings.json').write_text(json.dumps(raw_crossings,indent=2))
csvsave(D/'selected-outlet-difference-history.csv',pairhist);(D/'selected-outlet-rank-flips.json').write_text(json.dumps(flips,indent=2))
allflips=[]
for region,start in [('left',1),('center',7),('right',13)]:
 for a in range(start,start+6):
  for b in range(a+1,start+6):
   last=None
   for h in history:
    d=h[f'outlet{b:02d}_kg_s']-h[f'outlet{a:02d}_kg_s'];sgn=1 if d>1e-5 else -1 if d<-1e-5 else 0
    if sgn:
     if last and sgn!=last[1]:allflips.append(dict(region=region,pair=f'OUT{b:02d}-OUT{a:02d}',from_iteration=last[0],to_iteration=int(h['iteration'])))
     last=(int(h['iteration']),sgn)
(D/'all-within-region-rank-flips.json').write_text(json.dumps(allflips,indent=2))
# Read native sampled surface data; coordinates and weights are fixed before runs.
meta=json.loads((R/'sampling/sampling-manifest.json').read_text());surface_rows=[];lookup_validation=[]
(D/'surfaces').mkdir(exist_ok=True)
for g in meta:
 name=g['name'];xyz=np.load(R/'sampling'/(name+'.npy'));tree=cKDTree(xyz);found={}
 for root in ['baseline20-postProcessing','postProcessing']:
  fn='primaryAndRoots' if name=='shell_r464' or name.startswith('root_') else 'auxiliaryShells'
  for d in (C/root/fn).glob('*'):
   if not d.is_dir() or not d.name.replace('.','',1).isdigit():continue
   t=int(float(d.name));paths=list(d.glob(name+'_p_U.xy.gz'));assert len(paths)<=1
   if paths:found[t]=paths[0]
 assert 100 in found and (20 in found or (n.startswith('I') and name.startswith('shell_r4') and name!='shell_r464')),(name,found)
 for t,path in sorted(found.items()):
  with gzip.open(path,'rt') as f:a=np.loadtxt(f)
  a=np.atleast_2d(a);assert a.shape[1]==7,(path,a.shape)
  dist,ids=tree.query(a[:,:3]);assert dist.max()<5e-10,(name,float(dist.max()))
  aligned=np.full((len(xyz),4),np.nan);counts=np.bincount(ids,minlength=len(xyz));sums=np.zeros_like(aligned)
  for col in range(4):np.add.at(sums[:,col],ids,a[:,col+3])
  valid=counts>0;aligned[valid]=sums[valid]/counts[valid,None];assert np.isfinite(aligned[valid]).all()
  lookup_validation.append(dict(set=name,iteration=t,points_requested=len(xyz),points_found=int(valid.sum()),duplicated_rows=int(len(ids)-valid.sum()),max_coordinate_error_m=float(dist.max())))
  speed=np.linalg.norm(aligned[:,1:4],axis=1);row=dict(set=name,iteration=t,valid_points=int(valid.sum()),sampled_area_mm2=float(valid.sum()*g['equal_point_area_mm2']),mean_speed_m_s=float(np.nanmean(speed)))
  for threshold in [.2,.5]:
   low=valid&(speed<threshold);row[f'area_lt_{threshold}_mm2']=float(low.sum()*g['equal_point_area_mm2']);row[f'fraction_lt_{threshold}_percent']=float(100*low.sum()/valid.sum())
  surface_rows.append(row)
  # Endpoint raw samples retained in portable NPZ; full compressed native sample history remains in scratch case.
  if t in [20,100]:np.savez_compressed(D/'surfaces'/f'{name}-{t}.npz',p_kinematic=aligned[:,0],U=aligned[:,1:4],valid=valid)
 csvsave(D/'surface-sampling-history.csv',surface_rows)
(D/'sample-location-validation.json').write_text(json.dumps(lookup_validation,indent=2))
# Independent endpoint check of native phi and total pressure using saved U,p,phi boundary arrays.
# Cache boundary tails once, avoiding repeated decompression of full5M-cell fields.
tails={f:bytes_field(C/'100'/f).split(b'boundaryField',1)[1] for f in ['U','p','phi']}
patchinfo={name:(int(nf),int(sf)) for name,nf,sf in re.findall(r'(\w+)\s*\{[^{}]*?nFaces\s+(\d+);[^{}]*?startFace\s+(\d+);[^{}]*?\}',(C/'constant/polyMesh/boundary').read_text())}
ownerbytes=(C/'constant/polyMesh/owner').read_bytes();om=re.search(rb'\n\s*(\d+)\s*\(',ownerbytes);owners=np.frombuffer(ownerbytes,dtype='<i4',offset=om.end(),count=int(om.group(1)))
pInternal=internal_field(C/'100/p')
def patch_value(f,name):
 m=re.search(rb'\b'+name.encode()+rb'\s*\{([^{}]*?)\}',tails[f],re.S);assert m,(f,name)
 block=m.group(1);v=re.search(rb'\bvalue\s+nonuniform\s+List<(scalar|vector)>\s+(\d+)\s*\(',block)
 if v:
  nn=int(v.group(2));cc=3 if v.group(1)==b'vector' else 1;z=block[v.end():];end=re.search(rb'\n\s*\)\s*;',z);assert end
  a=np.fromstring(z[:end.start()].replace(b'(',b' ').replace(b')',b' ').decode(),sep=' ');assert len(a)==nn*cc
  return a.reshape(-1,cc) if cc==3 else a
 v=re.search(rb'\bvalue\s+uniform\s+(\([^;]*\)|[^;]+);',block)
 if v is None:
  assert f=='p' and b'zeroGradient' in block,(f,name,block[:200])
  nf,sf=patchinfo[name];return pInternal[owners[sf:sf+nf]]
 a=np.fromstring(v.group(1).replace(b'(',b' ').replace(b')',b' ').decode(),sep=' ');return a.reshape(1,3) if len(a)==3 else a
boundary_checks=[]
for side in ['inlet','outlet']:
 for j in range(1,19):
  name=f'{side}{j:02d}';phi=patch_value('phi',name);u=patch_value('U',name);p=patch_value('p',name);nf=patchinfo[name][0]
  if phi.size==1:phi=np.full(nf,float(phi[0]))
  pt=rho*(p+.5*np.sum(u*u,axis=-1));q=float(phi.sum());ptmean=float(np.sum(phi*pt)/q)
  qerr=q-mon[name+'Flux'][100];pterr=ptmean-mon[name+'TotalPressure'][100]
  assert abs(qerr)<1e-10,(name,'flux mismatch',qerr)
  assert abs(pterr)<1e-3,(name,'total pressure monitor mismatch or time lag',pterr)
  boundary_checks.append(dict(patch=name,native_net_kg_s=q*rho,native_forward_kg_s=float(np.maximum(phi,0).sum()*rho),native_reverse_kg_s=float(-np.minimum(phi,0).sum()*rho),native_total_pressure_Pa=ptmean,monitor_phi_error_m3_s=qerr,monitor_total_pressure_error_Pa=pterr))
csvsave(D/'native-boundary-validation100.csv',boundary_checks)
source_stats=json.loads((C/'reconstructed-fields-validation.json').read_text());mem=list(csv.DictReader((R/('native-resource-history.csv' if n.startswith('I') else 'resource-history.csv')).open()));mem=[q for q in mem if q['case']==n and int(q['solver_sum_RSS_KiB'])>0]
summary=dict(model=n,iterations_continued=list(range(1 if n.startswith('I') else 21,101)),completed_iteration=100,normal_end=True,native_fields_validated=source_stats,final_boundary=history[-1],last_window_start=50,last_window_end=100,outlet_statistics=outstats,selected_pair_rank_flips=flips,selected_pair_raw_zero_crossings=raw_crossings,all_pair_flip_count=len(allflips),final_initial_residuals={k:res[-1][k] for k in ['p','Ux','Uy','Uz','k','omega']},window_total_pressure_loss_Pa=dict(median=float(np.median([q['total_pressure_loss_Pa'] for q in tail])),minimum=min(q['total_pressure_loss_Pa'] for q in tail),maximum=max(q['total_pressure_loss_Pa'] for q in tail)),solver_time=(C/'solver-time.txt').read_text().strip(),sampled_peak_solver_sum_RSS_GiB=max(float(q['solver_sum_RSS_KiB'])/1024**2 for q in mem),sampled_min_free_GiB=min(float(q['free_bytes'])/1024**3 for q in mem),sampling_coordinate_validation_passed=True,native_total_pressure_and_phi_verified=True,converged_not_assumed=True,design_improvement_not_established=True)
m=json.loads((C/'case-metadata.json').read_text());m.update(CFD_executed_this_stage=True,completed_steady_iterations=100,continued_iterations=list(range(1 if n.startswith('I') else 21,101)),flow_solver_executed=True)
if 'pilot' in m:m['source20_pilot']=m.pop('pilot')
(C/'case-metadata.json').write_text(json.dumps(m,indent=2))
(D/'summary100.json').write_text(json.dumps(summary,indent=2));(C/'analysis-complete.txt').write_text('Native100, monitors and surface samples validated. Original20 untouched.\n');print(n,'ANALYSIS100 COMPLETE, flips',flips,'endpoint DeltaPt',history[-1]['total_pressure_loss_Pa'],flush=True)
