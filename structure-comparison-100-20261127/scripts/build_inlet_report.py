from pathlib import Path
import sys,json,csv,re,base64,html
sys.path.insert(0,'/tmp/tbm-report-deps')
import markdown
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.dml.color import RGBColor
from PIL import Image
R=Path(__file__).resolve().parent;O=Path('/workspace/TBM/structure-comparison-100-20261127');D=O/'inlet-comparison';models=['B00','I01','I02'];M=list(csv.DictReader((D/'comparison100.csv').open()));S={m:json.loads((O/m/'summary100.json').read_text()) for m in models};P=list(csv.DictReader((D/'paired-differences-against-B00.csv').open()));A=list(csv.DictReader((D/'low-speed-area-history.csv').open()));G=list(csv.DictReader((O/'all-five-comparison100.csv').open()));L=list(csv.DictReader((O/'late-window-statistics.csv').open()));L={q['model']:q for q in L if q['window_start']=='90'}
def f(v,d=3):return f'{float(v):.{d}f}'
rows=[]
for q in M:rows.append('| '+q['model']+' | '+f(q['common_low_fraction_lt0p5_percent'])+' | '+f(q['left_spread_percent'])+' | '+f(float(q['total_pressure_loss_Pa'])/1000)+' | '+f(q['left_OUT06_minus_OUT01_g_s'],4)+' |')
combined=[]
for q in G:combined.append('| '+q['model']+' | '+f(q['global_common_low_fraction_lt_0p5_percent'])+' | '+f(q['model_water_low_fraction_lt_0p5_percent'])+' | '+f(q['left_spread_percent'])+' | '+f(float(q['total_pressure_loss_Pa'])/1000)+' |')
a90=next(q for q in A if q['model']=='I02' and q['region']=='ALL' and q['mask']=='common_water' and q['iteration']=='90');a100=next(q for q in A if q['model']=='I02' and q['region']=='ALL' and q['mask']=='common_water' and q['iteration']=='100');drift=float(a100['low_fraction_lt_0p5_percent'])-float(a90['low_fraction_lt_0p5_percent']);diff=next(q for q in P if q['model']=='I02' and q['metric'].startswith('low_fraction') and q['region']=='ALL')
base=S['B00']['final_boundary'];resources=[]
for m in ['I01','I02']:
 s=S[m];seconds=float(re.search(r'real_seconds ([\d.]+)',s['solver_time']).group(1));resources.append(f"| {m} | {seconds/60:.1f}分 | {s['sampled_peak_solver_sum_RSS_GiB']:.2f} GiB | {f(L[m]['max_outlet_range_percent'])}% | {f(L[m]['pressure_range_percent'])}% |")
md=f'''# 入口配分I01・I02：100反復の予備比較

**B00の形状・メッシュを固定し、IN01とIN06の流量だけを逆向きに変更した2ケースを、同じ元の一様初期場から100反復まで実行した。I02では低速面積の減少傾向があるため、次の確認候補とする。収束解での改善や最適配分は確定していない。**

## 変更した条件

| ケース | IN01 kg/s | IN06 kg/s | 他16入口 kg/s | 総量 kg/s |
|---|---:|---:|---:|---:|
| B00 | 0.012777778 | 0.012777778 | 各0.012777778 | 0.23 |
| I01 | 0.014055556（+10%） | 0.011500000（−10%） | 同上 | 0.23 |
| I02 | 0.011500000（−10%） | 0.014055556（+10%） | 同上 | 0.23 |

左・中央・右の各領域合計は、それぞれ0.0766667 kg/sに保った。出口18面はすべてゲージ静圧0 Paであり、出口流量を直接指定していない。IN01は左側の外周端寄り、IN06は左側の隔壁寄り。入口番号と同じ番号の出口が一対一につながる形状ではない。

290℃・15.5 MPa相当の一定物性、等温非圧縮、SST k–ω、一次風上、圧力・速度の緩和、4並列はB00と同じ。I01/I02だけにB00の途中場を与える方法は使わず、元の0反復の一様初期場から計算した。B00の既存20反復と、その後の21〜100反復の結果を再利用し、B00を重複実行していない。

## 100反復で得た結果

| ケース | 低速面積率 % | 左6出口の偏り % | 全圧損失 kPa | OUT06−OUT01 g/s |
|---|---:|---:|---:|---:|
{chr(10).join(rows)}

低速は内部球面r=46.4 mmで速さ0.5 m/s未満。ここでは同形状3ケースの共通水領域を使った。偏りは(最大出口流量−最小)/平均×100で、各領域内の6本に対して計算した。

- **I01**：低速面積率がB00より約0.231ポイント増え、100反復の左側流量偏りも少し大きい。
- **I02**：低速面積率がB00より約0.181ポイント減った。左領域だけでは約7.377%から6.654%へ、約0.723ポイントの減少。中央・右の低速面積率は変わっていない。
- **圧損**：I01/I02とも流量で重み付けした全圧損失がB00より約7.3 Pa（約0.22%）増えた。I02の静圧差は約5.4 Pa小さいが、動圧と流量重みを含む全圧損失では増加している。静圧差だけで必要なポンプ仕事が減ったとは判断しない。
- **流量分配**：I02の左側偏りは1.377%から1.348%へ小さくなるが、その差は約0.029ポイントと小さい。出口均等化の達成を断定する根拠にはしない。

![18出口流量](figures/18-outlet-flow-comparison.png)

## 内部の流れと低速域

![速度分布](figures/velocity100-same-scale.png)

![低速面積履歴](figures/low-speed-area-history.png)

![低速域の全周](figures/low-speed-location100-unrolled.png)

I02の低速面積率は、保存した50〜100反復のすべての時点でB00より小さかった。ただし、その差は{float(diff['window_min_difference']):.3f}〜{float(diff['window_max_difference']):.3f}ポイントと変わっている。I02自身の低速面積率も90→100反復で{drift:+.3f}ポイント変化した。**有限の反復区間では方向性が見える一方、絶対値はまだ落ち着いていない。**

変更した入口がある左領域で主に応答が見られた。3水領域は隔壁で分離されているため、中央・右に生じるごく小さい数値差は、線形解法の停止判定や反復履歴も考慮し、領域間を水が移動した結果とは扱わない。

壁に沿う低速には無滑り境界層の影響も含まれる。速度が低いという事実だけで剥離・再循環とは決めず、流向・流線・壁からの距離をそろえた断面で確認する。また、熱流束を与えていないため、熱伝達率や壁温低減を直接確認した結果ではない。

## 圧損と反復による変化

![全圧損失](figures/pressure-loss-comparison.png)

![流量の大小関係](figures/selected-outlet-rank-history.png)

全圧はp_t=ρp+ρ|U|²/2。OpenFOAMのpは密度で割った圧力なのでρを掛けてPaに換算し、入口・出口の各面を流量で重み付けした。100反復の保存場のU・p・phiから独立に再計算し、モニター値との一致も確認済みである。

90〜100反復の出口流量の変動幅は最大約0.53〜0.55%、全圧損失は約2.55〜2.58%である。I02の約0.22%の圧損増加よりも区間内の変化が大きいため、最終的な損失の増減は追加反復で確認する。定常反復は物理時間ではなく、残差や流量の変化を渦放出の周期と解釈しない。

## 構造案との比較で面積定義をそろえる

同じB00でも、[構造比較](../README.md)の共通水領域はC01/C02の隔壁移動分を除くため、この入口比較より狭い。B00の場を再計算したのではなく、集計面の定義が異なる。

以下は**全5ケースに共通する同じ水領域**で集計し直した表である。各モデル自身の水領域での面積率も併記した。入口変更と隔壁変更はそれぞれB00に対する別の比較として扱い、両方を同時に加えたモデルは作っていない。

| ケース | 全5共通水域の低速面積率 % | 各モデル水域の低速面積率 % | 左6出口の偏り % | 全圧損失 kPa |
|---|---:|---:|---:|---:|
{chr(10).join(combined)}

[全5ケースの同一評価面のCSV](../all-five-comparison100.csv)。C02はモデル自身の全水領域ではB00とほぼ同じであり、低速域低減の確定的な成果とは扱わない。

## 実行・保存の確認

| ケース | 0→100実測時間（4並列） | 観測した最大ソルバーRSS合計 | 終盤の最大出口流量変動幅 | 終盤の全圧損失変動幅 |
|---|---:|---:|---:|---:|
{chr(10).join(resources)}

時間は起動と評価面の出力を含み、分割・再構成は別。RSSは共有ページを重複計上する可能性がある。20反復で6方程式の有限値・4並列・流量・メモリを確認し、100まで続けた。I01の初期数反復ではプロファイラーのプロセス特定方法を修正したため、メモリ値は取得できた時点の観測最大値である。

作業ディスクの空きが少なかったため、既存と同じOpenFOAM 2412・OpenMPI 4.1.6のバイナリと主要ライブラリの一致をSHAで確認し、RAM一時領域に並列メッシュと再構成の一時データを置いた。計算は64bit、保存は12桁で変更していない。**全ケースの最終100反復場と全評価面履歴は、SHA確認して作業ディスクに保存した。再接続後も最終場の一致を確認できており、結果の保持はRAM一時領域に依存しない。** 元のCAD・メッシュ・結果は削除していない。

## 次の確認案

1. 構造比較はB00・C01・C02の100→200反復を同条件で提案する。出口流量の順位・低速面積・全圧損失の差が保たれるかを見る。
2. 入口配分ではI02を継続確認の候補とする。約0.18ポイントの低速面積差と圧損の増加傾向が、追加反復でも残るかを調べる。I01の優先度は下げる。
3. 保存済みの全ケース100反復と元データを保持するため、次のCFD前に追加の保存領域を確保する。追加2 GiB以上を目安とし、実際の対象ケース数で再見積もりする。

200反復の計算は今回実行していない。出口管変更E01/E02も保留した。I02を最適案と決めず、構造案の確認と並行して候補を絞る。

[入口配分のゼミ用スライド](inlet-comparison.pptx) / [構造比較の資料](../README.md)
'''
(D/'README.md').write_text(md);body=markdown.markdown(md,extensions=['tables'])
for p in (D/'figures').glob('*.png'):
 if f'src="figures/{p.name}"' in body:body=body.replace(f'src="figures/{p.name}"','src="data:image/png;base64,'+base64.b64encode(p.read_bytes()).decode()+'"')
(D/'report.html').write_text('<!doctype html><html lang="ja"><meta charset="utf-8"><title>I01 I02入口配分比較</title><style>body{font-family:system-ui,sans-serif;max-width:1100px;margin:35px auto;padding:0 20px;line-height:1.75;color:#18334b}img{max-width:100%}table{border-collapse:collapse;font-size:.9em}td,th{border:1px solid #b3c2cc;padding:6px}h1,h2{line-height:1.4}</style>'+body+'</html>')
r=Presentation();r.slide_width=Inches(13.333);r.slide_height=Inches(7.5)
def txt(s,x,y,w,h,t,size=19,bold=False):
 tf=s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h)).text_frame;tf.word_wrap=True
 for i,line in enumerate(t.split('\n')):
  p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.text=line;p.font.name='Noto Sans CJK JP';p.font.size=Pt(size);p.font.bold=bold;p.font.color.rgb=RGBColor.from_string('17384F')
def slide(t):
 s=r.slides.add_slide(r.slide_layouts[6]);txt(s,.4,.15,12.5,.55,t,25,True);txt(s,.4,7.1,12.4,.23,'入口配分だけの比較｜100反復・未収束｜E01/E02保留、200反復は未実行',11);return s
def pic(s,n,x,y,w,h):
 p=D/'figures'/n;a,b=Image.open(p).size;k=min(w/a,h/b);ww=a*k;hh=b*k;s.shapes.add_picture(str(p),Inches(x+(w-ww)/2),Inches(y+(h-hh)/2),width=Inches(ww),height=Inches(hh))
s=slide('入口配分だけを変更：I02を次の確認候補にする');txt(s,.65,1.0,12,1.25,'I01：IN01 +10%、IN06 −10%／I02：逆方向\n総入口0.23 kg/s、各領域0.07667 kg/s、B00形状・メッシュは維持。',21)
t=s.shapes.add_table(4,4,Inches(.65),Inches(2.6),Inches(12),Inches(1.7)).table
for j,v in enumerate(['ケース','低速面積率 %','左出口の偏り %','全圧損失 kPa']):t.cell(0,j).text=v
for i,q in enumerate(M,1):
 for j,v in enumerate([q['model'],f(q['common_low_fraction_lt0p5_percent']),f(q['left_spread_percent']),f(float(q['total_pressure_loss_Pa'])/1000)]):t.cell(i,j).text=v
for row in t.rows:
 for c in row.cells:
  for p in c.text_frame.paragraphs:p.font.size=Pt(20);p.font.name='Noto Sans CJK JP'
txt(s,.65,4.75,12,1.6,'I02：低速面積率 −0.181ポイント、全圧損失 約+7 Pa。\n左側の流量偏りの差は小さい。改善の確定・最適化の判断は保留。\n低速面積はr=46.4 mm、0.5 m/s未満。同形状3ケースの水領域。',20)
s=slide('同じ形状・視点・色範囲で速度分布を比較');pic(s,'velocity100-same-scale.png',.25,.85,12.8,5.15);txt(s,.65,6.05,12,.75,'同じ元の一様初期場から100反復。変更は左領域の入口2本だけ。\n図は水内部の評価面であり、壁面温度・熱伝達率の結果ではない。',18)
s=slide('I02では低速面積が小さい傾向が続く');pic(s,'low-speed-area-history.png',.4,1.0,12.4,4.8);txt(s,.65,6.0,12,.85,f'50〜100反復の保存時点でI02はB00より低い。ただしI02自身も90→100で{drift:+.3f}ポイント変化。\n差の方向と絶対値の安定性を分けて確認する。',18)
s=slide('低速域の減少と圧損の増加を同時に評価する');pic(s,'pressure-loss-comparison.png',.4,1.0,12.4,4.7);txt(s,.65,5.9,12,.9,'I02の100反復での全圧損失は約0.22%増加。終盤の圧損変動幅は約2.58%。\n追加反復で差が保たれるかを確認する。200反復へは進めていない。',19)
r.save(D/'inlet-comparison.pptx');print('Inlet report, self-contained HTML, four slides written',flush=True)
