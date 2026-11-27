from pathlib import Path
import numpy as np,re,json,hashlib,shutil,csv,datetime
R=Path(__file__).resolve().parent;OLD=Path('/workspace/scratch/tbm-mesh-repair-20261125');REPO=Path('/workspace/TBM');O=REPO/'structure-comparison-100-20261127';rho=746.200955901462
assert not (R/'prepared.json').exists()
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
 return h.hexdigest()
protected={}
for model in ['B00','C01','C02']:
 c=OLD/(model+'_R07')
 for folder in ['constant/polyMesh','system','0','20']:
  for p in (c/folder).rglob('*'):
   if p.is_file():protected[str(p)]=sha(p)
 for f in ['transportProperties','turbulenceProperties','case-metadata.json']:
  p=c/'constant'/f if f!='case-metadata.json' else c/f
  protected[str(p)]=sha(p)
for p in (REPO/'cad-proposals-20261120/water').glob('*.step'):protected[str(p)]=sha(p)
(R/'protected-before.json').write_text(json.dumps(protected,indent=2))
# Equal-area points on each internal hemisphere. Full grids retained for validity masks and common-water comparisons.
sets={};meta=[];pointsdir=R/'sampling';pointsdir.mkdir()
for name,radius,N in [('shell_r464',.0464,100000),('shell_r452',.0452,40000),('shell_r476',.0476,40000)]:
 i=np.arange(N,dtype=float);z=radius*(i+.5)/N;t=i*np.pi*(3-np.sqrt(5));q=np.sqrt(radius*radius-z*z);xyz=np.column_stack((q*np.cos(t),q*np.sin(t),z));sets[name]=xyz
 np.save(pointsdir/(name+'.npy'),xyz)
 np.savetxt(pointsdir/(name+'.inc'),xyz,fmt='(%.16g %.16g %.16g)')
 meta.append(dict(name=name,points=N,radius_mm=radius*1000,equal_point_area_mm2=2*np.pi*(radius*1000)**2/N))
ports=list(csv.DictReader((REPO/'cad-proposals-20261120/ports.csv').open()))
for p in ports:
 if p['side']!='OUT':continue
 name='root_'+p['port'].lower();N=256;i=np.arange(N,dtype=float);r=.0015*np.sqrt((i+.5)/N);t=i*np.pi*(3-np.sqrt(5));xyz=np.column_stack((float(p['x_mm'])*.001+r*np.cos(t),float(p['y_mm'])*.001+r*np.sin(t),np.full(N,-.001)))
 sets[name]=xyz;np.save(pointsdir/(name+'.npy'),xyz);np.savetxt(pointsdir/(name+'.inc'),xyz,fmt='(%.16g %.16g %.16g)');meta.append(dict(name=name,points=N,z_mm=-1,equal_point_area_mm2=np.pi*1.5**2/N))
(pointsdir/'sampling-manifest.json').write_text(json.dumps(meta,indent=2))
def sample_block(name,names,interval,final=False):
 s=f'''{name} {{ type sets; libs (sampling); interpolationScheme cellPoint; fields (U p); setFormat raw;
 formatOptions {{ raw {{ compression on; precision 12; }} }}
 executeControl timeStep; executeInterval {interval}; writeControl {'writeTime' if final else 'timeStep'}; writeInterval {1 if final else interval}; log false;
 sets (\n'''
 for n in names:s+=f'{n} {{ type cloud; axis xyz; points (\n#include "{pointsdir/(n+".inc")}"\n); }}\n'
 return s+'); }\n'
functions=f'''totalPressurePa {{ type pressure; libs (fieldFunctionObjects); mode total; field p; U U; rho rhoInf; rhoInf {rho:.17g}; pRef 0; hydroStaticMode none; result ptPa; executeControl timeStep; executeInterval 1; writeControl none; log false; }}\n'''
for side in ['inlet','outlet']:
 for i in range(1,19):
  patch=f'{side}{i:02d}'
  for tag,op,field,weight in [('Flux','sum','phi',''),('Pressure','areaAverage','p',''),('TotalPressure','weightedAverage','ptPa','weightField phi;')]:
   functions+=f'{patch}{tag} {{ type surfaceFieldValue; libs (fieldFunctionObjects); regionType patch; name {patch}; operation {op}; {weight} fields ({field}); writeFields false; log false; writeControl timeStep; writeInterval 1; }}\n'
functions+='fieldBounds {type fieldMinMax; libs (fieldFunctionObjects); fields (U p k omega nut); mode magnitude; location false; log false; writeControl timeStep; writeInterval 1;}\n'
functions+=sample_block('primaryAndRoots',['shell_r464']+[k for k in sets if k.startswith('root_')],10)
functions+=sample_block('auxiliaryShells',['shell_r452','shell_r476'],100,True)
functions+='wallYPlus {type yPlus; libs (fieldFunctionObjects); executeControl writeTime; writeControl writeTime; log true;}\n'
header='FoamFile {version 2.0; format ascii; class dictionary; object controlDict;}\n'
base='application simpleFoam; startFrom startTime; startTime 20; stopAt endTime; endTime 100; deltaT 1;\nwriteControl timeStep; writeInterval 100; purgeWrite 0; writeFormat FORMAT; writePrecision 12; writeCompression COMPRESSION; timeFormat general; timePrecision 8; runTimeModifiable false;\nfunctions {\n'+functions+'}\n'
for n in ['B00','C01','C02']:
 src=OLD/(n+'_R07');c=R/n;assert not c.exists();(c/'constant').mkdir(parents=True);shutil.copytree(src/'system',c/'system')
 # Shared mesh inputs only. Static solver, sampling and decomposePar do not write the source mesh. Hashes checked before/after.
 (c/'constant/polyMesh').symlink_to(src/'constant/polyMesh',target_is_directory=True)
 for f in ['transportProperties','turbulenceProperties']:shutil.copy2(src/'constant'/f,c/'constant'/f)
 (c/'20/uniform').mkdir(parents=True)
 for f in ['U','p','k','omega','nut','phi']:(c/'20'/(f+'.gz')).symlink_to(src/'20'/(f+'.gz'))
 shutil.copy2(src/'20/uniform/time',c/'20/uniform/time')
 for tag,fmt,comp in [('binaryDecompose','binary','off'),('compressedOutput','ascii','on')]:
  (c/'system'/('controlDict.'+tag)).write_text(header+base.replace('FORMAT',fmt).replace('COMPRESSION',comp))
 shutil.copy2(c/'system/controlDict.compressedOutput',c/'system/controlDict');(c/'case.foam').touch()
 m=json.loads((src/'case-metadata.json').read_text());m.update(source_native_case=str(src),new_case=str(c),existing_inputs_overwritten=False,new_iterations_authorized='21..100 only',CFD_executed_this_stage=False,output_format='ASCII gzip,12 significant digits; in-memory solver remains double. Initial parallel decomposition binary retains original20 values.',sampling=meta)
 (c/'case-metadata.json').write_text(json.dumps(m,indent=2))
capacity=dict(free_bytes_at_prepare=shutil.disk_usage(R).free,method=['reuse original meshes and20 fields by reference; no writes to source inputs','lossless gzip ONLY newly created processor meshes; confirm round-trip hash before deleting their temporary uncompressed duplicates','remove ONLY newly created processor20 duplicate after solver has loaded all initial fields at Time21','write full native fields only at100, ASCII gzip12; all original20 binary fields retained','sample primary shell+root sections every10; auxiliary shells at100; compressed raw output','reconstruct100 and validate before removing ONLY this task processor copies'],protected_existing_files=len(protected),conservative_target_peak_new_GiB=2.15,minimum_free_guard_MiB=300,source20_states_preserved=True,new_global100_states_preserved=True,E01_E02_on_hold=True,I01_I02_after_structural_results=True)
(R/'capacity-plan.json').write_text(json.dumps(capacity,indent=2,ensure_ascii=False));(O/'capacity-plan.json').write_text(json.dumps(capacity,indent=2,ensure_ascii=False));(R/'prepared.json').write_text(json.dumps(dict(models=['B00','C01','C02'],protected_files=len(protected),created_UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()),indent=2));print('Prepared 3 continuation cases, protected',len(protected),'files; no CFD yet; free GiB',shutil.disk_usage(R).free/1024**3,flush=True)
