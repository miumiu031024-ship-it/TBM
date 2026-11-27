from pathlib import Path
import os,sys,csv
os.environ['MPLCONFIGDIR']='/tmp/tbm-structure-fig-mpl'
import numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
R=Path(__file__).resolve().parent;O=Path('/workspace/TBM/structure-comparison-100-20261127');group=sys.argv[1] if len(sys.argv)>1 else 'structure';models=['B00','C01','C02'] if group=='structure' else ['B00','I01','I02'];D=O if group=='structure' else O/'inlet-comparison';F=D/'figures';plt.rcParams['font.family']=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name();xyz=np.load(R/'sampling/shell_r464.npy')*1000;masks=np.load(D/'common-masks/shell_r464.npz');ports=list(csv.DictReader((O/'ports.csv').open()));fig=plt.figure(figsize=(13.8,5))
for j,m in enumerate(models):
 ax=fig.add_subplot(1,3,j+1,projection='3d');z=np.load(O/m/'surfaces/shell_r464-100.npz');valid=masks[m+'_own'];speed=np.linalg.norm(z['U'],axis=1);pc=np.where((speed[valid]<.5)[:,None],np.array([.071,.388,.678,1.0]),np.array([.882,.898,.910,1.0]));ax.scatter(*xyz[valid].T,c=pc,s=.9,depthshade=False,rasterized=True)
 for p in ports:
  x,y=float(p['x_mm']),float(p['y_mm']);ax.plot([x,x],[y,y],[-10,0],c='#b5bcc1',lw=.35)
 ax.set(xlim=(-51,51),ylim=(-51,51),zlim=(-12,51));ax.view_init(22,60);ax.set_box_aspect((102,102,63));ax.set_proj_type('ortho');ax.set_axis_off();ax.set_title(m,fontsize=14)
fig.suptitle('低速域の位置：青色は速さ0.5 m/s未満（100反復）',fontsize=16);fig.text(.5,.025,'灰色：その他の水領域。同じ出口側視点。水内部の評価面r=46.4 mm。隠れる面は展開図で確認。未収束の予備結果。',ha='center',fontsize=10);fig.subplots_adjust(left=0,right=1,top=.84,bottom=.08,wspace=0);fig.savefig(F/'low-speed-location100.png',dpi=180,bbox_inches='tight');plt.close(fig)
angle=np.degrees(np.arctan2(xyz[:,1],xyz[:,0]));fig,axs=plt.subplots(1,3,figsize=(13.5,4.5),sharex=True,sharey=True)
for ax,m in zip(axs,models):
 z=np.load(O/m/'surfaces/shell_r464-100.npz');valid=masks[m+'_own'];speed=np.linalg.norm(z['U'],axis=1);pc=np.where((speed[valid]<.5)[:,None],np.array([.071,.388,.678,1.0]),np.array([.882,.898,.910,1.0]));ax.scatter(angle[valid],xyz[valid,2],c=pc,s=.7,rasterized=True);ax.set(xlim=(-180,180),ylim=(0,46.4),xlabel='方位角 atan2(Y,X) [°]',title=m);ax.set_xticks([-180,-90,0,90,180]);ax.grid(alpha=.1)
axs[0].set_ylabel('高さ Z [mm]');fig.suptitle('低速域の全周位置：青色は速さ0.5 m/s未満、100反復',fontsize=15);fig.text(.5,.02,'各モデル自身の水領域。面積に比例した球面展開表示。方位角が負の側は入口側、正は出口側。未収束の予備結果。',ha='center',fontsize=9);fig.tight_layout(rect=(0,.06,1,.9));fig.savefig(F/'low-speed-location100-unrolled.png',dpi=180);plt.close(fig)
