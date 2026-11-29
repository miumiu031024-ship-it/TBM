from pathlib import Path
import json,csv,shutil,hashlib,datetime
R=Path(__file__).resolve().parent;O=Path('/workspace/TBM/structure-comparison-100-20261127');E=O/'evidence';E.mkdir(exist_ok=True);P=O/'scripts';P.mkdir(exist_ok=True)
for p in R.glob('*.py'):shutil.copy2(p,P/p.name)
for p in R.glob('*.sh'):shutil.copy2(p,P/p.name)
for name in ['storage-after-results.json','full100-integrity-after-reconnect.json','native-monitor-restart.json','software-versions.json','protected-before.json','preservation-after.json','prepared.json','storage-probe.json','sampling/sampling-manifest.json','inlet-capacity-decision.json','native-runtime-validation.json','inlet-targets.csv','resource-history.csv','native-resource-history.csv']:
 p=R/name
 if p.exists():shutil.copy2(p,O/p.name)
shutil.copy2('/workspace/TBM/cad-proposals-20261120/ports.csv',O/'ports.csv')
shutil.copy2('/workspace/TBM/mesh-repair-pilot-20261125/mesh-quality/mesh-quality-before-after.csv',E/'source-mesh-quality-before-after.csv')
resources=list(csv.DictReader((R/'resource-history.csv').open()));res={}
for m in ['B00','C01','C02','I01','I02']:
 c=R/m
 if not c.exists():continue
 d=E/m;d.mkdir(exist_ok=True)
 for name in ['batch-reconstruction-capacity.json','case-metadata.json','capacity-preflight.json','temporary-mesh-compression.json','reconstructed-fields-validation.json','new-processor-copies-released.json','initial-processor-duplicates-released.json','native-staging.json','startup20-native-health.json','tmp-to-workspace-copy-verification.json','native-staging-release.json','solver-time.txt','solver-start-UTC.txt','solver-end-UTC.txt','log.simpleFoam-20-100','log.simpleFoam-0-100','log.reconstruct100-native','log.postProcess20','log.postProcess100-auxiliary','log.decomposePar','log.compress-mesh']:
  p=c/name
  if p.exists():shutil.copy2(p,d/p.name)
 for sub in ['system','constant']:
  z=d/sub;z.mkdir(exist_ok=True)
  names=['fvSchemes','fvSolution','controlDict','controlDict.binaryDecompose','controlDict.compressedOutput','decomposeParDict'] if sub=='system' else ['transportProperties','turbulenceProperties']
  for name in names:
   if (c/sub/name).exists():shutil.copy2(c/sub/name,z/name)
 for p in c.glob('log.reconstruct100-*'):shutil.copy2(p,d/p.name)
 if m in ['B00','C01','C02']:
  old=Path('/workspace/scratch/tbm-mesh-repair-20261125')/(m+'_R07')
  for name in ['log.checkMesh','log.checkMesh-additional']:
   if (old/name).exists():shutil.copy2(old/name,d/('source20-'+name))
 rr=list(csv.DictReader((R/'native-resource-history.csv').open())) if m.startswith('I') and (R/'native-resource-history.csv').exists() else resources
 a=[q for q in rr if q['case']==m]
 if a:res[m]=dict(sample_count=len(a),minimum_free_GiB=min(float(q['free_bytes']) for q in a)/1024**3,peak_container_memory_GiB=max(float(q['container_memory_bytes']) for q in a)/1024**3,peak_container_anonymous_GiB=max(float(q['container_anon_bytes']) for q in a)/1024**3,peak_summed_solver_RSS_GiB=max(float(q['solver_sum_RSS_KiB']) for q in a)/1024**2)
for m in ['I01','I02']:
 if m in res:res[m].update(execution_scope='native identical runtime, temporary cases on tmpfs',peak_container_memory_GiB=None,peak_container_anonymous_GiB=None,container_statistics_not_applicable=True)
(O/'resource-summary.json').write_text(json.dumps(res,indent=2));(O/'requirements-analysis.txt').write_text('numpy\nscipy\nmatplotlib\npython-pptx\nPillow\nMarkdown>=3.7,<4\ncadquery\n')
(O/'execution-scope.json').write_text(json.dumps(dict(start_date_JST='2026-11-27',verified_case100_completed={m:(O/m/'summary100.json').exists() for m in ['B00','C01','C02','I01','I02']},CFD_execution_status={m:('completed100' if (O/m/'summary100.json').exists() else 'started' if (R/m/'case-metadata.json').exists() and json.loads((R/m/'case-metadata.json').read_text()).get('flow_solver_execution_started',False) else 'prepared-only') for m in ['B00','C01','C02','I01','I02']},B_C_additional_iterations=[21,100],new_CAD=False,new_mesh_generation=False,reused_repaired_meshes=True,E01_E02_on_hold=True,iteration200_not_executed=True,original_input_files_preserved=json.loads((R/'preservation-after.json').read_text())['all_unchanged'],native_field_storage=str(R),full_mesh_and_100_fields_included_in_delivery=False),indent=2))
z=E/'native-runtime';z.mkdir(exist_ok=True)
for name in ['log.native-mpi-dictionary','log.native-help','log.native-decompose-help','native-runtime-validation.json']:
 if (R/name).exists():shutil.copy2(R/name,z/name)
print('Evidence and reproducibility scripts collected',flush=True)
