from pathlib import Path
import csv,os,json
os.environ['MPLCONFIGDIR']='/tmp/tbm-structure-fig-mpl'
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import numpy as np
O=Path('/workspace/TBM/structure-comparison-100-20261127');models=['B00','C01','C02'];colors=['#246eaa','#d27b2b','#2a9675'];plt.rcParams.update({'font.family':FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name(),'font.size':10})
h={m:list(csv.DictReader((O/m/'boundary-history.csv').open())) for m in models};fig,axs=plt.subplots(1,3,figsize=(13,4.3),sharey=True)
for k,ax in enumerate(axs):
 for j,m in enumerate(models):
  q=np.array([float(h[m][-1][f'outlet{i:02d}_kg_s']) for i in range(6*k+1,6*k+7)]);ax.bar(np.arange(6)+(j-1)*.25,100*(q/q.mean()-1),.23,color=colors[j],label=m)
 ax.set_xticks(range(6),[f'{i:02d}' for i in range(6*k+1,6*k+7)]);ax.axhline(0,c='#444',lw=.7);ax.set(title=['左側','中央','右側'][k],xlabel='OUT番号');ax.grid(axis='y',alpha=.15)
axs[0].set_ylabel('各領域の平均からの偏差 [%]');axs[0].legend(ncol=3,fontsize=8);fig.suptitle('100反復時点の出口流量偏差：未収束の予備比較',fontsize=15);fig.tight_layout(rect=(0,0,1,.91));fig.savefig(O/'figures/outlet-deviation100.png',dpi=180);plt.close(fig)
fig,axs=plt.subplots(1,3,figsize=(13,4.3),sharex=True,sharey=True)
for ax,m in zip(axs,models):
 a=list(csv.DictReader((O/m/'residuals.csv').open()));t=[float(q['iteration']) for q in a]
 for key in ['p','Ux','Uy','Uz','k','omega']:ax.semilogy(t,[float(q[key]) for q in a],label=key,lw=1)
 ax.set(xlabel='定常反復',title=m);ax.grid(alpha=.15);ax.legend(ncol=3,fontsize=8)
axs[0].set_ylabel('各反復の初期残差');fig.suptitle('21〜100反復の初期残差（線形解法の最終残差とは区別）',fontsize=14);fig.tight_layout(rect=(0,0,1,.91));fig.savefig(O/'figures/residual-history.png',dpi=180);plt.close(fig);print('Flow deviation and residual figures written')
# Equal-area display of differences at identical sample coordinates.
xyz=np.load(Path(__file__).resolve().parent/'sampling/shell_r464.npy');angle=np.degrees(np.arctan2(xyz[:,1],xyz[:,0]));height=xyz[:,2]*1000;mask=np.load(O/'common-masks/shell_r464.npz')['common'];base=np.load(O/'B00/surfaces/shell_r464-100.npz');speed0=np.linalg.norm(base['U'],axis=1)
from matplotlib.colors import TwoSlopeNorm
from matplotlib.cm import ScalarMappable
fig,axs=plt.subplots(1,2,figsize=(12.5,4.4),sharex=True,sharey=True);norm=TwoSlopeNorm(vmin=-.1,vcenter=0,vmax=.1)
for ax,m in zip(axs,['C01','C02']):
 z=np.load(O/m/'surfaces/shell_r464-100.npz');delta=np.linalg.norm(z['U'],axis=1)-speed0;ax.scatter(angle[mask],height[mask],c=delta[mask],cmap='coolwarm',norm=norm,s=.55,rasterized=True);ax.set(xlim=(-180,180),ylim=(0,46.4),xlabel='方位角 atan2(Y,X) [°]',title=m+' − B00');ax.set_xticks([-180,-90,0,90,180]);ax.grid(alpha=.12)
axs[0].set_ylabel('高さ Z [mm]');fig.suptitle('同じ球面位置での速さの差：100反復の予備比較',fontsize=15);fig.subplots_adjust(left=.07,right=.89,top=.82,bottom=.22,wspace=.1);cax=fig.add_axes([.91,.23,.012,.55]);fig.colorbar(ScalarMappable(norm=norm,cmap='coolwarm'),cax=cax,label='速さの差 [m/s]');fig.text(.5,.04,'3モデル共通の水領域。赤：速さ増加／青：減少。±0.1 m/s超は端の色。面積に比例した球面展開表示。\n低速しきい値図と併せて解釈する。未収束・メッシュの影響を含む。',ha='center',fontsize=9);fig.savefig(O/'figures/speed-difference100-unrolled.png',dpi=180);plt.close(fig)
