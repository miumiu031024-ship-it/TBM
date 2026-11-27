from pathlib import Path
import subprocess,sys,datetime,re,json,hashlib
R=Path(__file__).resolve().parent
for n in ['B00','C01','C02']:
 c=R/n
 if (c/'analysis-complete.txt').exists():print('REUSE_COMPLETED100',n,flush=True);continue
 print('START_OR_RESUME',n,datetime.datetime.now(datetime.timezone.utc).isoformat(),flush=True)
 log=c/'log.simpleFoam-20-100';done=log.exists() and re.search(r'^Time = 100\s*$',log.read_text(),re.M) and re.search(r'^End\s*$',log.read_text(),re.M)
 if not done:
  p=subprocess.run(['docker','exec','tbm-ramp-1121','bash',str(R/'run_case.sh'),n,'prepare']);assert p.returncode==0,(n,'input preparation failed')
  with (c/'log.compress-mesh').open('w') as f:p=subprocess.run([sys.executable,str(R/'mesh_storage.py'),n],stdout=f,stderr=subprocess.STDOUT)
  assert p.returncode==0,(n,'new mesh compression failed')
  p=subprocess.run([sys.executable,str(R/'preflight.py'),n]);assert p.returncode==0,(n,'capacity gate failed')
  p=subprocess.run(['docker','exec','tbm-ramp-1121','bash',str(R/'run_case.sh'),n,'solve']);assert p.returncode==0,(n,'solver failed,retain data')
 print('SOLVER_DONE',n,flush=True)
 if list(c.glob('processor[0-9]*')):
  p=subprocess.run([sys.executable,str(R/'reconstruct_fields.py'),n]);assert p.returncode==0,(n,'field reconstruction failed')
 else:
  records=json.loads((c/'reconstructed-fields-validation.json').read_text());assert {'U','p','k','omega','nut','phi'}<=records.keys()
  for f,q in records.items():assert hashlib.sha256((c/'100'/(f+'.gz')).read_bytes()).hexdigest()==q['global_sha256']
 p=subprocess.run([sys.executable,str(R/'analyze_case.py'),n]);assert p.returncode==0,(n,'analysis failed')
(R/'STRUCTURES_COMPLETE.txt').write_text('B00 C01 C02 continued21..100. Original20 not recalculated or changed.\n');print('THREE_STRUCTURES_COMPLETE',flush=True)
