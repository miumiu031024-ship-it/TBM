from pathlib import Path
import json,sys,shutil
R=Path(__file__).resolve().parent;c=R/sys.argv[1];m=json.loads((c/'temporary-mesh-compression.json').read_text());free=shutil.disk_usage(R).free
# Conservative three-model storage envelope, using current original20 sizes as proxies with20% margin.
source=Path('/workspace/scratch/tbm-mesh-repair-20261125')
end_proxy=max(sum(p.stat().st_size for p in (source/(n+'_R07')/'20').iterdir() if p.is_file()) for n in ['B00','C01','C02'])*1.2
init_dup=sum(p.stat().st_size for d in c.glob('processor[0-9]*') for p in (d/'20').rglob('*') if p.is_file() and not p.is_symlink())
# At most one new rank100 and one global100 plus the remaining end states. Newly-created rank20 is freed after load.
remaining_models=3-['B00','C01','C02'].index(c.name)
max_one_field=max(p.stat().st_size for p in (source/"B00_R07/20").iterdir() if p.is_file())*1.5
extra_peak=remaining_models*end_proxy+max_one_field+160*1024**2-init_dup
headroom=free-extra_peak
result=dict(case=c.name,free_bytes_before_solver=free,estimated_additional_peak_bytes=extra_peak,estimated_headroom_bytes=headroom,new_rank20_duplicates_to_release_bytes=init_dup,temporary_parallel_mesh_compressed_bytes=m['new_mesh_compressed_bytes'],method='Only new redundant rank20 copies released after all initial fields loaded at Time21. Existing inputs untouched.',go=headroom>=300*1024**2)
(c/'capacity-preflight.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2),flush=True);assert result['go'],'Need more space before starting; no original data deletion allowed'
