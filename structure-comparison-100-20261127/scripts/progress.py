from pathlib import Path
import re,json,shutil,datetime,csv
R=Path(__file__).resolve().parent;r=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),free_GiB=round(shutil.disk_usage(R).free/1024**3,3));r['cases']={}
for m in ['B00','C01','C02','I01','I02']:
 c=R/m;log=c/'log.simpleFoam-20-100'
 if not log.exists():r['cases'][m]='not started';continue
 s=log.read_text(errors='replace');t=re.findall(r'^Time = (\d+)',s,re.M);ex=re.findall(r'ExecutionTime = ([\d.]+) s  ClockTime = ([\d.]+) s',s);q=dict(current_iteration=int(t[-1]) if t else None,last_clock_s=float(ex[-1][1]) if ex else None,normal_end='\nEnd\n' in s,analysis_complete=(c/'analysis-complete.txt').exists(),fatal=bool(re.search(r'FOAM FATAL|^Floating point exception|sigFpe::sigHandler',s,re.M)))
 for name in ['inlet01Pressure','outlet01Flux','outlet06Flux']:
  p=list((c/'postProcessing'/name).glob('*/surfaceFieldValue.dat'))
  if p:
   a=[x.split() for x in p[0].read_text().splitlines() if x and not x.startswith('#')]
   if a:q[name]=a[-1]
 r['cases'][m]=q
print(json.dumps(r,indent=2))
