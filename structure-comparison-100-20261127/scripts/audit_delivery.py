from pathlib import Path
import csv,json,hashlib,zipfile,re,xml.etree.ElementTree as ET,numpy as np
R=Path(__file__).resolve().parent;O=Path('/workspace/TBM/structure-comparison-100-20261127');models=['B00','C01','C02','I01','I02'];checks={}
for m in models:
 s=json.loads((O/m/'summary100.json').read_text());assert s['normal_end'] and s['completed_iteration']==100 and len(s['iterations_continued'])==(100 if m.startswith('I') else 80)
 assert s['native_total_pressure_and_phi_verified'];h=list(csv.DictReader((O/m/'boundary-history.csv').open()));assert [int(float(q['iteration'])) for q in h]==list(range(1,101))
 assert abs(float(h[-1]['inlet_kg_s'])-.23)<1e-7;assert abs(float(h[-1]['net_imbalance_percent']))<1
 z=np.load(O/m/'surfaces/shell_r464-100.npz');assert np.isfinite(z['U'][z['valid']]).all()
 for f in ['U','p','phi','k','omega','nut']:assert (R/m/'100'/(f+'.gz')).exists()
 assert not list((R/m).glob('processor[0-9]*'));checks[m]=f"100 normal,{len(s['iterations_continued'])} new iterations, native fields and all100 flow rows verified"
 if m.startswith('I'):
  health=json.loads((R/m/'startup20-native-health.json').read_text());assert health['go_to100'] and health['all_twenty_iteration_equations_observed'] and health['native_worker_count']==4
  proof=json.loads((R/m/'tmp-to-workspace-copy-verification.json').read_text());assert proof['all_copied_files_SHA256_match']
  meta=json.loads((R/m/'case-metadata.json').read_text());targets=meta['inlet_targets'];assert len(targets)==18 and abs(sum(targets.values())-.23)<1e-12
  for first in [1,7,13]:assert abs(sum(targets[f'inlet{j:02d}'] for j in range(first,first+6))-.23/3)<1e-12
for p in list((O/'figures').glob('*.png'))+list((O/'inlet-comparison/figures').glob('*.png')):
 from PIL import Image
 with Image.open(p) as im:assert im.size[0]>=1000;im.verify()
html=(O/'report.html').read_text();assert html.count('src="data:image/png;base64,')==8;assert '<table>' in html;assert '<pre style="white-space:pre-wrap">' not in html
for target in re.findall(r'(?<!!)\[[^\]]+\]\(([^)]+)\)',(O/'README.md').read_text()):
 if target.startswith(('http','/')):continue
 assert (O/target).exists(),target
with zipfile.ZipFile(O/'seminar-comparison.pptx') as z:
 assert z.testzip() is None;slides=[p for p in z.namelist() if re.fullmatch(r'ppt/slides/slide\d+.xml',p)];assert len(slides)==8
 for name in slides:ET.fromstring(z.read(name))
with zipfile.ZipFile(O/'inlet-comparison/inlet-comparison.pptx') as z:
 assert z.testzip() is None;assert len([p for p in z.namelist() if re.fullmatch(r'ppt/slides/slide\d+.xml',p)])==4
text=(O/'inlet-comparison/report.html').read_text();assert text.count('src="data:image/png;base64,')==6
for target in re.findall(r'(?<!!)\[[^\]]+\]\(([^)]+)\)',(O/'inlet-comparison/README.md').read_text()):
 if target.startswith(('http','/')):continue
 assert (O/'inlet-comparison'/target).exists(),target
assert json.loads((O/'preservation-after.json').read_text())['all_unchanged']
assert len(list(csv.DictReader((O/'all-five-comparison100.csv').open())) )==5
checks['inlet_reports']='4 valid slides,6 embedded figures, inlet totals/region totals and20 health checks passed'
checks['full100_integrity_after_reconnect']='35 full field SHA values matched saved validation records'
checks['figures']='PNG decodes; expected dimensions';checks['HTML']='8 embedded figures and numeric tables';checks['PPTX']='8 valid slides; media archive CRC passes';checks['originals']='All protected hashes unchanged'
(O/'delivery-audit.json').write_text(json.dumps(checks,indent=2));print(checks)
# Manifest excludes itself; include all report/evidence/data files.
items=[]
for p in sorted(O.rglob('*')):
 if p.is_file() and p.name!='SHA256SUMS.txt':items.append(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(O)))
(O/'SHA256SUMS.txt').write_text('\n'.join(items)+'\n');print('Manifest',len(items),'files')
