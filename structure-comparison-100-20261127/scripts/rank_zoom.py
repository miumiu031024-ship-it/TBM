from pathlib import Path
import csv,os
os.environ['MPLCONFIGDIR']='/tmp/tbm-structure-fig-mpl'
import numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
O=Path('/workspace/TBM/structure-comparison-100-20261127');plt.rcParams['font.family']=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name();fig,axs=plt.subplots(1,2,figsize=(12,4.4),sharex=True,sharey=True)
for m,col in zip(['B00','C01','C02'],['#246eaa','#d27b2b','#2a9675']):
 a=[q for q in csv.DictReader((O/m/'boundary-history.csv').open()) if int(float(q['iteration']))>=90];t=np.array([float(q['iteration']) for q in a])
 for ax,x,y in [(axs[0],6,1),(axs[1],13,18)]:ax.plot(t,[(float(q[f'outlet{x:02d}_kg_s'])-float(q[f'outlet{y:02d}_kg_s']))*1000 for q in a],'-o',ms=3,c=col,label=m)
for ax,title in zip(axs,['左側：OUT06 − OUT01','右側：OUT13 − OUT18']):ax.axhline(0,c='#222',lw=.8);ax.axhspan(-.01,.01,color='#999',alpha=.2);ax.set(xlabel='定常反復（物理時間ではない）',title=title);ax.legend();ax.grid(alpha=.15)
axs[0].set_ylabel('出口流量の差 [g/s]');fig.suptitle('終盤90〜100反復の拡大：流量の大小関係を確認',fontsize=15);fig.text(.5,.005,'灰色帯：差が±0.01 g/s以内。符号の変化と差の大きさを分けて評価する。未収束の予備結果。',ha='center',fontsize=9);fig.tight_layout(rect=(0,.045,1,.92));fig.savefig(O/'figures/selected-outlet-rank-late90-100.png',dpi=180);plt.close(fig)
