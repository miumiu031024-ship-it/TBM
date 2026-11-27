from pathlib import Path
import json,shutil,re,csv
R=Path(__file__).resolve().parent;source=Path('/workspace/scratch/tbm-mesh-repair-20261125/B00_R07');assert (R/'STRUCTURES_COMPLETE.txt').exists(),'Structural cases must finish first'
q0=.23/18;allrows=[]
for n,sign in [('I01',1),('I02',-1)]:
 c=R/n;assert not c.exists();(c/'constant').mkdir(parents=True);shutil.copytree(R/'B00/system',c/'system');(c/'constant/polyMesh').symlink_to(source/'constant/polyMesh',target_is_directory=True)
 for f in ['transportProperties','turbulenceProperties']:shutil.copy2(source/'constant'/f,c/'constant'/f)
 (c/'0/uniform').mkdir(parents=True)
 for f in ['p','k','omega','nut']:shutil.copy2(source/'0'/f,c/'0'/f)
 targets={f'inlet{i:02d}':q0*(1+sign*.1 if i==1 else 1-sign*.1 if i==6 else 1) for i in range(1,19)}
 assert abs(sum(targets.values())-.23)<1e-14
 for a in [1,7,13]:assert abs(sum(targets[f'inlet{i:02d}'] for i in range(a,a+6))-.23/3)<1e-14
 U='FoamFile {version 2.0; format ascii; class volVectorField; object U;}\ndimensions [0 1 -1 0 0 0 0]; internalField uniform (0 0 0); boundaryField {\n'
 for patch,q in targets.items():
  U+=f'{patch} {{ type flowRateInletVelocity; massFlowRate constant {q:.17g}; rhoInlet 746.20095590146195; value uniform (0 0 2.42); }}\n';allrows.append(dict(case=n,patch=patch,target_kg_s=q,region='Water_Xminus' if int(patch[-2:])<=6 else 'Water_Center' if int(patch[-2:])<=12 else 'Water_Xplus'))
 U+='"outlet.*" {type pressureInletOutletVelocity; value uniform (0 0 0);}\nwalls {type noSlip;}\n}\n';(c/'0/U').write_text(U)
 (c/'0/uniform/time').write_text('FoamFile {version 2.0; format ascii; class dictionary; object time;}\nvalue 0; name "0"; index 0; deltaT 1; deltaT0 1;\n')
 for fname in ['controlDict.binaryDecompose','controlDict.compressedOutput']:
  p=c/'system'/fname;p.write_text(p.read_text().replace('startTime 20;','startTime 0;'))
 shutil.copy2(c/'system/controlDict.compressedOutput',c/'system/controlDict');(c/'case.foam').touch()
 m=json.loads((source/'case-metadata.json').read_text());m.update(source_native_case=str(source),initialization='same original uniform0 as baseline; no warm20/100 transfer',changed_factor='inlet distribution only',new_iterations_authorized='1..100',inlet_targets=targets,CFD_executed_this_stage=False,completed_steady_iterations=0,geometry_changed=False,total_inlet_kg_s=.23,each_region_inlet_kg_s=.23/3)
 if 'pilot' in m:m['source_historical_pilot']=m.pop('pilot')
 (c/'case-metadata.json').write_text(json.dumps(m,indent=2))
with (R/'inlet-targets.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(allrows[0]));w.writeheader();w.writerows(allrows)
print('Prepared I01/I02 only after structures; exact geometry/mesh reused, original uniform0, total and each-region flow preserved')
