from pathlib import Path
import subprocess,sys,time,json,shutil,hashlib,datetime
R=Path(__file__).resolve().parent;Troot=Path('/tmp/tbm-inlet-cases-20261127')
while not (R/'STRUCTURE_DELIVERABLES_READY.txt').exists():time.sleep(5)
cap=json.loads((R/'inlet-capacity-decision.json').read_text())
if not cap['go']:print('I_CASES_NOT_STARTED: final capacity gate not met; retain all originals',flush=True);sys.exit(0)
monitor=None
if not (R/'native-resource-history.csv').exists():
 with (R/'log.native-monitor').open('w') as f:monitor=subprocess.Popen([sys.executable,str(R/'native_monitor.py')],stdout=f,stderr=subprocess.STDOUT)
else:print('REUSE_EXISTING_NATIVE_RESOURCE_MONITOR',flush=True)
for n in ['I01','I02']:
 c=R/n
 if (c/'analysis-complete.txt').exists():continue
 print('NATIVE_INLET_BEGIN',n,datetime.datetime.now(datetime.timezone.utc).isoformat(),flush=True)
 for script,args in [('prepare_native_inlet.py',[n])]:
  p=subprocess.run([sys.executable,str(R/script),*args]);assert p.returncode==0,(n,'prepare failed; no repeat structural CFD')
 m=json.loads((c/'case-metadata.json').read_text());m.update(CFD_executed_this_stage=True,flow_solver_execution_started=True,execution_environment='copied-identical OpenFOAM2412/OpenMPI4.1.6 on host; TMPFS transient case; permanent final workspace data');(c/'case-metadata.json').write_text(json.dumps(m,indent=2))
 p=subprocess.run(['bash',str(R/'run_inlet_native.sh'),n]);assert p.returncode==0,(n,'solver failed; retain new tmp state')
 health=json.loads((c/'startup20-native-health.json').read_text());assert health['go_to100'],(n,'health gate')
 p=subprocess.run([sys.executable,str(R/'reconstruct_native_inlet.py'),n]);assert p.returncode==0,(n,'reconstruction/copy failed; retain tmp outputs')
 p=subprocess.run([sys.executable,str(R/'analyze_case.py'),n]);assert p.returncode==0,(n,'analysis failed; retain both copies')
 # All physical final fields and samples have been persisted+SHA-verified; delete only NEW temporary duplicates.
 verify=json.loads((c/'tmp-to-workspace-copy-verification.json').read_text());assert verify['all_copied_files_SHA256_match']
 for q in verify['files']:assert hashlib.sha256((c/q['path']).read_bytes()).hexdigest()==q['sha256']
 T=Troot/n;removed=[]
 for p in [*T.glob('processor[0-9]*'),T/'100',T/'postProcessing']:
  assert p.parent==T and not p.is_symlink() and p.resolve().is_relative_to(Troot);removed.append(str(p));shutil.rmtree(p)
 (c/'native-staging-release.json').write_text(json.dumps(dict(removed_only_new_tmpfs_duplicates=removed,permanent_native100_and_all_sample_histories_preserved=True,all_copied_files_SHA256_rechecked=True),indent=2));print('NATIVE_INLET_COMPLETE',n,flush=True)
(R/'NATIVE_INLETS_COMPLETE.txt').write_text('I01 I02 cold start1..100 completed, full physical100 and all samples persisted+SHA validated\n');monitor.wait(timeout=15) if monitor is not None else time.sleep(6)
for script,args in [('compare_results.py',['inlet']),('make_result_figures.py',['inlet']),('late_window.py',[]),('verify_preservation.py',[])]:
 p=subprocess.run([sys.executable,str(R/script),*args]);assert p.returncode==0,(script,'postprocessing')
cap=json.loads((R/'inlet-capacity-decision.json').read_text());cap['initial_user_summary_ja']=cap['user_summary_ja'];cap.update(I01_I02_completed100=True,all_full100_saved_to_workspace=True,final_workspace_free_bytes=shutil.disk_usage(R).free,user_summary_ja='独立したRAM一時領域/tmpを並列メッシュ・再構成の一時データに使用し、I01/I02とも元の一様初期場から100反復まで実行した。20反復時の健全性確認を通過し、全100反復保存場と全評価断面履歴をSHA確認して作業ディスクに保存した。元のCAD・メッシュ・結果は削除していない。詳細は入口配分比較の別資料にまとめた。');(R/'inlet-capacity-decision.json').write_text(json.dumps(cap,indent=2,ensure_ascii=False));print('ALL_FIVE_CASES100_COMPLETE',flush=True)
