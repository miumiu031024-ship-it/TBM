from pathlib import Path
import zipfile,hashlib,json,shutil,datetime
R=Path(__file__).resolve().parent;O=Path('/workspace/TBM/structure-comparison-100-20261127');Z=O.parent/'TBM-structure-comparison-100-20261127.zip';tmp=Z.with_suffix('.zip.new');assert (O/'delivery-audit.json').exists();assert (O/'SHA256SUMS.txt').exists();assert not Z.exists(),'Refuse to replace existing delivery without explicit own-generation verification';assert not tmp.exists()
items=[p for p in sorted(O.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.npz' and p.name!='SHA256SUMS.txt'];total=sum(p.stat().st_size for p in items);assert shutil.disk_usage(O).free>total+300*1024**2
with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in items:z.write(p,Path(O.name)/p.relative_to(O))
 manifest='\n'.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(O)) for p in items)+'\n';z.writestr(O.name+'/SHA256SUMS.txt',manifest)
with zipfile.ZipFile(tmp) as z:assert z.testzip() is None;assert len(z.namelist())==len(items)+1
tmp.replace(Z);h=hashlib.sha256(Z.read_bytes()).hexdigest();Z.with_suffix('.zip.sha256').write_text(h+'  '+Z.name+'\n')
result=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),path=str(Z),file_count=len(items),bytes=Z.stat().st_size,sha256=h,contains_full_native_mesh_and_volume100=False,includes_20_and100_sampled_surface_NPZ=False,NPZ_retained_in_repository_and_workspace=True)
(R/'delivery-package.json').write_text(json.dumps(result,indent=2));print(result)
