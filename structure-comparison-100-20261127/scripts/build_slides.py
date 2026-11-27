from pathlib import Path
import json,csv
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.dml.color import RGBColor
from PIL import Image
R=Path(__file__).resolve().parent;O=Path('/workspace/TBM/structure-comparison-100-20261127');r=Presentation();r.slide_width=Inches(13.333);r.slide_height=Inches(7.5)
navy='17384F';muted='526B7D';blue='216EA5'
def text(s,x,y,w,h,t,size=18,bold=False,color=navy):
 box=s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h));tf=box.text_frame;tf.word_wrap=True
 for i,line in enumerate(t.split('\n')):
  p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.text=line;p.font.name='Noto Sans CJK JP';p.font.size=Pt(size);p.font.bold=bold;p.font.color.rgb=RGBColor.from_string(color)
 return box
def slide(title):
 s=r.slides.add_slide(r.slide_layouts[6]);text(s,.4,.15,12.5,.55,title,25,True);text(s,.4,7.1,12.5,.22,'TBM冷却流路｜100反復の予備比較・未収束｜元CAD・元メッシュ・元の20反復結果を保存',10,color=muted);return s
def pic(s,p,x,y,w,h):
 im=Image.open(p);a,b=im.size;scale=min(w/a,h/b);ww=a*scale;hh=b*scale;s.shapes.add_picture(str(p),Inches(x+(w-ww)/2),Inches(y+(h-hh)/2),width=Inches(ww),height=Inches(hh))
S={m:json.loads((O/m/'summary100.json').read_text()) for m in ['B00','C01','C02']};M=list(csv.DictReader((O/'comparison100.csv').open()));late=list(csv.DictReader((O/'late-window-statistics.csv').open()));L={q['model']:q for q in late if q['window_start']=='90'}
s=slide('隔壁の向きを±1°変え、出口側の流れ方を比較する');pic(s,O/'figures/shape-comparison.png',.3,.9,9.6,5.9);text(s,10.0,1.1,3.0,5.5,'B00：基準\n\nC01：出口側の左右領域を広げる\n\nC02：出口側の左右領域を狭める\n\n36管の位置・内径、球面形状、3領域は維持。\nOUT06付近の隔壁移動は約±0.66 mm。',18)
s=slide('出口流量は形状差と反復中の変化を両方見る');pic(s,O/'figures/18-outlet-flow-comparison.png',.2,.9,12.9,4.9);text(s,.6,5.9,12.1,.9,'棒：50〜100反復の中央値／線：その区間の最小〜最大／白丸：100反復\n同じ総流量0.23 kg/s、各領域0.07667 kg/s。出口流量は直接指定していない。',17)
s=slide('出口の大小関係は、100反復までに変わり得る');pic(s,O/'figures/selected-outlet-rank-late90-100.png',.4,1.0,12.4,4.5);notes=[]
for m in ['B00','C01','C02']:
 flips=[q for q in S[m]['selected_pair_raw_zero_crossings'] if q['region']=='left' and q['to_iteration']>20];fl='、'.join(str(q['to_iteration']) for q in flips) or 'なし';notes.append(f"{m}：左側ペアの符号反転 {fl}。終盤90〜100の最大流量変動幅 {float(L[m]['max_outlet_range_percent']):.2f}%")
text(s,.6,5.6,12,.95,'\n'.join(notes),16);text(s,.6,6.65,12,.25,'反復は物理時間ではない。小差の反転は図の±0.01 g/sの灰色帯でも確認する。',12,color=muted)
s=slide('同じ内部球面で低速域の位置と面積を調べる');pic(s,O/'figures/velocity100-same-scale.png',.25,.85,12.8,5.2);text(s,.6,6.05,12.0,.7,'評価面：r=46.4 mm。低速：速さ0.5 m/s未満。色範囲は全モデル共通。\n水の内部を通る面の速度であり、壁面速度や熱伝達率とは区別して評価する。',17)
s=slide('圧力損失は、終盤の変動幅も含めて比較する');pic(s,O/'figures/pressure-loss-comparison.png',.3,.95,12.7,4.8);text(s,.6,5.8,12,.95,'入口・出口の全圧を流量で重み付けして比較。全圧＝静圧＋動圧。\n出口静圧が0 Paでも、動圧は0ではない。100反復の値だけでポンプ動力を決定しない。',18)
s=slide('100反復時点の結果と、ここから検証すること');headers=['モデル','左の偏り %','中央 %','右 %','低速面積率 %','全圧損失 kPa'];table=s.shapes.add_table(4,6,Inches(.5),Inches(1.05),Inches(12.3),Inches(1.8)).table
for j,h in enumerate(headers):table.cell(0,j).text=h
for i,q in enumerate(M,1):
 vals=[q['model'],*[f'{float(q[k]):.2f}' for k in ['left_spread_percent','center_spread_percent','right_spread_percent','common_low_fraction_lt0p5_percent']],f"{float(q['total_pressure_loss_Pa'])/1000:.3f}"]
 for j,v in enumerate(vals):table.cell(i,j).text=v
for row in table.rows:
 for c in row.cells:
  for p in c.text_frame.paragraphs:p.font.name='Noto Sans CJK JP';p.font.size=Pt(17)
text(s,.6,3.1,12,.6,'低速面積率は3モデル共通の水領域。偏り＝(最大−最小)/平均×100。',15,color=muted)
text(s,.6,3.9,12,2.6,'・100反復は予備比較。形状による改善効果と最終順位はまだ確定しない。\n・次は100→200反復を提案。今回は未実行。流量・面積・圧損の差が保たれるかを見る。\n・入口配分I01/I02は別系列。IN01/IN06を±10%、各領域合計を維持する。\n・出口管のE01/E02は保留。有望案を選んでからSTAR-CCM+で検証する。',20)
s=slide('保存容量と入口配分ケースの扱い');I=R/'inlet-capacity-decision.json';msg=json.loads(I.read_text())['user_summary_ja'] if I.exists() else '入口ケースの容量判定は構造3ケースの保存後に行う。';text(s,.7,1.1,11.9,1.8,msg,20)
text(s,.7,3.15,11.9,2.9,'I01：IN01 0.01406 kg/s、IN06 0.01150 kg/s\nI02：IN01 0.01150 kg/s、IN06 0.01406 kg/s\n他16入口は各0.01278 kg/s。中央・右の条件は変更しない。\n\n元のCAD・メッシュ・結果は削除せず、計算用に新しく作った重複のみ解放。\n今回の100反復の全場は別ディレクトリに保存している。',19)
s=slide('補足：低速域の面積は反復でどう変わるか');pic(s,O/'figures/low-speed-area-history.png',.4,1.0,12.4,4.8);text(s,.6,6.0,12,.7,'各モデルの水領域と、3モデルに共通する水領域の両方で比較。\n隔壁が移動して水でなくなった面積を、低速域の改善に数えないようにする。',18)
r.save(O/'seminar-comparison.pptx');print('Eight seminar slides written',flush=True)
