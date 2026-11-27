from pathlib import Path
import json,sys,shutil
R=Path(__file__).resolve().parent;n=sys.argv[1];assert n in ['I01','I02'];c=R/n;free=shutil.disk_usage(R).free
sizes=[sum(p.stat().st_size for p in (R/m/'100').rglob('*') if p.is_file()) for m in ['B00','C01','C02']];estimate=max(sizes)*1.1;one=max(p.stat().st_size for p in (R/'B00/100').iterdir() if p.is_file())*1.2;remaining=2-['I01','I02'].index(n)
extra=remaining*estimate+one+80*1024**2;result=dict(case=n,free_bytes=free,actual_structural100_sizes_bytes=sizes,new_state_proxy_bytes=estimate,estimated_remaining_peak_bytes=extra,estimated_headroom_bytes=free-extra,go=free-extra>=300*1024**2,original_data_deletion_allowed=False)
(c/'capacity-preflight.json').write_text(json.dumps(result,indent=2));print(result,flush=True);assert result['go'],'Preserve originals; need more storage before inlet cases'
