from pathlib import Path
import csv,json,hashlib,re,shutil,zipfile,datetime
from decimal import Decimal as D
R=Path(__file__).resolve().parent;O=Path('/workspace/TBM/star-openfoam-crosscheck-20261203');(O/'scripts').mkdir(exist_ok=True)
for p in R.glob('*.py'):shutil.copy2(p,O/'scripts'/p.name)
shutil.copy2(R/'native-U-input-integrity.json',O/'native-U-input-integrity.json')
protected=json.loads((O/'source-input-SHA256.json').read_text());bad=[n for n,h in protected.items() if hashlib.sha256(Path(n).read_bytes()).hexdigest()!=h];assert not bad
check=dict(verified_UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_small_files_checked=len(protected),all_original_inputs_unchanged=not bad,large_native_U_matches_preexisting_validation=json.loads((R/'native-U-input-integrity.json').read_text())['matches_existing_validated_hash'],CFD_executed=False,CAD_changed=False,mesh_changed=False)
(O/'input-preservation-check.json').write_text(json.dumps(check,indent=2))
q=list(csv.DictReader((O/'star-reported-flows.csv').open()));assert len(q)==18 and sum(D(x['mass_g_s']) for x in q)==D('230.00198');assert [x['outlet'] for x in q]==[f'OUT{i:02d}' for i in range(1,19)]
stats=list(csv.DictReader((O/'regional-comparison.csv').open()));assert abs(float(stats[0]['spread_percent'])-34.0294592084)<1e-7
ports=list(csv.DictReader((O/'outlet-flow-provisional-match.csv').open()));assert len(ports)==18 and all(x['STAR_X_mm']=='' and x['STAR_Y_mm']=='' for x in ports);assert all(float(x['OF_Z_mm'])==-10 for x in ports)
v=list(csv.DictReader((O/'openfoam-boundary-U100.csv').open()));assert len(v)==18;assert all(float(x['max_Uz_m_s'])<0 for x in v if x['outlet'] in ['OUT01','OUT06'])
from PIL import Image
for p in (O/'figures').glob('*.png'):
 with Image.open(p) as im:assert im.size[0]>=1000;im.verify()
html=(O/'report.html').read_text();assert html.count('src="data:image/png;base64,')==4
for target in re.findall(r'(?<!!)\[[^\]]+\]\(([^)]+)\)',(O/'README.md').read_text()):
 if target.startswith(('http','/')):continue
 assert (O/target).exists(),target
(O/'audit.json').write_text(json.dumps(dict(STAR_transcription_total_exact=True,OF_original_file_integrity_passed=True,coordinate_mapping_explicitly_unconfirmed=True,all_four_figures_and_embedded_HTML_passed=True,no_new_CFD_CAD_or_mesh=True),indent=2))
files=[p for p in sorted(O.rglob('*')) if p.is_file() and p.name!='SHA256SUMS.txt'];manifest='\n'.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(O)) for p in files)+'\n';(O/'SHA256SUMS.txt').write_text(manifest)
Z=O.parent/'TBM-STAR-OF-crosscheck-20261203.zip';assert not Z.exists();assert shutil.disk_usage(O).free>10*1024**2
with zipfile.ZipFile(Z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in sorted(O.rglob('*')):
  if p.is_file():z.write(p,O.name+'/'+str(p.relative_to(O)))
with zipfile.ZipFile(Z) as z:
 assert z.testzip() is None
 for row in manifest.splitlines():
  h,n=row.split('  ',1);assert hashlib.sha256(z.read(O.name+'/'+n)).hexdigest()==h
h=hashlib.sha256(Z.read_bytes()).hexdigest();Z.with_suffix('.zip.sha256').write_text(h+'  '+Z.name+'\n');(R/'delivery-package.json').write_text(json.dumps(dict(path=str(Z),bytes=Z.stat().st_size,sha256=h,source_inputs_unchanged=True),indent=2));print('Audit and ZIP passed',Z.stat().st_size,'bytes',h)
