from pathlib import Path
import os,json,csv,sys
os.environ['MPLCONFIGDIR']='/tmp/tbm-structure-fig-mpl'
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable
R=Path(__file__).resolve().parent;O=Path('/workspace/TBM/structure-comparison-100-20261127');group=sys.argv[1] if len(sys.argv)>1 else 'structure';models=['B00','C01','C02'] if group=='structure' else ['B00','I01','I02'];D=O if group=='structure' else O/'inlet-comparison';F=D/'figures';F.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name(),'font.size':10,'savefig.facecolor':'white'})
colors=['#246eaa','#d27b2b','#2a9675'];hist={m:list(csv.DictReader((O/m/'boundary-history.csv').open())) for m in models};stats={m:list(csv.DictReader((O/m/'18-outlet-statistics.csv').open())) for m in models};summaries={m:json.loads((O/m/'summary100.json').read_text()) for m in models}
def save(fig,name):fig.savefig(F/name,dpi=180,bbox_inches='tight');plt.close(fig)
fig,axs=plt.subplots(1,3,figsize=(13.5,4.5),sharey=True)
for k,region in enumerate(['左側','中央','右側']):
 ax=axs[k];x=np.arange(6)
 for j,m in enumerate(models):
  q=stats[m][6*k:6*k+6];med=np.array([float(a['window50_100_median_kg_s'])*1000 for a in q]);lo=np.array([float(a['window50_100_min_kg_s'])*1000 for a in q]);hi=np.array([float(a['window50_100_max_kg_s'])*1000 for a in q]);pos=x+(j-1)*.25
  ax.bar(pos,med,.23,color=colors[j],alpha=.85,label=m);ax.errorbar(pos,med,yerr=[med-lo,hi-med],fmt='none',ecolor='#444',lw=.7,capsize=2);ax.scatter(pos,[float(a['iteration100_kg_s'])*1000 for a in q],s=13,facecolors='white',edgecolors='#222',linewidth=.5,zorder=4)
 ax.axhline(.23/18*1000,color='#777',ls='--',lw=.8);ax.set_xticks(x,[f'{i:02d}' for i in range(6*k+1,6*k+7)]);ax.set(xlabel='OUT番号（CAD座標による）',title=region);ax.grid(axis='y',alpha=.15)
axs[0].set_ylabel('出口質量流量 [g/s]');axs[0].legend(ncol=3,fontsize=9);fig.suptitle('出口流量：50〜100反復の中央値と範囲、白丸は100反復',fontsize=15);fig.text(.5,.005,'エラーバーは数値反復区間の最小〜最大であり、物理時間変動や信頼区間ではない。破線：均等分配の目安。',ha='center',fontsize=9);fig.tight_layout(rect=(0,.05,1,.92));save(fig,'18-outlet-flow-comparison.png')
fig,axs=plt.subplots(1,2,figsize=(12,4.4),sharex=True)
for m,col in zip(models,colors):
 h=hist[m];t=np.array([float(q['iteration']) for q in h]);left=np.array([(float(q['outlet06_kg_s'])-float(q['outlet01_kg_s']))*1000 for q in h]);right=np.array([(float(q['outlet13_kg_s'])-float(q['outlet18_kg_s']))*1000 for q in h]);axs[0].plot(t,left,label=m,c=col);axs[1].plot(t,right,label=m,c=col)
for ax,title in zip(axs,['左側：OUT06 − OUT01','右側：OUT13 − OUT18']):
 ax.axhline(0,c='k',lw=.7);ax.axhspan(-.01,.01,color='#aaa',alpha=.2);ax.axvspan(50,100,color='#dce6ed',alpha=.25);ax.axvline(20,c='#999',ls=':',lw=.8);ax.set(xlabel='定常反復（物理時間ではない）',ylabel='流量差 [g/s]',title=title);ax.legend();ax.grid(alpha=.15)
fig.suptitle('流量の大小関係：ゼロをまたぐと順位が入れ替わる',fontsize=15);fig.tight_layout(rect=(0,0,1,.92));save(fig,'selected-outlet-rank-history.png')
for k,region in enumerate(['left','center','right']):
 fig,axs=plt.subplots(1,3,figsize=(13,4.1),sharex=True,sharey=True)
 for ax,m in zip(axs,models):
  h=hist[m];x=[float(q['iteration']) for q in h]
  for j in range(6*k+1,6*k+7):ax.plot(x,[float(q[f'outlet{j:02d}_kg_s'])*1000 for q in h],label=f'OUT{j:02d}',lw=1)
  ax.set(title=m,xlabel='定常反復');ax.grid(alpha=.15);ax.legend(fontsize=7,ncol=3)
 axs[0].set_ylabel('出口質量流量 [g/s]');fig.suptitle(f'{["左側","中央","右側"][k]}領域の6出口：同じ流量軸での反復履歴',fontsize=15);fig.tight_layout(rect=(0,0,1,.91));save(fig,f'{region}-outlet-history.png')
fig,axs=plt.subplots(1,2,figsize=(12,4.3))
for m,col in zip(models,colors):
 h=[q for q in hist[m] if int(float(q['iteration']))>=20];t=np.array([float(q['iteration']) for q in h]);p=np.array([float(q['total_pressure_loss_Pa'])/1000 for q in h]);axs[0].plot(t,p,label=m,c=col);keep=t>=50;axs[1].plot(t[keep],p[keep],label=m,c=col)
for ax,title in zip(axs,['20〜100反復','50〜100反復の拡大']):ax.set(title=title,xlabel='定常反復',ylabel='流量重み付き全圧損失 [kPa]');ax.legend();ax.grid(alpha=.15)
fig.suptitle('全圧損失の反復履歴：静圧差と区別して評価',fontsize=15);fig.tight_layout(rect=(0,0,1,.92));save(fig,'total-pressure-loss-history.png')
fig,axs=plt.subplots(1,2,figsize=(11.5,4.4))
for j,(m,col) in enumerate(zip(models,colors)):
 s=summaries[m];q=s['window_total_pressure_loss_Pa'];v=q['median']/1000;axs[0].bar(j,v,color=col,alpha=.8);axs[0].errorbar(j,v,yerr=[[v-q['minimum']/1000],[q['maximum']/1000-v]],fmt='none',ecolor='#333',capsize=4);axs[0].scatter(j,s['final_boundary']['total_pressure_loss_Pa']/1000,facecolors='white',edgecolors='black',s=35,zorder=4)
base={int(float(q['iteration'])):float(q['total_pressure_loss_Pa']) for q in hist['B00'] if int(float(q['iteration']))>=50}
for m,col in zip(models[1:],colors[1:]):
 h=[q for q in hist[m] if int(float(q['iteration']))>=50];axs[1].plot([float(q['iteration']) for q in h],[float(q['total_pressure_loss_Pa'])-base[int(float(q['iteration']))] for q in h],label=m+' − B00',c=col)
axs[0].set_xticks(range(3),models);axs[0].set(ylabel='全圧損失 [kPa]',title='棒：区間中央値／白丸：100反復');axs[1].axhline(0,c='k',lw=.6);axs[1].set(xlabel='定常反復',ylabel='B00に対する全圧損失差 [Pa]',title='同じ反復での差');axs[1].legend()
for ax in axs:ax.grid(axis='y',alpha=.15)
fig.suptitle('圧損比較：区間内の変動も併記',fontsize=15);fig.tight_layout(rect=(0,0,1,.92));save(fig,'pressure-loss-comparison.png')
area=list(csv.DictReader((D/'low-speed-area-history.csv').open()));fig,axs=plt.subplots(1,2,figsize=(11.5,4.2))
for m,col in zip(models,colors):
 for ax,mask in zip(axs,['model_water','common_water']):
  q=sorted([a for a in area if a['model']==m and a['region']=='ALL' and a['mask']==mask and int(a['iteration'])>=20],key=lambda q:int(q['iteration']));ax.plot([int(a['iteration']) for a in q],[float(a['low_fraction_lt_0p5_percent']) for a in q],'-o',ms=3,label=m,c=col)
for ax,title in zip(axs,['各モデルの水領域','3モデル共通の水領域']):ax.set(xlabel='定常反復',ylabel='低速面積率 [%]',title=title);ax.legend();ax.grid(alpha=.15)
fig.suptitle('内部球面r=46.4 mm、速さ0.5 m/s未満の面積率',fontsize=15);fig.tight_layout(rect=(0,0,1,.92));save(fig,'low-speed-area-history.png')
xyz=np.load(R/'sampling/shell_r464.npy')*1000;masks=np.load(D/'common-masks/shell_r464.npz');ports=list(csv.DictReader((Path('/workspace/TBM')/'cad-proposals-20261120/ports.csv').open()))
def frame(ax,m):
 for p in ports:
  x,y=float(p['x_mm']),float(p['y_mm']);ax.plot([x,x],[y,y],[-10,0],c='#b5bcc1',lw=.35)
 for x in [-23.199977677315708,23.199999069163503]:
  base=1 if m=='C01' else -1 if m=='C02' else 0;th=np.radians(base if x>0 else -base);normal=np.array([np.cos(th),np.sin(th),0]);tangent=np.array([-np.sin(th),np.cos(th),0]);t=np.linspace(0,np.pi,150)
  for s in [-.5,.5]:
   d=x*np.cos(th)+s;rad=np.sqrt(46.4**2-d*d);line=d*normal+rad*np.cos(t)[:,None]*tangent+rad*np.sin(t)[:,None]*np.array([0,0,1]);ax.plot(*line.T,c='#555',lw=.5)
 ax.set(xlim=(-51,51),ylim=(-51,51),zlim=(-12,51));ax.view_init(22,60);ax.set_box_aspect((102,102,63));ax.set_proj_type('ortho');ax.set_axis_off()
for mode,vmax,outname in [('speed',1.5,'velocity100-same-scale.png'),('speed',4,'velocity100-full-range.png'),('lowmask',.5,'low-speed-location100.png'),('vectors',1.5,'velocity-directions100.png')]:
 fig=plt.figure(figsize=(13.8,5.0));norm=Normalize(0,vmax)
 for j,m in enumerate(models):
  z=np.load(O/m/'surfaces/shell_r464-100.npz');u=z['U'];speed=np.linalg.norm(u,axis=1);valid=masks[m+'_own'];ax=fig.add_subplot(1,3,j+1,projection='3d');frame(ax,m)
  if mode=='lowmask':
   pointcolors=np.where((speed[valid]<.5)[:,None],np.array([.071,.388,.678,1.0]),np.array([.882,.898,.910,1.0]));ax.scatter(*xyz[valid].T,c=pointcolors,s=.9,depthshade=False,rasterized=True)
  else:
   ax.scatter(*xyz[valid].T,c=speed[valid],cmap='turbo',norm=norm,s=.7,depthshade=False,rasterized=True,alpha=.4 if mode=='vectors' else 1)
   if mode=='vectors':
    ids=np.arange(0,len(xyz),800);ids=ids[masks['common'][ids]];ax.quiver(*xyz[ids].T,*u[ids].T,length=2,normalize=False,arrow_length_ratio=.25,color='#143a5c',linewidth=.7)
  ax.set_title(m,fontsize=14)
 if mode!='lowmask':
  cbax=fig.add_axes([.92,.23,.012,.53]);cb=fig.colorbar(ScalarMappable(norm=norm,cmap='turbo'),cax=cbax);cb.set_label('速さ [m/s]')
 title='低速域の位置：青色は速さ0.5 m/s未満' if mode=='lowmask' else '速度ベクトルと速さ（矢印は全3成分、2 mm＝1 m/s）' if mode=='vectors' else '同一内部球面r=46.4 mmの速さ分布'
 fig.suptitle(title+'：100反復の予備結果',fontsize=16);note='灰色：その他の水領域。壁面そのものの速度ではない。' if mode=='lowmask' else f'同じ出口側視点・縮尺・色範囲。{vmax:g} m/sを超える値は赤で飽和。'
 fig.text(.5,.025,note+' 未収束・格子依存性未検証のため改善効果は未確定。',ha='center',fontsize=10);fig.subplots_adjust(left=0,right=.9 if mode!='lowmask' else 1,top=.84,bottom=.08,wspace=0);save(fig,outname)
print(group,'figures complete',F,flush=True)
