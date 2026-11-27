from pathlib import Path
import subprocess,sys,time
R=Path(__file__).resolve().parent
while True:
 p=R/'B00/log.postProcess100-auxiliary';s=p.read_text() if p.exists() else ''
 if 'FOAM FATAL' in s:raise RuntimeError('Auxiliary postprocessing failed; retain native100')
 if '\nEnd\n' in s and all((R/n/'baseline20-complete.txt').exists() for n in ['C01','C02']):break
 time.sleep(5)
with (R/'log.driver').open('a',buffering=1) as f:
 f.write('\nRESUMING_AFTER_AUXILIARY_POSTPROCESSING_ONLY; no duplicate CFD\n')
 p=subprocess.run([sys.executable,str(R/'driver.py')],stdout=f,stderr=subprocess.STDOUT)
assert p.returncode==0,'See driver log; keep completed100 states'
