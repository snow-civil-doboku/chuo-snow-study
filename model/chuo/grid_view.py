"""結果CSVを読み込んで本線の条件別比較表を作成する。HTMLはネット接続不要。"""
import json,csv
from pathlib import Path
from html import escape
P=Path(__file__).resolve().parent
def get(name):
    def val(a):
        try:return round(float(a),7)
        except ValueError:return a
    with (P/'results'/(name+'.csv')).open(encoding='utf-8-sig') as f:
        return [{k:val(v) for k,v in r.items()} for r in csv.DictReader(f)]
def cells(*a):
    return '<tr>'+''.join('<td>'+escape(str(x))+'</td>' for x in a)+'</tr>'
def money(r):
    return [f"{r[k]/1e4:,.1f}" for k in ['A','B','save']]+[f"{r['pct_time']:.2f}%"]
def main():
    s=(P/'data/grid_template.html').read_text(encoding='utf-8')
    m={r['case']:r for r in get('monday_cases')}
    keys='v5 ratio_wed ratio_thu half_gap all_gap evening_flat evening_recover police_2023 police_2024 scale_50 mix_police_2024'.split()
    tbl=''
    for k in keys:
        r=m[k]
        tbl+=cells(r['assumption'] if k!='v5' else '基本　平日値',f"{r['heavy_00_05']:,.0f}",*money(r))
    s=s.replace('__TB2__',tbl)
    tbl=''
    for r in get('booking_policy'):
        name={'book80_error':'能力低下を見落とす','book80_flexible':'能力低下を直ちに反映'}.get(r['case'],'能力を正しく見込む')
        tbl+=cells(name,f"{r['unallocated_arrival']:.0%}",f"{r['max_q']:,.0f}",f"{r['pct_time']:.2f}%",f"{r['save']/1e4:,.1f}")
    s=s.replace('__TB4__',tbl)
    tbl=''
    for r in get('paired_starts'):
        name=f"{r['start_hour']:.0f}時"+('（仮定）' if r['delay_h'] else '（実績時刻）')
        tbl+=cells(name,*[f'{r[k]:,.1f}' for k in ['hours_A','hours_B','hours_saved']],f"{r['pct_time']:.2f}%",f"{r['save']/1e4:,.1f}")
    s=s.replace('__TB5__',tbl)
    rc={(r['weekday_switch_hour'],r['monday_scale'],r['r20_relief']):r for r in get('weekday_r20')}
    conditions={(0,1,.25):'基本　0時から平日値・5時から負担25%減',(0,1,0):'5時以降の負担軽減なし',(0,1,.5):'5時以降の負担を50%軽減',
        (5,1,.25):'5時から平日値を使用',(7,1,.25):'7時から平日値を使用',(0,.8,.25):'月曜の需要を平日値の80%に変更',(0,1.2,.25):'月曜の需要を平日値の120%に変更'}
    s=s.replace('__TB6__',''.join(cells(t,*money(rc[k])) for k,t in conditions.items()))
    grid=get('grid')
    assert len(grid)==1056 and '__TB' not in s
    s=s.replace('__GRID__',json.dumps(grid,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c'))
    (P.parent/'条件別の比較表.html').write_text(s,encoding='utf-8')
if __name__=='__main__':main()
