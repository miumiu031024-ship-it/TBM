from pathlib import Path
import json,shutil
R=Path(__file__).resolve().parent;assert (R/'STRUCTURES_COMPLETE.txt').exists();free=shutil.disk_usage(R).free;tmpfree=shutil.disk_usage('/tmp').free
sizes={m:sum(p.stat().st_size for p in (R/m/'100').rglob('*') if p.is_file()) for m in ['B00','C01','C02']};state=max(sizes.values())*1.05
mesh=json.loads((R/'B00/temporary-mesh-compression.json').read_text());largest=max(p.stat().st_size for p in (R/'B00/100').iterdir() if p.is_file())
# Original plan's all-on-workspace estimate is retained for comparison.
workspace_only=mesh['new_mesh_compressed_bytes']+2*max(sizes.values())*1.1+1.2*largest+100*1024**2+120*1024**2+300*1024**2
# NEW: same native binaries/MPI, temporary case+rank meshes+reconstruction on independent /tmp tmpfs.
# All final full100 fields, raw samples and metrics copied+SHA-verified into persistent workspace.
reserve=250*1024**2;sampling=130*1024**2;delivery=150*1024**2;needed=2*state+sampling+delivery+reserve;tmpneeded=4*1024**3
validated=json.loads((R/'native-runtime-validation.json').read_text())['all_matched'];go=free>=needed and tmpfree>=tmpneeded and validated
summary=(f'構造3ケースの100反復保存後の作業ディスク空きは{free/1024**3:.2f} GiB。通常の一時メッシュも同じディスクに置く方法では約{workspace_only/1024**3:.2f} GiBが必要だが、独立したRAM一時領域/tmpに{tmpfree/1024**3:.1f} GiBの空きを確認した。')
summary+=(f'既存OpenFOAM・MPIの実行ファイルをハッシュ一致で再利用し、並列メッシュと再構成の一時データを/tmpに置く。最終結果はSHA確認して作業ディスクに保存する。この方法の必要空き見積もりは約{needed/1024**3:.2f} GiB（資料保存と250 MiBの最終余裕を含む）。')
summary+=('条件を満たすため、構造比較の後にI01/I02を順番に実行する。' if go else '見積もり条件を満たさないため、入口ケースは設定のみ準備して未実行とする。原本の削除は行わない。')
structure200=mesh['new_mesh_compressed_bytes']+3*max(sizes.values())*1.1+1.2*largest+200*1024**2+120*1024**2+300*1024**2
r=dict(method='identical OpenFOAM/MPI runtime; native host execution; transient MPI cases on independent tmpfs; final full fields and samples SHA-verified to workspace',free_bytes=free,tmpfs_free_bytes=tmpfree,tmpfs_required_extra_bytes=tmpneeded,actual_structure100_bytes=sizes,inlet_state_proxy_bytes=state,workspace_only_required_bytes=workspace_only,delivery_reserve_bytes=delivery,sampling_and_inlet_metrics_reserve_bytes=sampling,final_guard_bytes=reserve,active_solver_workspace_guard_bytes=300*1024**2,required_available_bytes=needed,deficit_bytes=max(0,needed-free),go=go,output_precision=12,double_arithmetic_unchanged=True,original_data_deletion_allowed=False,structure100_to200_required_available_bytes=structure200,structure100_to200_deficit_bytes=max(0,structure200-free),capacity_estimate_not_measured_inlet_result=True,user_summary_ja=summary)
(R/'inlet-capacity-decision.json').write_text(json.dumps(r,indent=2,ensure_ascii=False));print(json.dumps(r,indent=2,ensure_ascii=False),flush=True)
