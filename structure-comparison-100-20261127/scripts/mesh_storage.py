from pathlib import Path
import sys,gzip,hashlib,shutil,json
R=Path(__file__).resolve().parent;c=R/sys.argv[1];assert c.parent==R and c.name in ['B00','C01','C02','I01','I02']
def sha(p,compressed=False):
 h=hashlib.sha256();op=gzip.open if compressed else open
 with op(p,'rb') as f:
  for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
 return h.hexdigest()
files=[]
for d in sorted(c.glob('processor[0-9]*')):
 assert not d.is_symlink() and not (d/'constant/polyMesh').is_symlink()
 for p in (d/'constant/polyMesh').iterdir():
  assert p.resolve().is_relative_to(c.resolve())
  if not p.is_file() or p.suffix=='.gz':continue
  assert not p.is_symlink();before=sha(p);out=p.with_name(p.name+'.gz')
  with p.open('rb') as src,gzip.open(out,'wb',compresslevel=3) as dst:shutil.copyfileobj(src,dst)
  assert sha(out,True)==before
  files.append(dict(path=str(p.relative_to(c)),uncompressed_bytes=p.stat().st_size,compressed_bytes=out.stat().st_size,uncompressed_sha256=before));p.unlink()
# Uniform time index20 is needed to write the full checkpoint at absolute iteration100.
for d in c.glob('processor[0-9]*'):
 p=d/'20/uniform/time'
 if not p.exists():
  assert not (d/'20/uniform').is_symlink();p.parent.mkdir(exist_ok=True);shutil.copy2(c/'20/uniform/time',p)
 assert 'index           20;' in p.read_text()
result=dict(files=files,new_mesh_original_bytes=sum(x['uncompressed_bytes'] for x in files),new_mesh_compressed_bytes=sum(x['compressed_bytes'] for x in files),source_mesh_unchanged=True,free_GiB=shutil.disk_usage(c).free/1024**3)
(c/'temporary-mesh-compression.json').write_text(json.dumps(result,indent=2));print(c.name,'temporary parallel mesh GiB',result['new_mesh_original_bytes']/1024**3,'->',result['new_mesh_compressed_bytes']/1024**3,'free GiB',result['free_GiB'],flush=True)
