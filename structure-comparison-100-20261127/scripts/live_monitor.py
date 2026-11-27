from pathlib import Path
import time,subprocess,csv,json,datetime,re,shutil,hashlib
R=Path(__file__).resolve().parent
with (R/'resource-history.csv').open('w',buffering=1) as f:
 w=csv.writer(f);w.writerow(['UTC','case','free_bytes','container_memory_bytes','container_anon_bytes','solver_sum_RSS_KiB'])
 while not (R/'ALL_COMPLETE.txt').exists():
  n=(R/'active-case.txt').read_text().strip() if (R/'active-case.txt').exists() else 'none';free=shutil.disk_usage(R).free
  p=subprocess.run(['docker','exec','tbm-ramp-1121','bash','-lc',"cat /sys/fs/cgroup/memory.current; awk '$1==\"anon\"{print $2}' /sys/fs/cgroup/memory.stat; ps -eo comm,rss | awk '$1==\"simpleFoam\"{r+=$2}END{print r+0}'"],capture_output=True,text=True)
  if p.returncode==0:
   a=p.stdout.splitlines();w.writerow([datetime.datetime.now(datetime.timezone.utc).isoformat(),n,free,*a[:3]])
  if n in ['B00','C01','C02','I01','I02']:
   c=R/n;log=c/'log.simpleFoam-20-100'
   if log.exists() and re.search(r'^Time = 21\s*$',log.read_text(errors='replace'),re.M) and not (c/'initial-processor-duplicates-released.json').exists():
    # Time21 is printed only after createFields has loaded U,p,phi and turbulence fields from20 on every MPI rank.
    removed=[]
    for d in c.glob('processor[0-9]*'):
     p=d/'20'
     if p.exists():
      assert p.parent.parent==R/n and not p.is_symlink() and p.resolve().is_relative_to(c.resolve())
      removed.append(str(p));shutil.rmtree(p)
    (c/'initial-processor-duplicates-released.json').write_text(json.dumps(dict(paths=removed,only_new_redundant_copies=True,source20_untouched=True,trigger='Time21 after all initial fields loaded'),indent=2))
   if free<300*1024**2:
    # Stop calculation before storage exhaustion. No originals are removed.
    subprocess.run(['docker','exec','tbm-ramp-1121','bash','-lc',"for p in $(pgrep -x simpleFoam); do kill -STOP $p; done"],capture_output=True)
    (R/'LOW_DISK_PAUSED.json').write_text(json.dumps(dict(case=n,free_bytes=free,reason='Paused own solvers before disk exhaustion; originals preserved'),indent=2))
  time.sleep(5)
