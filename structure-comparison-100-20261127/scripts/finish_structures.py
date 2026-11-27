from pathlib import Path
import subprocess,sys,time
R=Path(__file__).resolve().parent
while not (R/'STRUCTURES_COMPLETE.txt').exists():time.sleep(5)
steps=[['compare_results.py','structure'],['make_result_figures.py','structure'],['extra_figures.py'],['late_window.py'],['inlet_capacity.py'],['prepare_inlets.py'],['verify_preservation.py'],['collect_evidence.py'],['build_report.py'],['build_slides.py']]
for args in steps:
 print('FINALIZE',args,flush=True);p=subprocess.run([sys.executable,str(R/args[0]),*args[1:]]);assert p.returncode==0,args
(R/'STRUCTURE_DELIVERABLES_READY.txt').write_text('Three structures100 complete; figures, report, slides ready for visual audit. I capacity decision recorded.\n');print('READY_FOR_REVIEW',flush=True)
