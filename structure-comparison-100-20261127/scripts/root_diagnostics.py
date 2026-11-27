from pathlib import Path
import csv,json,os
os.environ['MPLCONFIGDIR']='/tmp/tbm-structure-fig-mpl'
import numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.cm import ScalarMappable
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Circle
R=Path(__file__).resolve().parent;O=Path('/workspace/TBM/structure-comparison-100-20261127');models=['B00','C01','C02'];plt.rcParams.update({'font.family':FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name(),'font.size':10});meta={q['name']:q for q in json.loads((R/'sampling/sampling-manifest.json').read_text())};rho=746.200955901462
rows=[];data={};boundary={m:{q['patch']:q for q in csv.DictReader((O/m/'native-boundary-validation100.csv').open())} for m in models}
for j in range(1,19):
 name=f'root_out_{j:02d}';xyz=np.load(R/'sampling'/(name+'.npy'));a={m:np.load(O/m/'surfaces'/(name+'-100.npz')) for m in models};common=np.logical_and.reduce([q['valid'] for q in a.values()]);w=meta[name]['equal_point_area_mm2'];assert np.allclose(xyz[:,2],-.001)
 for m in models:
  u=a[m]['U'][common];p=a[m]['p_kinematic'][common]*rho;uz=u[:,2];native=boundary[m][f'outlet{j:02d}'];rows.append(dict(model=m,outlet=f'OUT{j:02d}',sample_Z_mm=-1,common_points=int(common.sum()),common_area_mm2=float(common.sum()*w),reverse_Uz_gt0p01_area_percent=float(100*(uz>.01).mean()),sample_max_Uz_m_s=float(uz.max()),sample_min_Uz_m_s=float(uz.min()),sample_area_mean_static_Pa=float(p.mean()),sample_area_mean_total_Pa=float((p+.5*rho*np.sum(u*u,axis=1)).mean()),exit_boundary_reverse_kg_s=float(native['native_reverse_kg_s']),definition='U_z positive points towards sphere; 256 equal-area disk samples one mm inside outlet tube; area approximation, not exact face integration'))
 data[j]=(xyz,a,common)
with (O/'root-reverse-diagnostics100.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
colors=['#246eaa','#d27b2b','#2a9675'];fig,ax=plt.subplots(figsize=(12.5,4.3))
for k,m in enumerate(models):q=[x for x in rows if x['model']==m];ax.bar(np.arange(18)+(k-1)*.25,[x['reverse_Uz_gt0p01_area_percent'] for x in q],.23,color=colors[k],label=m)
ax.set_xticks(range(18),[f'{i:02d}' for i in range(1,19)]);ax.set(xlabel='OUT番号',ylabel='U_z > +0.01 m/sの面積率 [%]',title='管入口から1 mm下流：局所的に球面側へ戻る速度（100反復）');ax.legend(ncol=3);ax.grid(axis='y',alpha=.15);fig.text(.5,.01,'各管256点の近似積分。共通の有効点で比較。出口境界面の逆流量とは別の指標。',ha='center',fontsize=9);fig.tight_layout(rect=(0,.05,1,1));fig.savefig(O/'figures/root-reverse-area100.png',dpi=180);plt.close(fig)
xyz,a,common=data[4];port=next(q for q in csv.DictReader((O/'ports.csv').open()) if q['port']=='OUT_04');center=np.array([float(port['x_mm']),float(port['y_mm'])])/1000;xy=(xyz[:,:2]-center)*1000;fig,axs=plt.subplots(1,3,figsize=(12,4.8),sharex=True,sharey=True);norm=TwoSlopeNorm(vmin=-4,vcenter=0,vmax=1)
for ax,m in zip(axs,models):
 u=a[m]['U'];ax.scatter(xy[common,0],xy[common,1],c=u[common,2],cmap='coolwarm',norm=norm,s=17);ids=np.flatnonzero(common)[::5];ax.quiver(xy[ids,0],xy[ids,1],u[ids,0],u[ids,1],angles='xy',scale_units='xy',scale=1,width=.004,color='#273e52');ax.add_patch(Circle((0,0),1.5,fill=False,ec='#333',lw=.8));ax.set(title=m+'：OUT04',xlabel='管中心からX [mm]',xlim=(-1.7,1.7),ylim=(-1.7,1.7),aspect='equal');ax.grid(alpha=.1)
axs[0].set_ylabel('管中心からY [mm]');fig.subplots_adjust(left=.07,right=.9,top=.78,bottom=.24,wspace=.15);cax=fig.add_axes([.92,.26,.012,.5]);fig.colorbar(ScalarMappable(norm=norm,cmap='coolwarm'),cax=cax,label='U_z [m/s]');fig.suptitle('OUT04の管入口内部：面内ベクトルと軸方向速度',fontsize=15);fig.text(.5,.04,'Z=−1 mm。U_z<0は出口向き、U_z>0は球面向き。矢印はU_x,U_y（1 mm＝1 m/s）。\n100反復の未収束場。逆向き速度と残差振動の因果関係は未確定。',ha='center',fontsize=9);fig.savefig(O/'figures/root-out04-directions100.png',dpi=180);plt.close(fig);print('Root direction diagnostics from existing sampled100 only; no CFD advanced')
