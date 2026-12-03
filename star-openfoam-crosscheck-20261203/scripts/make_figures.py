from pathlib import Path
import csv,os,numpy as np
os.environ['MPLCONFIGDIR']='/tmp/tbm-crosscheck-mpl'
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Circle,Rectangle
R=Path(__file__).resolve().parent;O=Path('/workspace/TBM/star-openfoam-crosscheck-20261203');F=O/'figures';F.mkdir(exist_ok=True);plt.rcParams.update({'font.family':FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name(),'font.size':10})
rows=list(csv.DictReader((O/'outlet-flow-provisional-match.csv').open()));fig,axs=plt.subplots(1,3,figsize=(13,4.8),sharey=True)
for k,ax in enumerate(axs):
 q=rows[6*k:6*k+6];x=np.arange(6*k+1,6*k+7)
 for key,label,col,ls in [('STAR_reported_g_s','STAR 共有値（約10000反復）','#222','-'),('OF_latest100_g_s','OF 最新基準100（一次）','#2672ae','-'),('OF_old500_g_s','OF 旧基準500（二次）','#de8530','--')]:ax.plot(x,[float(a[key]) for a in q],ls+'o',c=col,lw=1.6,ms=4,label=label)
 ax.axhline(.23/18*1000,c='#999',ls=':',lw=.8);ax.set(title=['Side1：OUT01〜06','Center：OUT07〜12','Side2：OUT13〜18'][k],xlabel='出口番号（座標対応は仮）',xticks=x,ylim=(9.5,15.5));ax.grid(alpha=.15)
axs[0].set_ylabel('出口質量流量 [g/s]');axs[0].legend(fontsize=8,loc='upper left');fig.suptitle('STARと既存OpenFOAM：18出口の分配は現時点で一致していない',fontsize=15);fig.text(.5,.015,'同じ番号の仮対応で表示。全ケース未収束。旧500と最新100は別メッシュ・別次数・別初期履歴。破線の水平線は均等分配の目安。',ha='center',fontsize=8);fig.tight_layout(rect=(0,.055,1,.92));fig.savefig(F/'18-outlet-comparison.png',dpi=180);plt.close(fig)
profiles=list(csv.DictReader((O/'side1-distinct-case-profiles.csv').open()));fig,ax=plt.subplots(figsize=(10.5,4.8));styles=[('STAR_reported','STAR 約10000（共有値）','#222','-'),('OF_latest100','OF 最新100／5037651セルの全3領域','#2672ae','-'),('OF_old500','OF 旧500／5037665セルの全3領域','#919aa0','--'),('OF_oldside2000','OF 旧左領域2000／一次精度','#d77d2a','-'),('OF_oldside2600','OF 旧左領域2600／二次へ復帰','#248c65','-')]
for case,label,col,ls in styles:
 q=[a for a in profiles if a['case']==case];ax.plot(range(1,7),[float(a['relative_to_region_mean']) for a in q],ls+'o',c=col,lw=1.5,label=label)
ax.axhline(1,c='#888',lw=.7);ax.set(xlabel='Side1出口番号（仮対応）',ylabel='各出口流量／その領域6本の平均',xticks=range(1,7),ylim=(.78,1.18),title='左領域の分配形状：過去2600反復は増加傾向が近い');ax.legend(fontsize=8,loc='lower right');ax.grid(alpha=.15);fig.text(.5,.01,'各線は1保存状態の出口位置に沿う分布。100→500→2000→2600を単一の収束履歴として結ばない。STARを正解値とは扱わない。',ha='center',fontsize=8);fig.tight_layout(rect=(0,.05,1,1));fig.savefig(F/'side1-distinct-cases.png',dpi=180);plt.close(fig)
ports=list(csv.DictReader((O/'inputs/ports.csv').open()));fig,ax=plt.subplots(figsize=(8.5,8));ax.add_patch(Circle((0,0),46.4,fill=False,ec='#aaa',ls=':',lw=.8))
for side,col in [('IN','#2475b1'),('OUT','#c9543e')]:
 a=[p for p in ports if p['side']==side];ax.scatter([float(p['x_mm']) for p in a],[float(p['y_mm']) for p in a],c=col,s=30,label='入口（Y<0）' if side=='IN' else '出口（Y>0）')
 for p in a:
  x,y=float(p['x_mm']),float(p['y_mm']);n=int(p['port'].split('_')[1])
  if side=='OUT':ax.text(x*1.075,y*1.075,f'{n:02d}',ha='center',va='center',fontsize=9,color=col)
  elif n in [1,6,7,12,13,18]:ax.text(x*1.09,y*1.09,f'IN{n:02d}',ha='center',va='center',fontsize=8,color=col)
for x in [-23.1999776773,23.1999990692]:
 y=np.sqrt(47.9**2-x*x);ax.plot([x,x],[-y,y],c='#777',lw=.9,ls='--')
ax.text(-37,0,'Water_Xminus',ha='center',fontsize=8);ax.text(0,8,'Water_Center',ha='center',fontsize=9);ax.text(37,0,'Water_Xplus',ha='center',fontsize=8);ax.axhline(0,c='#bbb',lw=.5);ax.axvline(0,c='#bbb',lw=.5);ax.set(xlim=(-57,57),ylim=(-57,57),aspect='equal',xlabel='CAD X [mm]',ylabel='CAD Y [mm]',title='OpenFOAMの管端面中心：全36面はZ=−10 mm');ax.grid(alpha=.12);ax.legend(loc='lower right',fontsize=9);fig.text(.5,.01,'管端面中心のXY座標図。CAD全体の断面図ではない。破線は基準隔壁中心線の投影。STARの絶対座標は未取得。',ha='center',fontsize=8);fig.tight_layout(rect=(0,.04,1,1));fig.savefig(F/'port-coordinate-map.png',dpi=180);plt.close(fig)
fig,axs=plt.subplots(1,2,figsize=(12,4.6));ax=axs[0];ax.axvspan(44.9,47.9,color='#eef4f7');ax.axvline(44.9,c='#555');ax.axvline(47.9,c='#555')
for r in [45.05,46.4,47.75]:ax.plot([r,r],[1.03,1.32],c='#bd513c',lw=2);ax.text(r,1.4,f'{r:.2f}',ha='center',color='#bd513c')
for r in [45.2,46.4,47.6]:ax.plot([r,r],[.23,.52],c='#2672ae',lw=2);ax.text(r,.08,f'{r:.2f}',ha='center',color='#2672ae')
ax.set(xlim=(44.75,48.05),ylim=(-.1,1.8),yticks=[.38,1.18],yticklabels=['OF既存：球面のみ','STAR：複合面の半径指定'],xlabel='球面の半径 r [mm]',title='半径が同じでも面の構成は別に確認');ax.grid(axis='x',alpha=.12);ax.text(46.4,1.7,'内外球面：44.9 / 47.9 mm',ha='center',fontsize=9)
ax=axs[1];ax.add_patch(Rectangle((-1.5,-10),3,10,fc='#edf3f6',ec='#888'));ax.axhline(0,c='#888',ls=':',lw=.7)
for z,col,t in [(-1,'#2672ae','OF内部評価面 Z=−1 mm'),(-10,'#bc533e','OF出口境界 Z=−10 mm')]:ax.plot([-1.7,1.7],[z,z],c=col,lw=2);ax.text(1.95,z,t,va='center',fontsize=9,color=col)
ax.annotate('',xy=(0,-8),xytext=(0,-3),arrowprops=dict(arrowstyle='->',color='#333',lw=2));ax.text(0,-5.5,'出口向き\n−Z',ha='center',fontsize=9);ax.text(0,.65,'球面流路との接続付近 Z=0',ha='center',fontsize=9);ax.set(xlim=(-2,8),ylim=(-11,1.5),yticks=[-10,-9,-3,-1,0],xticks=[],ylabel='CAD Z [mm]',title='管内の評価位置を出口面と区別');ax.spines[['top','right','bottom']].set_visible(False)
fig.suptitle('評価面の照合：半径・構成・位置の違いを先にそろえる',fontsize=15);fig.text(.5,.01,'位置の模式図。STAR複合面を再現したCADではない。STARの出口面Z値と縦断面の原点・法線は別途確認する。',ha='center',fontsize=8);fig.tight_layout(rect=(0,.05,1,.92));fig.savefig(F/'evaluation-positions.png',dpi=180);plt.close(fig);print('Four crosscheck figures created; saved results only')
