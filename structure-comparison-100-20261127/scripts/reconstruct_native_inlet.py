from pathlib import Path
import sys,subprocess,hashlib,shutil,json,numpy as np,re
from foam_io import internal_field
R=Path(__file__).resolve().parent;n=sys.argv[1];assert n in ['I01','I02'];c=R/n;T=Path('/tmp/tbm-inlet-cases-20261127')/n
assert not (c/'100').exists();assert len(list(T.glob('processor[0-9]*')))==4
with (c/'log.reconstruct100-native').open('w') as f:p=subprocess.run(['bash',str(R/'native_foam.sh'),'reconstructPar','-case',str(T),'-time','100','-noFunctionObjects'],stdout=f,stderr=subprocess.STDOUT)
assert p.returncode==0 and '\nEnd\n' in (c/'log.reconstruct100-native').read_text()
with (c/'constant/polyMesh/owner').open('rb') as f:ncells=int(re.search(rb'nCells:(\d+)',f.read(1500)).group(1))
with (c/'constant/polyMesh/neighbour').open('rb') as f:ninternal=int(re.search(rb'\n\s*(\d+)\s*\(',f.read(1500)).group(1))
records={};fields={p.name.removesuffix('.gz') for p in (T/'100').iterdir() if p.is_file()};assert {'U','p','phi','k','omega','nut'}<=fields
for field in sorted(fields):
 a=internal_field(T/'100'/field);assert np.isfinite(a).all()
 if field in ['U','p','k','omega','nut']:assert len(a)==ncells
 if field=='phi':assert len(a)==ninternal
 if field in ['k','omega']:assert a.min()>0
 if field=='nut':assert a.min()>=0
 path=T/'100'/(field+'.gz');assert path.exists();rec=dict(global_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),min=float(a.min()),max=float(a.max()),internal_count=len(a),all_finite=True,source_temporary_case=str(T))
 if field=='U':rec['max_speed_m_s']=float(np.linalg.norm(a,axis=1).max())
 records[field]=rec
need=sum(p.stat().st_size for d in ['100','postProcessing'] for p in (T/d).rglob('*') if p.is_file());assert shutil.disk_usage(R).free>need+300*1024**2,'Retain all temporary outputs; need more permanent space before copy'
checks=[]
for d in ['100','postProcessing']:
 assert not (c/d).exists();shutil.copytree(T/d,c/d)
 for p in (T/d).rglob('*'):
  if p.is_file():
   target=c/p.relative_to(T);h=hashlib.sha256(p.read_bytes()).hexdigest();assert hashlib.sha256(target.read_bytes()).hexdigest()==h;checks.append(dict(path=str(p.relative_to(T)),bytes=p.stat().st_size,sha256=h))
(c/'reconstructed-fields-validation.json').write_text(json.dumps(records,indent=2));(c/'tmp-to-workspace-copy-verification.json').write_text(json.dumps(dict(all_copied_files_SHA256_match=True,files=checks,permanent_native100=str(c/'100'),temporary_source=str(T),full_native_fields_retained=True),indent=2));print(n,'native100 reconstructed and all final fields/samples copied with SHA verification',flush=True)
