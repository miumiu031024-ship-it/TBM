from pathlib import Path
import os,time,csv,signal,re,json,math,datetime,shutil
R=Path(__file__).resolve().parent;tmp=Path('/tmp/tbm-inlet-cases-20261127');binary='/tmp/tbm-foam-runtime2412/foam/platforms/linux64GccDPInt32Opt/bin/simpleFoam';out=R/'native-resource-history.csv';append=out.exists()
def workers(n):
 a=[]
 for p in Path('/proc').iterdir():
  if not p.name.isdigit():continue
  try:
   argv=(p/'cmdline').read_bytes().split(b'\0');args=[x.decode(errors='replace') for x in argv if x]
   if binary not in args or any(x.endswith('/orterun') for x in args):continue
   if str(tmp/n) not in args:continue
   rss=int((p/'statm').read_text().split()[1])*os.sysconf('SC_PAGE_SIZE');a.append((int(p.name),rss))
  except (OSError,ValueError,ProcessLookupError):pass
 return a
def health(n):
 c=R/n;log=c/'log.simpleFoam-0-100';s=log.read_text(errors='replace') if log.exists() else ''
 if not re.search(r'^Time = 21\s*$',s,re.M) or (c/'startup20-native-health.json').exists():return
 blocks=re.split(r'\nTime = ',s)[1:];a=[];complete=[]
 for b in blocks:
  t=int(b.splitlines()[0])
  if t>20:break
  solves=re.findall(r'Solving for (\w+), Initial residual = ([\deE+.-]+)',b);vals=[float(x) for _,x in solves];a.extend(vals);complete.append({'p','Ux','Uy','Uz','k','omega'}<=set(v for v,_ in solves))
 def last20(key):
  ps=list((tmp/n/'postProcessing'/key).glob('*/surfaceFieldValue.dat'));d={}
  for p in ps:
   for line in p.read_text().splitlines():
    if line and not line.startswith('#'):
     x=line.split();d[int(float(x[0]))]=float(x[1])
  return d[20]
 rho=746.200955901462;qi=-rho*sum(last20(f'inlet{i:02d}Flux') for i in range(1,19));qo=rho*sum(last20(f'outlet{i:02d}Flux') for i in range(1,19));pids=workers(n)
 good=len(complete)==20 and all(complete) and bool(a) and all(math.isfinite(v) for v in a) and abs(qi-.23)<1e-6 and abs(qo-qi)/.23<.1 and len(pids)==4 and sum(q[1] for q in pids)<24*1024**3
 result=dict(case=n,completed_iterations=20,all_twenty_iteration_equations_observed=len(complete)==20 and all(complete),all_initial_residuals_finite=all(math.isfinite(v) for v in a),inlet_kg_s=qi,outlet_kg_s=qo,global_mass_imbalance_percent=100*(qo-qi)/qi,native_worker_count=len(pids),summed_worker_RSS_GiB=sum(q[1] for q in pids)/1024**3,go_to100=good,note='Uninterrupted cold-start loop; health20 observed before completion of100. No convergence or design benefit inferred.')
 (c/'startup20-native-health.json').write_text(json.dumps(result,indent=2));print('HEALTH20',result,flush=True)
 if not good:
  for p,_ in pids:os.kill(p,signal.SIGSTOP)
  (R/'NATIVE_PAUSED.json').write_text(json.dumps(result,indent=2))
with out.open('a' if append else 'w',buffering=1) as f:
 w=csv.DictWriter(f,fieldnames=['UTC','case','free_bytes','container_memory_bytes','container_anon_bytes','solver_sum_RSS_KiB','execution_scope','tmp_free_bytes','host_cgroup_memory_bytes','host_cgroup_anon_bytes','host_shmem_bytes','native_worker_count']);w.writeheader() if not append else None
 while not (R/'NATIVE_INLETS_COMPLETE.txt').exists():
  n=(R/'active-case.txt').read_text().strip() if (R/'active-case.txt').exists() else 'none';a=workers(n) if n in ['I01','I02'] else [];stat={}
  try:stat={v[0]:int(v[1]) for line in Path('/sys/fs/cgroup/memory.stat').read_text().splitlines() if (v:=line.split())};memory=int(Path('/sys/fs/cgroup/memory.current').read_text())
  except OSError:memory=0
  free=shutil.disk_usage(R).free;tf=shutil.disk_usage('/tmp').free;w.writerow(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),case=n,free_bytes=free,container_memory_bytes=0,container_anon_bytes=0,solver_sum_RSS_KiB=sum(q[1] for q in a)//1024,execution_scope='host-native-identical-runtime',tmp_free_bytes=tf,host_cgroup_memory_bytes=memory,host_cgroup_anon_bytes=stat.get('anon',0),host_shmem_bytes=stat.get('shmem',0),native_worker_count=len(a)))
  if n in ['I01','I02']:
   health(n)
   if a and (free<300*1024**2 or tf<1024**3 or stat.get('anon',0)+stat.get('shmem',0)>28*1024**3):
    for p,_ in a:os.kill(p,signal.SIGSTOP)
    (R/'NATIVE_PAUSED.json').write_text(json.dumps(dict(case=n,reason='native workspace/tmpfs/memory reserve guard',workspace_free=free,tmp_free=tf,anon_and_shmem=stat.get('anon',0)+stat.get('shmem',0)),indent=2))
  time.sleep(5)
