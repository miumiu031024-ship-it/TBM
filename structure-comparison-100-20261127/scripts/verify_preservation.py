from pathlib import Path
import json,hashlib,datetime
R=Path(__file__).resolve().parent;before=json.loads((R/'protected-before.json').read_text());bad=[]
for name,expected in before.items():
 p=Path(name);h=hashlib.sha256()
 if not p.exists():bad.append(name);continue
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
 if h.hexdigest()!=expected:bad.append(name)
result=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),existing_files_checked=len(before),all_unchanged=not bad,mismatches=bad)
(R/'preservation-after.json').write_text(json.dumps(result,indent=2));print(result);assert not bad
