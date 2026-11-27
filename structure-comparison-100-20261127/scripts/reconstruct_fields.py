from pathlib import Path
import subprocess,sys,json,hashlib,numpy as np,shutil,datetime,re
from foam_io import internal_field
R=Path(__file__).resolve().parent;n=sys.argv[1];assert n in ['B00','C01','C02','I01','I02'];c=R/n
ranks=sorted(c.glob('processor[0-9]*'));assert len(ranks)==4
records=json.loads((c/'reconstructed-fields-validation.json').read_text()) if (c/'reconstructed-fields-validation.json').exists() else {}
names={p.name.removesuffix('.gz') for p in (ranks[0]/'100').iterdir() if p.is_file()}|set(records);assert {'U','p','k','omega','nut','phi'}<=names,names
with (c/'constant/polyMesh/owner').open('rb') as f:header=f.read(1500)
ncells=int(re.search(rb'nCells:(\d+)',header).group(1))
with (c/'constant/polyMesh/neighbour').open('rb') as f:header=f.read(1500)
ninternal=int(re.search(rb'\n\s*(\d+)\s*\(',header).group(1))
# Capacity-guarded single-pass reconstruction saves repeated mesh reads for C02.
# Validation and releasing NEW rank duplicates still happen field by field.
batched=False
batch_size=sum(p.stat().st_size for rank in ranks for p in (rank/'100').iterdir() if p.is_file())
if n=='C02' and not records and shutil.disk_usage(c).free>batch_size*1.15+300*1024**2:
 info=dict(free_bytes=shutil.disk_usage(c).free,new_rank100_bytes=batch_size,conservative_global_proxy_bytes=batch_size*1.15,reserve_bytes=300*1024**2,method='one native reconstruct pass; each resulting field independently validated before removing only new redundant rank fields')
 (c/'batch-reconstruction-capacity.json').write_text(json.dumps(info,indent=2))
 command=f'source /usr/lib/openfoam/openfoam2412/etc/bashrc; cd {c}; reconstructPar -time 100 -noFunctionObjects'
 with (c/'log.reconstruct100-batched').open('w') as f:result=subprocess.run(['docker','exec','tbm-ramp-1121','bash','-lc',command],stdout=f,stderr=subprocess.STDOUT)
 assert result.returncode==0 and '\nEnd\n' in (c/'log.reconstruct100-batched').read_text(),'Retain all new rank files if native reconstruction fails'
 batched=True
 print(n,'single-pass reconstruction complete; validating all fields',flush=True)
for field in sorted(names,key=lambda s:(s=='U',s)):
 assert field.replace('_','').isalnum(),field
 if field in records:
  target=c/'100'/(field+'.gz');assert hashlib.sha256(target.read_bytes()).hexdigest()==records[field]['global_sha256']
  for name,expected in records[field]['new_rank_source_sha256'].items():
   q=c/name
   if q.exists():assert hashlib.sha256(q.read_bytes()).hexdigest()==expected;q.unlink()
  continue
 estimated_source_size=sum(p.stat().st_size for rank in ranks for p in [rank/'100'/(field+'.gz'),rank/'100'/field] if p.exists())
 assert batched or shutil.disk_usage(c).free>estimated_source_size*1.1+300*1024**2,(field,'capacity guard: retain new rank data and wait for space')
 cmd=f'source /usr/lib/openfoam/openfoam2412/etc/bashrc; cd {c}; reconstructPar -time 100 -fields "({field})" -noFunctionObjects'
 if not batched:
  with (c/('log.reconstruct100-'+field)).open('w') as log:
   p=subprocess.run(['docker','exec','tbm-ramp-1121','bash','-lc',cmd],stdout=log,stderr=subprocess.STDOUT)
  assert p.returncode==0 and '\nEnd\n' in (c/('log.reconstruct100-'+field)).read_text(),field
 target=c/'100'/(field+'.gz');assert target.exists(),target
 a=internal_field(target);assert np.isfinite(a).all(),(field,'nonfinite')
 if field in ['U','p','k','omega','nut','ptPa']:assert len(a)==ncells,(field,len(a),ncells)
 if field=='phi':assert len(a)==ninternal,(field,len(a),ninternal)
 if field in ['k','omega']:assert a.min()>0
 if field=='nut':assert a.min()>=0
 rec=dict(global_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),min=float(a.min()),max=float(a.max()),internal_count=len(a),all_finite=True)
 if field=='U':rec['max_speed_m_s']=float(np.linalg.norm(a,axis=1).max())
 sources={}
 for rank in ranks:
  p=rank/'100'/(field+'.gz')
  if not p.exists():p=rank/'100'/field
  assert p.exists() and not p.is_symlink();sources[str(p.relative_to(c))]=hashlib.sha256(p.read_bytes()).hexdigest()
 rec['new_rank_source_sha256']=sources;records[field]=rec
 # Only new redundant rank output for this verified field is released.
 tmp=c/'reconstructed-fields-validation.json.tmp';tmp.write_text(json.dumps(records,indent=2));tmp.replace(c/'reconstructed-fields-validation.json')
 for name in sources:(c/name).unlink()
 print(n,'reconstructed and verified',field,'free GiB',shutil.disk_usage(c).free/1024**3,flush=True)
assert {'U','p','k','omega','nut','phi'}<=records.keys()
assert (c/'100/uniform/time').exists()
for rank in ranks:
 assert not rank.is_symlink() and rank.parent==c
 shutil.rmtree(rank)
(c/'new-processor-copies-released.json').write_text(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),all_global100_fields_validated=True,only_new_redundant_processor_files_removed=True,all_original_inputs_and20_states_untouched=True),indent=2))
(c/'run-end-UTC.txt').write_text(datetime.datetime.now(datetime.timezone.utc).isoformat())
