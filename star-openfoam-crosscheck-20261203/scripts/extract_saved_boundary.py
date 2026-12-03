from pathlib import Path
import gzip,re,csv,json,numpy as np,hashlib
R=Path(__file__).resolve().parent;O=Path('/workspace/TBM/star-openfoam-crosscheck-20261203');C=Path('/workspace/scratch/tbm-structure-100-20261127/B00');p=C/'100/U.gz';buf=b''
with gzip.open(p,'rb') as f:
 while True:
  c=f.read(4*1024**2);assert c,'boundaryField missing';b=buf+c;i=b.find(b'boundaryField')
  if i>=0:tail=b[i:]+f.read();break
  buf=b[-128:]
rows=[]
for j in range(1,19):
 name=f'outlet{j:02d}';m=re.search(rb'\b'+name.encode()+rb'\s*\{([^{}]*?)\}',tail,re.S);assert m,name;b=m.group(1);v=re.search(rb'\bvalue\s+nonuniform\s+List<vector>\s+(\d+)\s*\(',b)
 if v:
  nf=int(v.group(1));t=b[v.end():];e=re.search(rb'\n\s*\)\s*;',t);assert e;a=np.fromstring(t[:e.start()].replace(b'(',b' ').replace(b')',b' ').decode(),sep=' ').reshape(-1,3);assert len(a)==nf
 else:
  u=re.search(rb'\bvalue\s+uniform\s+\(([^)]+)\)',b);assert u;a=np.fromstring(u.group(1).decode(),sep=' ').reshape(1,3);nf=1
 assert np.isfinite(a).all();uz=a[:,2];rows.append(dict(case='B00_latest100',outlet=f'OUT{j:02d}',Z_mm=-10,stored_velocity_values=nf,max_Uz_m_s=float(uz.max()),min_Uz_m_s=float(uz.min()),minimum_outward_Un_m_s=float(-uz.max()),faces_Uz_positive=int((uz>0).sum()),normal_definition='n_out=(0,0,-1); Un=-Uz; boundary U values, not pressure-corrected phi'))
with (O/'openfoam-boundary-U100.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
h=hashlib.sha256(p.read_bytes()).hexdigest();expected=json.loads((C/'reconstructed-fields-validation.json').read_text())['U']['global_sha256'];assert h==expected
(R/'native-U-input-integrity.json').write_text(json.dumps(dict(path=str(p),sha256=h,matches_existing_validated_hash=True,read_only_extraction=True,no_solver_or_mesh_operations=True),indent=2));print('Saved field only; boundary01/06',[x for x in rows if x['outlet'] in ['OUT01','OUT06']],flush=True)
