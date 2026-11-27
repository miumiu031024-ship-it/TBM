from pathlib import Path
import os,json,csv,math
os.environ['MPLCONFIGDIR']='/tmp/tbm-structure-fig-mpl';os.environ['XDG_CACHE_HOME']='/tmp/tbm-structure-cache'
import numpy as np,cadquery as cq
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Circle
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from OCP.BRepTools import BRepTools
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
R=Path('/workspace/TBM');O=R/'structure-comparison-100-20261127/figures';O.mkdir(exist_ok=True)
plt.rcParams['font.family']=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name()
models={'B00':'B00_baseline','C01':'C01_partition_yaw_plus1','C02':'C02_partition_yaw_minus1'}
def triangles(s):
 out=[]
 for solid in s.Solids() or [s]:
  BRepTools.Clean_s(solid.wrapped);BRepMesh_IncrementalMesh(solid.wrapped,.06,False,.18)
  for face in solid.Faces():
   loc=TopLoc_Location();t=BRep_Tool.Triangulation_s(face.wrapped,loc)
   if t is None:continue
   xyz=np.array([t.Node(i).Transformed(loc.Transformation()).Coord() for i in range(1,t.NbNodes()+1)]);ix=np.array([t.Triangle(i).Get() for i in range(1,t.NbTriangles()+1)])-1;out.extend(xyz[ix])
 return np.array(out)
fig=plt.figure(figsize=(13.2,7.5));labels={'B00':'基準：隔壁の回転なし','C01':'隔壁±1°：出口側の左右を広げる','C02':'C01と逆向きに±1°回転'};ports=list(csv.DictReader((R/'cad-proposals-20261120/ports.csv').open()));px,py=next((float(p['x_mm']),float(p['y_mm'])) for p in ports if p['port']=='OUT_06')
for j,(n,stem) in enumerate(models.items()):
 water=cq.importers.importStep(str(R/'cad-proposals-20261120/water'/(stem+'_water.step'))).val();divider=cq.importers.importStep(str(R/'cad-proposals-20261120/partition-reference'/(stem+'_partition_reference.step'))).val();ax=fig.add_subplot(2,3,j+1,projection='3d')
 for s,col in zip(sorted(water.Solids(),key=lambda s:s.Center().x),['#52a3bf','#71b18c','#9c85b7']):ax.add_collection3d(Poly3DCollection(triangles(s),facecolor=col,edgecolor='none',alpha=.27,rasterized=True))
 ax.add_collection3d(Poly3DCollection(triangles(divider),facecolor='#8c969c' if n=='B00' else '#e58a31',edgecolor='none',alpha=.95,rasterized=True))
 ax.set(xlim=(-51,51),ylim=(-51,51),zlim=(-12,51));ax.set_box_aspect((102,102,63),zoom=1.3);ax.view_init(22,60);ax.set_proj_type('ortho');ax.set_axis_off();ax.set_title(n+'\n'+labels[n],fontsize=13)
 ax=fig.add_subplot(2,3,j+4);y=np.linspace(33,42.7,400);x0=-23.199977677315708;theta=np.radians(-1 if n=='C01' else 1 if n=='C02' else 0);x=x0-np.tan(theta)*y;half=.5/np.cos(theta)
 valid=y*y+np.maximum((x-half)**2,(x+half)**2)<47.9**2;base=y*y+(x0-.5)**2<47.9**2
 ax.fill_betweenx(y,x0-.5,x0+.5,where=base,color='#aeb5bc',alpha=.4);ax.plot(np.full_like(y[base],x0-.5),y[base],'--',color='#6a7882',lw=.8);ax.plot(np.full_like(y[base],x0+.5),y[base],'--',color='#6a7882',lw=.8)
 ax.fill_betweenx(y,x-half,x+half,where=valid,color='#8c969c' if n=='B00' else '#e58a31',alpha=.8);ax.add_patch(Circle((px,py),1.5,fc='#dcecf5',ec='#2676a9',lw=1.5));ax.text(px,py-2.1,'OUT06\n管位置・内径は共通',ha='center',fontsize=8,color='#2676a9');delta=-np.tan(theta)*py
 if n!='B00':ax.annotate('',xy=(x0+delta,py),xytext=(x0,py),arrowprops=dict(arrowstyle='<->',color='#ad5d16'));ax.text(-24.5,41.8,f'隔壁中心の差 {delta:+.3f} mm',ha='center',fontsize=8,color='#ad5d16')
 ax.set(xlim=(-29.1,-20.3),ylim=(32.8,43),xlabel='X [mm]',ylabel='Y [mm]：出口側',title='OUT06付近・同じ縮尺');ax.set_aspect('equal');ax.grid(alpha=.15)
fig.suptitle('既存CADの3モデル比較：球面・36管・3領域を維持',fontsize=18,color='#14324b');fig.text(.5,.015,'形状表示であり速度分布ではない。上：出口側からの同一視点。下：XY投影の隔壁位置。破線・灰色はB00。',ha='center',fontsize=10);fig.tight_layout(rect=(0,.05,1,.94));fig.savefig(O/'shape-comparison.png',dpi=180);plt.close(fig)
(O/'geometry-figure-provenance.json').write_text(json.dumps(dict(source='existing STEP files; read-only, no new CAD or geometry edits',models=models,camera=dict(elev=22,azim=60,projection='orthographic'),color_meaning='water domains and divider geometry, not flow speed'),indent=2));print('Rendered existing B00/C01/C02 geometry; original CAD not modified')
