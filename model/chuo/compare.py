"""試算結果を読み込み、ネット接続なしで使える比較表を再生成する。Python 3.10以上。"""
import csv,json
from pathlib import Path
P=Path(__file__).resolve().parent
def get(f,keys):
    def n(a):
        try:return round(float(a),7)
        except ValueError:return a
    with (P/'results'/(f+'.csv')).open(encoding='utf-8-sig') as fp:
        return [{k:n(row[k]) for k in keys.split()} for row in csv.DictReader(fp)]
d={}
titles={'base':'基本条件','pool':'1ICにつき1か所に集約','split':'全入口を方面別に分離','half':'入口の流入量が想定の半分','high':'入口の流入量が想定の1.5倍','double':'入口の流入量が想定の2倍','slow':'確認が1台12秒','turnout':'装備できない車の60%が来場','slow_turn':'転回が1台90秒','shift8':'短時間の班にも8時間分を支払い','compact':'低交通量の入口で兼務を拡大','hachioji_low':'八王子ICのみ流入量が半分','hachioji_high':'八王子ICのみ流入量が1.5倍','mon_ratio':'月曜早朝の大型車を月／木比で補正','mon_low':'日曜夜の大型車比率を5時まで維持','adverse':'転回難航と待ち時間の過小評価','adverse_plus':'転回難航に複数の費用増が重なる','custom':'利用者の追加条件'}
s=get('staffing','case points max_staff max_rankA max_lanes max_bays assign person_h labor expense fixed cost')
ic=get('ic_all','case zone name daily peak_flow max_lanes max_bays max_staff assign points cost fixed')
ec=get('economic','case zone A main_op timeB arrivals points max_staff cost fixed delay_cost_per_min')
for k,t in titles.items():
    a=next((v for v in s if v['case']==k),None)
    if a is None:continue
    d[k]={'label':t,'s':a,'ic':[v for v in ic if v['case']==k],'ec':[v for v in ec if v['case']==k]}
extra={v['zone']:v['main_op'] for v in get('editions','edition zone main_op') if v['edition']=='第7版'}
page="""<!DOCTYPE html>
<html lang="ja">
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>中央道の大雪時規制｜ICの人員と費用</title>
<style>
:root{--ink:#112f47;--green:#006962;--rust:#9b3e16;--line:#cfdddf;--dim:#4b6371;--soft:#e6f3f0}*{box-sizing:border-box}
body{margin:0;background:#f2f6f7;font:15px/1.65 'Yu Gothic UI','Hiragino Kaku Gothic ProN',Meiryo,sans-serif;color:var(--ink);font-variant-numeric:tabular-nums}
main{width:min(1140px,96%);margin:20px auto;padding:8px 16px 40px}header{border-bottom:3px solid var(--green);padding-bottom:11px}
b,th,h1,h2,h3{line-height:1.4}h1{font-size:clamp(22px,3.3vw,32px);margin:5px 0 6px;letter-spacing:.02em}h2{font-size:20px;margin:24px 0 8px}p{margin:3px 0 7px}
header small,summary{font-size:14px;font-weight:bold;color:var(--green)}button,select{font:inherit;color:var(--ink);background:white;border:1px solid #96abb9;border-radius:6px;padding:7px 10px;cursor:pointer;max-width:100%}button{font-size:14px;font-weight:600;padding:6px 12px}button:hover{background:var(--soft)}button:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible{outline:3px solid #008a98;outline-offset:2px}
.grid,.cards,.zones{display:grid;gap:12px}.grid{grid-template-columns:1.15fr 1fr 1fr 1fr;align-items:start}.grid label{font-weight:600;font-size:14px;display:block}.grid output{color:var(--green);float:right}.grid input,.grid select{display:block;width:100%;margin:8px 0 0}input[type=range]{accent-color:var(--green);height:21px;cursor:pointer}.grid select{font-size:14px;margin-top:5px}.card,.controls,.box,details{background:white;border:1px solid var(--line);border-radius:9px;padding:15px 17px}.controls{margin:14px 0}.controls .row{border-top:1px solid var(--line);margin:12px 0 0;padding-top:10px;gap:10px}
.dim,.info{color:var(--dim);font-size:13px}.info{margin:6px 0 0}.row{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}
.cards{grid-template-columns:repeat(4,1fr)}.card span{color:var(--dim);font-size:14px}.card strong{font-size:clamp(20px,2vw,26px);display:block;margin:1px 0}.card:nth-child(4){background:var(--ink);color:white}.card:nth-child(4) span,.card:nth-child(4) .dim{color:#d8e6ed}
.zones{grid-template-columns:1fr 1fr}.box h3{font-size:18px;margin:0}.box h3 small{font-size:13px;font-weight:400;color:var(--dim)}.good,.bad,.even{border-radius:6px;padding:9px 12px;margin-top:10px;font-weight:bold;font-size:16px;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}.good{background:var(--soft);color:var(--green)}.bad{background:#fff0e9;color:var(--rust)}.even{background:#ecf1f3}
.money{font-size:21px;white-space:nowrap}.bars{padding:8px 0}.track{height:8px;border-radius:3px;overflow:hidden;background:#ecf1f3;display:flex}.track i{display:block;height:100%}.bars .row{margin:6px 0 4px;font-size:14px}.bars .row b{margin-left:auto}.bars .row span{min-width:84px}.meas{display:grid;grid-template-columns:1fr 1fr;gap:6px 15px;margin-top:5px}.meas div{display:flex;justify-content:space-between;font-size:13px;align-items:center;gap:5px}.meas div b{white-space:nowrap}
details{margin-top:14px}summary{cursor:pointer}details p{margin:8px 0;font-size:14px}.table{overflow:auto;border-radius:8px;background:white;margin-top:10px;border:1px solid var(--line)}table{border-collapse:collapse;width:100%;font-size:14px;white-space:nowrap}th,td{text-align:right;padding:8px 12px}th{color:white;background:var(--ink);font-weight:600}tr:nth-child(even){background:#f3f7f8}tr:nth-child(odd){background:white}td:first-child,th:first-child{position:sticky;left:0;text-align:left;background:inherit;font-weight:600}th:first-child{background:var(--ink)}td:last-child{color:var(--green);font-weight:bold}td.staff{background-image:linear-gradient(90deg,#d7ede9 var(--w),transparent var(--w))}.info b{color:var(--ink)}.warn{border-left:3px solid #cd8249;padding-left:10px;font-size:14px;margin:14px 0}
@media(max-width:975px){.grid,.cards{grid-template-columns:1fr 1fr}.meas{grid-template-columns:1fr}}
@media(max-width:720px){body{font-size:14px}main{margin:6px auto;padding:9px}.zones,.grid{grid-template-columns:1fr}.cards,.grid{gap:8px}.controls,.box,.card,details{padding:12px}h2{font-size:18px}.meas{grid-template-columns:1fr 1fr}.meas div{display:block;font-size:13px}.meas b{display:block}.card span{font-size:13px}.card .dim{font-size:12px}.card strong{font-size:18px}.good,.bad,.even{font-size:15px;gap:4px}.money{font-size:18px}.grid input{margin:2px 0}.controls .row{font-size:13px}td,th{padding:7px}}
@media print{body,main{margin:0;width:100%;background:white;padding:0;font-size:11px}input[type=range],button{display:none}.zones,.cards,.grid{break-inside:avoid}.card,.box{padding:8px}.cards{grid-template-columns:repeat(4,1fr)}.table{overflow:visible}td,th{padding:5px;font-size:11px}#list{break-before:page}*{print-color-adjust:exact}}
</style>
<main><header><small>第8版　｜　2026年12月20〜21日</small><h1>中央道の本線と20ICで冬装備を確認する場合の費用</h1>
<p>本線4か所と各ICの追加運営費を含め、選別通行と一律通行止めを比べます。八王子側と諏訪側はそれぞれ独立した試算です。</p></header>
<section class="controls" aria-label="変更する条件"><div class="grid">
<label>検査条件<select id="case"></select></label>
<label>IC仮設費／1か所<output id="kitVal"></output><input type="range" id="kit" min="0" max="700" step="1"></label>
<label>ICでの追加遅れ<output id="delayVal"></output><input type="range" id="delay" min="0" max="60" step="1"></label>
<label>時間短縮便益の実現率<output id="shareVal"></output><input type="range" id="share" min="0" max="100" step="1"></label>
</div><p class="info" id="desc"></p>
<div class="row"><label><input type="checkbox" id="pay" checked> 本線でも休憩交代要員・事業主負担経費を計上（外すと第7版補足の旧本線配置）</label><button id="reset" type="button">基本条件に戻す</button></div></section>
<div class="cards" id="cards"></div>
<h2>一律通行止めと比べた費用差</h2>
<div class="zones" aria-live="polite"><article class="box" id="E"></article><article class="box" id="W"></article></div>
<p class="warn">両側で同じ車を含み得るため、費用差は合算できません。比較する費用は、利用者の時間損失と選別に伴う追加運営費です。道路管理者の支出削減額や、実際の通行可否を示すものではありません。</p>
<details><summary>設定の意味と計算方法</summary>
<p>検査条件を切り替えると、仮設費・追加遅れ・実現率を選択した条件の初期値に戻し、本線の労務費も第8版の基本設定に戻します。仮設費はIC入口の1か所につき1回です。代表検査所の仮設費は各側100万円を維持します。</p>
<p>時間短縮便益は、一律通行止めの時間損失額から選別通行の時間損失額を引いた額です。実現率はこの差額を何割確保できるかを示す仮定です。ICの配置を変えても、代表断面の交通流は各条件で固定します。利用者の経路変更や除雪頻度を改めて推定した値ではありません。</p>
<p>費用差 ＝ 時間短縮便益 × 実現率 − 代表検査所費 − IC運営費 − 追加遅れの時間価値。追加遅れは、第8版に含まれない時間だけを全検査希望車に同じ分数加えます。1台1分あたり小型43.74円、大型101.93円。実現率の低下と遅れに同じ原因を重ねないようにしてください。分岐時間は追加遅れをゼロから増やしたときに費用差がなくなる分数です。</p>
<p>代表検査所は上下各1か所、両側で計4か所です。基本設定は各所の12人に2人を加え、1か所あたり警備員Aを2人、Bを12人とし、事業主の必要経費も含めます。チェックを外すと本線だけ各所12人（A1人・B11人）で事業主負担経費を除く旧設定になります。代表検査所はICの条件変更によらず第8版の規制時間に合わせています。</p>
<p>入口の労務費は2026年3月の公共工事設計労務単価で積算しました。混雑の一般道への波及、事故、救援、除雪費の差、用地、予約システム、各JCTの追加配置は含みません。10cm/時級の強雪やホワイトアウトのおそれがある場合は、安全を優先して通行止めとすることが前提です。</p></details>
<div id="list" class="row"><h2>IC別の検査需要、人員、追加運営費</h2><label>表示範囲　<select id="filter"><option value="all">両側</option><option value="E">八王子側</option><option value="W">諏訪側</option></select></label></div>
<p class="dim">日量は通常時の対象方向の入口台数。最大台数は雪による出控えと装備状況を見込んだ時間当たりの検査希望車です。表の費用は本線の代表検査所と利用者の時間損失を含みません。</p>
<div class="table" tabindex="0"><table><thead><tr><th>IC名</th><th>場所数</th><th>日量（台）</th><th>最大（台/時）</th><th>確認レーン</th><th>装着枠</th><th>同時（人）</th><th>延べ（人回）</th><th>費用（万円）</th></tr></thead><tbody id="tbody"></tbody></table></div>
<p class="info"><span id="work"></span>各列の最大値は、各ICの時間帯ごとの必要数を集計しています。全体の最大値は各ICの最大値の単純合計と異なる場合があります。横幅が狭い場合は表を左右にスクロールできます。</p>
<p class="info">日量は異なる年の資料を使い、一部は出入の半数や隣接本線の交通量から推定しました。流入量の根拠と単価は別冊の7・17〜21・27ページ、計算式と出典は再計算データに収録しています。外部通信なしで動作します。</p>
<p><a href="条件別の比較表.html">本線の需要・流入枠を変える比較表を開く</a></p>
<noscript>この比較表はJavaScriptを有効にしてブラウザで開いてください。固定条件の結果は報告書でも確認できます。</noscript>
</main>
<script>
const D=__DATA__,extra=__EXTRA__, $=id=>document.getElementById(id);
const fmt=(v,d=0)=>v.toLocaleString('ja-JP',{maximumFractionDigits:d,minimumFractionDigits:d}),M=n=>fmt(n/10000,1)+'万円';
const label={base:'調布・国立府中・八王子と談合坂・双葉・諏訪湖の各スマートICを方面別に分け、他の14ICは各1か所です。確認1台6.3秒、平均転回36秒、装着15分、稼働率上限80%で設計します。',pool:'全ICで方向別の検査をまとめられると仮定します。実際に集約できるかは現地の構造によります。',split:'流入できる方向ごとに検査する場合です。片方向の入口は1か所です。',adverse:'装備できない車の60%が来場し、転回難航率20%、利用者は本線の待ちを実際の7割と見込みます。',adverse_plus:'転回難航の条件に、全方面別の配置、確認12秒、短い班も8時間分の支払い、仮設費100万円／か所を加えます。',compact:'確認200台/時以下、装着10枠以下、確認・転回各1系統なら共通要員を6人から3人に減らします。兼務の安全性は未検証です。',mon_ratio:'八王子側の月曜0〜5時の大型車に月／木の日計比を適用し、本線も補正します。',mon_low:'八王子側で日曜夜の大型車と平日の比を月曜5時まで維持し、本線も補正します。',custom:'利用者の設定を適用しています。仮設費の初期値は1万円単位に丸めます。'};
for(let [k,o] of Object.entries(D))$('case').add(new Option(o.label,k));
function init(){let q=D[$('case').value];$('kit').max=Math.max(700,Math.ceil(q.s.fixed/q.s.points/1e4));$('kit').value=Math.round(q.s.fixed/q.s.points/1e4);$('share').value=100;$('delay').value=0;$('pay').checked=true;render()}
function render(){
 const key=$('case').value,q=D[key],s=q.s,a=+$('kit').value*10000,b=+$('delay').value,g=+$('share').value/100,p=$('pay').checked;
 let ic=x=>x.cost-x.fixed+x.points*a;
 const main=q.ec.reduce((r,x)=>r+(p?x.main_op:extra[x.zone]),0),both=ic(s)+main;
 $('desc').textContent=label[key]||'基本条件から選択した項目を変更します。変更するのはIC入口の想定で、本線の時間損失は基本ケースと同じです。';
 $('work').textContent='20ICの延べ配置は'+fmt(s.assign)+'人回、'+fmt(s.person_h,1)+'人時です。';
 $('kitVal').textContent=fmt(a/1e4)+'万円';$('delayVal').textContent=b+'分';$('shareVal').textContent=fmt(g*100)+'%';
 const card=(title,v,note)=>'<div class="card"><span>'+title+'</span><strong>'+v+'</strong><div class="dim">'+note+'</div></div>';
 $('cards').innerHTML=card('20ICの検査場所',s.points+'か所','確認レーンは最大'+s.max_lanes+'本')+card('ICの最大同時配置',s.max_staff+'人','うち警備員Aは最大'+s.max_rankA+'人')+card('最大配置（本線＋IC）',fmt(s.max_staff+(p?56:48))+'人','本線'+(p?56:48)+'人とIC'+s.max_staff+'人')+card('追加運営費（本線＋IC）',M(both),'うちIC '+M(ic(s)));
 for(let x of q.ec){
  const z=x.zone,A=x.A,h=(A-x.timeB)*g,op=p?x.main_op:extra[z],c=ic(x),delay=b*x.delay_cost_per_min,free=h-op-c,B=A-free+delay,diff=A-B,top=Math.max(A,B),th=free/x.delay_cost_per_min;
  const bar=(name,v,color)=>'<div class="row"><span>'+name+'</span><b>'+M(v)+'</b></div><div class="track"><i style="background:'+color+';width:'+(100*v/top)+'%"></i></div>';
  const m=(key,v)=>'<div><span>'+key+'</span><b>'+v+'</b></div>';
  const tag=Math.abs(diff)<500?'even':diff>0?'good':'bad';
  $(z).innerHTML='<h3>'+(z==='E'?'八王子側 <small>25時間40分</small>':'諏訪側 <small>18時間</small>')+'</h3><div class="'+tag+'"><span>'+({good:'選別通行が安い',bad:'一律通行止めが安い',even:'ほぼ同額'})[tag]+'</span><span class="money">'+M(Math.abs(diff))+'</span></div><div class="bars">'+bar('一律通行止め',A,'#526e85')+bar('選別通行',B,diff<0?'#b15328':'#027368')+'</div><div class="meas">'+m('IC運営費',M(c))+m('代表検査所費',M(op))+m('追加遅れの費用',M(delay))+m('遅れの分岐点',th<0?'既に超過':fmt(th,1)+'分')+m('検査希望',fmt(x.arrivals)+'台')+m('入口の最大配置',x.max_staff+'人')+'</div>'
 }
 let arr=q.ic.filter(x=>$('filter').value==='all'||$('filter').value===x.zone),max=Math.max(...arr.map(x=>x.max_staff));
 $('tbody').innerHTML=arr.map(x=>'<tr><td>'+x.name+'</td><td>'+x.points+'</td><td>'+fmt(x.daily)+'</td><td>'+fmt(x.peak_flow)+'</td><td>'+x.max_lanes+'</td><td>'+x.max_bays+'</td><td class="staff" style="--w:'+x.max_staff/max*100+'%"><b>'+x.max_staff+'</b></td><td>'+fmt(x.assign)+'</td><td>'+fmt(ic(x)/1e4,1)+'</td></tr>').join('');
}
$('case').onchange=init;$('reset').onclick=()=>{$('case').value='base';$('filter').value='all';init()};
for(let i of ['delay','share','kit','pay','filter'])$(i).oninput=render;init();
</script></html>"""
page=page.replace('__DATA__',json.dumps(d,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')).replace('__EXTRA__',json.dumps(extra))
(P.parent/'IC別費用比較.html').write_text(page,encoding='utf-8')
