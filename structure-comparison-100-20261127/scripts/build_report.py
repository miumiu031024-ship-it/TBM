from pathlib import Path
import csv,json,html,base64,re,datetime,shutil,sys,subprocess
sys.path.insert(0,"/tmp/tbm-report-deps")
R=Path(__file__).resolve().parent;O=Path('/workspace/TBM/structure-comparison-100-20261127')
subprocess.run([sys.executable,str(R/'extra_figures.py')],check=True) if not (O/'figures/outlet-deviation100.png').exists() else None
subprocess.run([sys.executable,str(R/'root_diagnostics.py')],check=True) if not (O/'root-reverse-diagnostics100.csv').exists() else None
pending=O/'inlet-comparison/README.md'
if not pending.exists():
 pending.parent.mkdir(exist_ok=True);pending.write_text('# 入口配分I01/I02の比較\n\n構造3ケースの後に実行する別系列。現段階では設定・容量確認までで、CFD検証済みの結果ではない。\n\nI01はIN01 +10%、IN06 −10%。I02は逆。総量0.23 kg/sと各領域0.0766667 kg/sを維持し、B00形状・同じ元の一様初期場を使う。実行後にこのページへ結果を追記する。\n')
models=['B00','C01','C02'];S={m:json.loads((O/m/'summary100.json').read_text()) for m in models};M=list(csv.DictReader((O/'comparison100.csv').open()));paired=list(csv.DictReader((O/'paired-differences-against-B00.csv').open()));late=list(csv.DictReader((O/'late-window-statistics.csv').open()));life={q['model']:q for q in late if q['window_start']=='90'}
def f(x,d=2):return f'{float(x):.{d}f}'
rows=[]
for q in M:
 rows.append('| '+q['model']+' | '+' | '.join([f(q[k]) for k in ['left_spread_percent','center_spread_percent','right_spread_percent','common_low_fraction_lt0p5_percent']])+f" | {float(q['total_pressure_loss_Pa'])/1000:.3f} | {f(q['global_mass_imbalance_percent'],4)} |")
ranklines=[]
for m in models:
 s=S[m];flips=[q for q in s['selected_pair_raw_zero_crossings'] if q['to_iteration']>20];msg='、'.join(f"{'左OUT06−01' if q['region']=='left' else '右OUT13−18'}：{q['from_iteration']}→{q['to_iteration']}反復"+('（差は0.01 g/s以内）' if q['within_0p01_gs_tie_band'] else '') for q in flips) or '20〜100反復では指定ペアの符号反転なし'
 ranklines.append(f"- **{m}**：{msg}。終盤90〜100反復の出口流量変動幅は最大{f(life[m]['max_outlet_range_percent'])}%、全圧損失の変動幅は{f(life[m]['pressure_range_percent'])}%。")
observations=[]
for m in ['C01','C02']:
 a=[q for q in paired if q['model']==m];q=next(q for q in a if q['metric'].startswith('low_fraction') and q['region']=='ALL');p=next(q for q in a if q['metric']=='total_pressure_loss_Pa');direction={'lower at every saved point':'全保存時点でB00より低い','higher at every saved point':'全保存時点でB00より高い','sign changes or tie':'差の符号が途中で変わる、または同値となる'}
 observations.append(f"- **{m}**：共通水領域の低速面積率は100反復でB00との差が{float(q['endpoint_difference']):+.2f}ポイント。50〜100反復の保存時点では{direction[q['window_direction']]}（差の範囲{float(q['window_min_difference']):+.2f}〜{float(q['window_max_difference']):+.2f}ポイント）。全圧損失の差は100反復で{float(p['endpoint_difference']):+.1f} Pa、区間内では{float(p['window_min_difference']):+.1f}〜{float(p['window_max_difference']):+.1f} Pa。これは起動途中の形状感度であり、収束解での設計順位ではない。")
area=list(csv.DictReader((O/'low-speed-area100.csv').open()));lowtable=[];thresholdnotes=[]
for m in models:
 own=next(q for q in area if q['model']==m and q['region']=='ALL' and q['mask']=='model_water');com=next(q for q in area if q['model']==m and q['region']=='ALL' and q['mask']=='common_water');lowtable.append('| '+m+' | '+' | '.join(f(q[k],3) for q,k in [(own,'low_fraction_lt_0p5_percent'),(com,'low_fraction_lt_0p5_percent'),(own,'low_fraction_lt_0p2_percent'),(com,'low_fraction_lt_0p2_percent')])+' |')
 if m!='B00':
  b=next(q for q in area if q['model']=='B00' and q['region']=='ALL' and q['mask']=='common_water');d5=float(com['low_fraction_lt_0p5_percent'])-float(b['low_fraction_lt_0p5_percent']);d2=float(com['low_fraction_lt_0p2_percent'])-float(b['low_fraction_lt_0p2_percent'])
  thresholdnotes.append(f'{m}の共通水領域でのB00との差は、0.5 m/s未満が{d5:+.3f}ポイント、0.2 m/s未満が{d2:+.3f}ポイント。'+('しきい値によって差の方向が変わるため、一つのしきい値だけで改善とまとめない。' if d5*d2<0 else 'どちらも100反復の予備値として扱う。'))
global_rows=[]
for q in csv.DictReader((O/'all-five-comparison100.csv').open()):global_rows.append('| '+q['model']+' | '+f(q['global_common_low_fraction_lt_0p5_percent'],3)+' | '+f(q['model_water_low_fraction_lt_0p5_percent'],3)+' | '+f(q['left_spread_percent'],3)+' | '+f(float(q['total_pressure_loss_Pa'])/1000,3)+' |')
resources=[]
for m in models:
 s=S[m];t=float(re.search(r'real_seconds ([\d.]+)',s['solver_time']).group(1));resources.append(f"| {m} | {t/60:.1f}分 | {s['sampled_peak_solver_sum_RSS_GiB']:.2f} GiB | {sum(p.stat().st_size for p in (R/m/'100').rglob('*') if p.is_file())/1024**2:.1f} MiB |")
I=R/'inlet-capacity-decision.json';idat=json.loads(I.read_text()) if I.exists() else None
inlet='I01/I02は構造比較の後に容量を判定する。' if not idat else idat['user_summary_ja']
readme=f'''# B00・C01・C02：100反復までの構造比較

**3ケースとも既存20反復を再利用し、21〜100反復だけを追加した。100反復は収束解ではなく、流れの変化を比較する予備結果である。** 元のCAD、元のメッシュ、元の20反復保存場は変更していない。E01/E02は保留した。

## まず分かったこと

{chr(10).join(observations)}

同じB00でも出口流量の大小関係が反復で変化した。したがって、1枚の100反復図だけから「均等化できた」とは判断できない。以下の数値表は同じ到達反復での比較であり、物理時間の平均値ではない。

## 100反復時点の比較

偏りは各領域6出口の **(最大流量−最小流量)/平均流量×100**。低速面積率は内部球面r=46.4 mm上の速さ0.5 m/s未満で、3モデルに共通する水領域を使う。

| モデル | 左の偏り % | 中央の偏り % | 右の偏り % | 共通水領域の低速面積率 % | 全圧損失 kPa | 全体の質量不釣合い % |
|---|---:|---:|---:|---:|---:|---:|
{chr(10).join(rows)}

全圧損失と静圧差は別に保存した。全圧は p_t=ρp+ρ|U|²/2、各入口・出口を符号付き流量で重み付けした。ここでOpenFOAMのpは密度で割った圧力（単位m²/s²）なのでρを掛けてPaへ換算している。出口0 Paはゲージ静圧であり、出口の動圧は0ではない。流れがまだ定常解を満たさない間の損失値は、最終的なポンプ動力の設計値ではない。

![形状比較](figures/shape-comparison.png)

## 隔壁だけを変更した比較

- **B00**：元の基準形状。隔壁の回転なし。
- **C01**：隔壁を±1°回転し、出口側の左右領域を広げた。入口側の左右領域は狭くなる。OUT06付近y≈38 mmでは隔壁中心がB00から約0.663 mm移動する。
- **C02**：C01と逆回転。出口側の左右領域を狭め、入口側を広げた。

球面の内外形、36本の管の位置・内径・長さ、3領域の分離を維持した。図の色は水領域と隔壁の位置を表し、速度の色ではない。今回、新しいCADは作成していない。既存の修正済みメッシュを再利用した。これは水領域の流動比較であり、透明模型の密閉・製造方法や実機隔壁の強度を検証した結果ではない。

出口側を広げると分岐部での速度や損失を減らせる可能性がある一方、流れが拡大して減速し、低速域が広がる可能性もある。狭める案では低速域へ流れを導けても局所加速と損失が増える可能性がある。入口側も同時に逆方向に変わるので、出口幅だけを単独に変えた実験とは解釈しない。

## 出口流量の分布と反復による変化

![18出口](figures/18-outlet-flow-comparison.png)

棒は50〜100反復の中央値、エラーバーはその区間の最小〜最大、白丸は100反復である。エラーバーは信頼区間でも実際の時間変動でもない。

[平均からの流量偏差の拡大図](figures/outlet-deviation100.png)と[残差の履歴](figures/residual-history.png)も保存した。

![大小関係の履歴](figures/selected-outlet-rank-history.png)

[90〜100反復の拡大図](figures/selected-outlet-rank-late90-100.png)で、ゼロ付近の小さな差も確認できる。

{chr(10).join(ranklines)}

±0.01 g/sを「ほぼ同じ」の帯として補助表示した。符号が変わっても、ごく小さい差なら大きな流量逆転とは呼ばない。反復1〜20の既存履歴も図に含むが、今回その計算は繰り返していない。OUT番号は[管位置表](ports.csv)のCAD座標に対応する。STAR-CCM+と番号の向きが一致しているかは別途確認が必要である。

## 低速域の面積と位置

![速度分布](figures/velocity100-same-scale.png)

![低速域](figures/low-speed-location100.png)

[全周の低速域を示した球面展開図](figures/low-speed-location100-unrolled.png)では、出口側視点の裏に隠れる低速域も確認できる。

[同一球面位置での速さの差（C01/C02−B00）の展開図](figures/speed-difference100-unrolled.png)も用意した。赤は速さの増加、青は減少を示す。しきい値を下回る面積の図と合わせて解釈する。

![低速面積の履歴](figures/low-speed-area-history.png)

速度図は壁面そのものではなく、水の内部を通る球面r=46.4 mmの3成分速度の大きさである。同じ視点・縮尺・色範囲を用いた。主図の1.5 m/sを超える値は赤に飽和するため、[0〜4 m/s版](figures/velocity100-full-range.png)も保存した。無滑り壁面では速度が0になるため、壁面を低速域評価に使っていない。

面積は10万点の等面積半球サンプリングで求めた。点が水領域に入るかを全モデル・保存反復で検査し、各モデル自身の水領域と共通水領域を分けて集計した。隔壁が移動して水でなくなった点が、見かけの低速域減少に数えられることを避けた。共通領域も変更部のすべてを代表するわけではないため、両方の値を併記する。r=45.2/47.6 mm、しきい値0.2 m/sの補助集計も保存した。

同じ100反復でも、しきい値と水領域の定義をそろえて比較する。

| モデル | 各モデル水域・0.5 m/s未満 % | 共通水域・0.5 m/s未満 % | 各モデル水域・0.2 m/s未満 % | 共通水域・0.2 m/s未満 % |
|---|---:|---:|---:|---:|
{chr(10).join(lowtable)}

{chr(10).join(thresholdnotes)}

隔壁に沿う低速帯には、無滑り壁近傍の境界層による低速も含まれ得る。帯の見た目だけで剥離・再循環と断定せず、壁からの距離をそろえた評価、流線、壁面せん断などで原因を分けて確認する。

これは**評価球面上の面積**であり、低速体積、全壁面の面積、熱伝達率ではない。等面積点の10万→5万点の比較は面積積分の感度確認で、CFDの格子依存性検証にはならない。今回は熱流束を与えておらず、温度低減や冷却性能の改善を直接確認した結果ではない。

## 圧力損失

![圧損比較](figures/pressure-loss-comparison.png)

![圧損履歴](figures/total-pressure-loss-history.png)

圧力は起動途中に大きく変動した。B00の40反復付近には全圧損失が一時的に負となる区間もあり、起動中の場がまだ定常のエネルギー収支を満たす解になっていないことに注意が必要である。この区間の値を最終的な損失の設計値として採用しない。全圧と流量は同じ反復の保存済み境界場からも独立に再計算して、モニターの値と一致することを確認した。終盤90〜100反復の変動も[数値表](late-window-statistics.csv)に記録した。残差の振動は定常解法の数値反復であり、物理的な渦放出周期を測定したものではない。

## 管入口内部の逆向き速度（保存済みデータによる補足）

[18出口管入口付近の逆向き速度面積率](figures/root-reverse-area100.png)と[OUT04の面内ベクトル・軸方向速度](figures/root-out04-directions100.png)を追加した。評価面は**Z=−1 mm、管入口から管内へ1 mm入った位置**である。管へ入る直前の球面内の断面とは位置が異なる。

流出方向は−Zなので、U_z>+0.01 m/sの点を「球面側へ戻る局所速度」と定義した。各管256点を用い、3モデル共通の有効点で近似面積率を求めた。1点が面積率の約0.4ポイントに相当するため、数点未満の差は細かい再サンプリングが必要である。出口境界面の負のphiによる逆流量は、別途、保存場から面ごとに積分している。

B00・C01では出口境界面に逆流がなくても、管入口内部には正のU_zがある点を確認した。したがって、出口の正味流量や境界面の逆流チェックと、内部の局所流向は分けて評価する。局所的な流向反転は確認できるが、3次元の閉じた再循環域の確定や、残差振動との因果関係の証明には、流線・周辺断面・必要に応じた物理時間解析が別途必要である。

## 同じにした条件と残る比較上の制限

| 項目 | 全3ケースの条件 |
|---|---|
| 流体 | 290℃、実圧15.5 MPa相当の一定物性水、等温・非圧縮 |
| 物性 | ρ=746.200955901462 kg/m³、ν=1.239443712658549×10⁻⁷ m²/s |
| 入口 | 合計0.23 kg/s、18入口等分、領域ごと0.0766667 kg/s |
| 出口 | 全18出口のゲージ静圧0 Pa、流出量は指定しない |
| 壁・乱流 | 無滑り、SST k–ω、元ケースと同じ壁関数 |
| 数値計算 | OpenFOAM v2412 simpleFoam、SIMPLEC、U/k/ωは一次風上 |
| 緩和・補正 | p=0.2、U/k/ω=0.3、非直交補正0 |
| 継続方法 | 各モデル自身の既存20反復を読み、21〜100反復を計算 |
| 保存 | 全場は100のみ。速度・圧力の評価断面は10反復おき、流量・圧損は毎反復 |

物性・乱流・離散化・解法辞書はSHA-256で同一と確認した。B00は5,037,651セル、C01は4,997,954セル、C02は4,997,775セル。C01/C02は以前に内部頂点6個ずつを1〜4 µm移動して小行列式セルを修正済みであり、今回追加修正していない。標準checkMesh合格という事実は残る凹セルや壁近傍解像度の影響が消えたことを意味しない。メッシュが完全に同一ではないため、数％程度の差を形状だけの確定効果としない。

また、このOpenFOAM予備解析は一次風上・短い起動過程の比較である。STAR-CCM+の1万反復時点の33〜34%という偏りを再現したという主張はしない。形状、境界、番号、離散化、壁処理、反復履歴の違いを揃えてから有望案をSTAR側で検証する。

## 保存容量と実測コスト

開始時の作業ディスク空き約2.52 GiB。構造3ケースでは、既存CAD・元のメッシュ・元の結果は削除せず、新しく作った並列用メッシュだけを可逆圧縮した。新しい並列20の重複は読み込み後に解放し、新しい並列100の重複は全場を再構成・有限値・要素数・ハッシュ確認した後に解放した。全3ケースの新しい単一領域100保存場は残している。新しいメッシュの圧縮時は展開後のSHA-256が圧縮前と一致することを確認した。原本保護の確認結果は[preservation-after.json](preservation-after.json)に記録する。

| モデル | 追加80反復の実測時間（4並列） | サンプル最大ソルバーRSS合計 | 100保存場 |
|---|---:|---:|---:|
{chr(10).join(resources)}

時間は純ソルバーと評価断面の書出しを含み、分割・再構成・事後処理は別。RSSは共有ページを重複して数える可能性があり、コンテナー全体の最大メモリは[resource-summary.json](resource-summary.json)を参照する。容量の事前・実測値と圧縮検証は付属ログに保存した。

## 全5ケースを同じ評価面で確認

I01・I02も100反復までの計算・保存・検査を完了した。以下は全5ケースに共通する同じ水領域にそろえた表であり、形状と入口配分は、それぞれB00に対して一つずつ変更した別ケースである。

| ケース | 全5共通水域の低速面積率 % | 各モデル水域の低速面積率 % | 左6出口の偏り % | 全圧損失 kPa |
|---|---:|---:|---:|---:|
{chr(10).join(global_rows)}

[同一評価面での全5ケースCSV](all-five-comparison100.csv)。I02は低速域低減の継続確認候補だが、全圧損失はB00より約7.3 Pa増えている。出口流量の偏りの差は小さく、最適案と判断した結果ではない。

各モデル自身の水領域で見ると、C02はB00とほぼ同程度である。共通水域と各モデル水域の両方の結果を使い、隔壁の移動で評価領域が変わる影響を考慮する。

## 入口配分I01/I02と、次の比較

{inlet}

- I01：IN01を+10%（0.0140555556 kg/s）、IN06を−10%（0.0115000000 kg/s）。
- I02：I01と逆。ほか16入口は0.0127777778 kg/s。左・中央・右の合計はそれぞれ0.0766667 kg/sのまま。
- B00と同じ形状・メッシュ・元の一様初期場を用い、変更を入口配分だけにする。IN番号と同番号のOUTが一対一につながるとは仮定しない。
- 入口配分の結果は[inlet-comparison/README.md](inlet-comparison/README.md)に別に整理する。
- I01/I02では、一時的な並列メッシュと再構成にRAM一時領域/tmpを使用した。OpenFOAM・MPI・主要ライブラリの同一性は`native-runtime-validation.json`に記録した。最終場は元の作業ディスクへSHA検証して保存した。保存精度は全ケース12桁、計算は64bit浮動小数点で統一した。再接続後に全5ケースの最終35場ファイルも保存時のSHAと一致することを確認した。
- E01/E02のCAD変更・計算は実行していない。

次に構造3ケースを**100→200反復**まで同条件で継続し、150〜200反復の流量、低速面積、圧損の傾向が保持されるかを確認することを提案する。時間の目安は今回の21〜100の実測から各80反復時間×100/80に、書出しと再構成を加える。200反復も到達しただけでは収束と扱わない。必要ならその時点の指標の傾きを見て次の区間を決める。今回200反復へは進めていない。追加計算前に保存領域を増やす必要があり、元データと全100反復場を保持したまま進める場合は追加2 GiB以上を目安に再見積もりする。既存100反復の保存場も残して200へ進めるため、次段階では計算時間だけでなく追加容量の確保を先に行う。必要容量の見積もりは`inlet-capacity-decision.json`にも記録した。

暫定的な判定目安は、直近50反復で出口流量の範囲/平均が各1%程度以内、圧損が1%程度以内、低速面積率が0.5ポイント程度以内かを見て、差が変動幅より大きく同じ方向を保つこと。この数値は研究チームが決める実務上の目安であり、収束・検証を保証する普遍的な基準ではない。格子、二次精度、非定常化の検証は、構造感度を見た後の段階として残す。

## ゼミでの説明の例

「隔壁の角度を変えることで、出口付近への流れの向きと流量配分が変わるかをOpenFOAMで調べた。今回は既存の500万セル前後のメッシュを使い、同じ条件で100反復まで進めた。流量分配・内部の低速面積・全圧損失に違いが見える一方、同じ基準形状でも反復に伴って出口の大小関係が変わった。したがって、現段階では構造に対する起動途中の応答を示す結果として整理し、追加反復で差が持続するかを確認した後、有望案をSTAR-CCM+で検証する。」

## 再利用用ファイル

- [構造比較のゼミ用スライド](seminar-comparison.pptx)、[画像と表のHTML](report.html)
- [入口配分の4枚のスライド](inlet-comparison/inlet-comparison.pptx)、[入口配分の考察](inlet-comparison/README.md)
- [100反復の一覧](comparison100.csv)、[B00との差の反復履歴集計](paired-differences-against-B00.csv)
- 各モデルの`boundary-history.csv`、`18-outlet-statistics.csv`、`residuals.csv`、`native-boundary-validation100.csv`
- 各モデルの`surfaces/*.npz`（リポジトリに保存、配布ZIPからは容量節約のため除外）：固定評価点に対応する20/100反復のp・U・有効点。CSVに面積定義を保存。
- `evidence/`：ソルバーログ、辞書、再構成検証、容量検証。`scripts/`：今回使った後処理・実行スクリプト。
- 全500万セルのメッシュ・全場はこの配布ZIPに含めない。保存場所は`/workspace/scratch/tbm-structure-100-20261127/{{B00,C01,C02}}/100`。原本メッシュは各ケースの`constant/polyMesh`リンク先にある。

※ 結論は予備比較である。構造案の採否、低速域の確定改善、熱的性能の優劣は、今回の100反復だけでは決めていない。
'''
(O/'README.md').write_text(readme)
# Self-contained HTML uses only selected essential figures, no network/CDN.
try:
 import markdown
 body=markdown.markdown(readme,extensions=['tables','fenced_code'])
except ImportError:
 body='<pre style="white-space:pre-wrap">'+html.escape(readme)+'</pre>'
for p in (O/'figures').glob('*.png'):
 if p.name in ['shape-comparison.png','18-outlet-flow-comparison.png','selected-outlet-rank-history.png','velocity100-same-scale.png','low-speed-location100.png','low-speed-area-history.png','pressure-loss-comparison.png','total-pressure-loss-history.png']:
  u='data:image/png;base64,'+base64.b64encode(p.read_bytes()).decode();body=body.replace(f'src="figures/{p.name}"',f'src="{u}"')
(O/'report.html').write_text('<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>TBM構造比較100反復</title><style>body{font-family:system-ui,sans-serif;max-width:1100px;margin:35px auto;padding:0 20px;line-height:1.75;color:#18334b}img{max-width:100%;height:auto}table{border-collapse:collapse;font-size:.9em}td,th{border:1px solid #b3c2cc;padding:6px 10px}h1,h2{line-height:1.4}a{color:#075ba0}pre{overflow:auto}</style>'+body+'</html>')
print('Japanese report and self-contained HTML written',flush=True)
