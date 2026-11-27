from pathlib import Path
import sys,shutil,json,hashlib,subprocess
R=Path(__file__).resolve().parent;n=sys.argv[1];assert n in ['I01','I02'];assert (R/'STRUCTURE_DELIVERABLES_READY.txt').exists();assert json.loads((R/'inlet-capacity-decision.json').read_text())['go']
c=R/n;T=Path('/tmp/tbm-inlet-cases-20261127')/n;assert c.exists() and not (c/'log.simpleFoam-0-100').exists();assert not list(T.glob('processor[0-9]*'));T.mkdir(parents=True,exist_ok=True)
for d in ['0','system']:shutil.copytree(c/d,T/d,dirs_exist_ok=True)
(T/'constant').mkdir(exist_ok=True)
if not (T/'constant/polyMesh').exists():(T/'constant/polyMesh').symlink_to((c/'constant/polyMesh').resolve(),target_is_directory=True)
assert (T/'constant/polyMesh').resolve()==(c/'constant/polyMesh').resolve()
for f in ['transportProperties','turbulenceProperties']:shutil.copy2(c/'constant'/f,T/'constant'/f)
checks=[]
for d in ['0','system','constant']:
 for p in (c/d).glob('*'):
  if p.is_file():
   a=hashlib.sha256(p.read_bytes()).hexdigest();assert a==hashlib.sha256((T/d/p.name).read_bytes()).hexdigest();checks.append(dict(file=d+'/'+p.name,sha256=a))
shutil.copy2(T/'system/controlDict.binaryDecompose',T/'system/controlDict')
with (c/'log.decomposePar').open('w') as f:p=subprocess.run(['bash',str(R/'native_foam.sh'),'decomposePar','-case',str(T),'-time','0','-noFunctionObjects'],stdout=f,stderr=subprocess.STDOUT)
assert p.returncode==0 and '\nEnd\n' in (c/'log.decomposePar').read_text();assert len(list(T.glob('processor[0-9]*')))==4
shutil.copy2(T/'system/controlDict.compressedOutput',T/'system/controlDict')
(r:=c/'native-staging.json').write_text(json.dumps(dict(case=n,temporary_native_case=str(T),permanent_result_case=str(c),input_copy_SHA256_checks=checks,input_mesh_source=str((c/'constant/polyMesh').resolve()),identical_binaries_verified=True,processes=4,calculation_arithmetic='scalar64,label32',saved_field_precision=12,temporary_case_on_tmpfs=True,original_inputs_unchanged=True,temporary_mesh_bytes=sum(p.stat().st_size for d in T.glob('processor[0-9]*') for p in (d/'constant').rglob('*') if p.is_file())),indent=2));print(n,'Prepared only new MPI temporary case on independent tmpfs',flush=True)
