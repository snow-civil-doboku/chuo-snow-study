"""Weekday check for the Hachioji section. Python 3.10+, standard library only."""
import csv, statistics
from datetime import date,timedelta
from model import ROOT,RES,WEEK,DIRECTIONS,BASE,X,run,write
def read(filename):
    with (ROOT/'data'/filename).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))
def mean(a):return statistics.mean(a)
def fields(x):return {k:x[k] for k in ('period_min','demand','pass','turn','fit','max_q','hours_A','hours_B','hours_saved','pct_time','A','time_loss_B_yen','saved_time_yen','pct_money','main_op','ic_op','extra_op','B','save','pct_cost')}
def weekday(h,d,k='heavy'):
    return WEEK['E',d,k][(h-7)%24]
def total(h,k):
    return sum(weekday(h,d,k) for d in DIRECTIONS)
tests=[]
def close(ch,a,b):
    assert abs(a-b)<0.00001,(ch,a,b)
    tests.append(dict(check=ch,actual=a,expected=b,difference=a-b))
def main():
    rows=read('dec_counts.csv')
    bydate={date.fromisoformat(row['date']):row for row in rows}
    close('unique_dates',len(bydate),30)
    for day,row in bydate.items():
        assert row['dow']=='月火水木金土日'[day.weekday()]
        assert int(row['all_day'])==int(row['heavy_day'])+int(row['light_day'])
    pairs=[]
    for d in sorted(t for t in bydate if t.weekday()==0 and t.month==12):
        m,w,t=[int(bydate[d+timedelta(days=i)]['heavy_day']) for i in (0,2,3)]
        pairs.append(dict(mon=d.isoformat(),wed=(d+timedelta(days=2)).isoformat(),thu=(d+timedelta(days=3)).isoformat(),mon_H=m,wed_H=w,thu_H=t,mon_wed=m/w,mon_thu=m/t))
    write('dec_pairs.csv',pairs)
    bygroup=[]
    for yy in ('2020','2021','2022','ALL','omit_extremes'):
        p=[r for r in pairs if r['mon'].startswith(yy)] if yy.isnumeric() else pairs if yy=='ALL' else sorted(pairs,key=lambda a:a['mon_thu'])[1:-1]
        m,w,t=[sum(r[k] for r in p) for k in ('mon_H','wed_H','thu_H')]
        bygroup.append(dict(group=yy,n=len(p),mon_sum=m,wed_sum=w,thu_sum=t,mon_mean=m/len(p),wed_mean=w/len(p),thu_mean=t/len(p),mon_wed=m/w,mon_thu=m/t,median_pair=statistics.median(r['mon_thu'] for r in p),lower_weeks=sum(r['mon_H']<r['thu_H'] for r in p)))
    write('dec_summary.csv',bygroup)
    ref=bygroup[3]
    for col,value in [('mon_sum',108300),('wed_sum',117400),('thu_sum',123600),('n',9),('lower_weeks',8)]:close(col,ref[col],value)
    # Same traffic at the Kobotoke tunnel. Surveys on Thursday 07:00 to Friday 07:00.
    hp={};lp={};freight={}
    for r in read('kobotoke.csv'):
        y=int(r['survey_start'][:4]);d=r['direction'];h=int(r['hour'])
        assert date.fromisoformat(r['survey_start']).weekday()==3
        key=(y,d,h);assert key not in hp
        hp[key]=int(r['heavy_passenger'])+int(r['heavy_freight'])
        freight[key]=int(r['heavy_freight'])
        lp[key]=int(r['other_passenger'])+int(r['other_freight'])
        assert hp[key]+lp[key]==int(r['four_wheel'])
    for y,d,h24,w24 in [(2023,'up',6683,27779),(2023,'down',6054,27601),(2024,'up',7074,28540),(2024,'down',6276,28330)]:
        close(f'{y}_{d}_large',sum(hp[y,d,h] for h in range(24)),h24)
        close(f'{y}_{d}_fourwheel',sum(hp[y,d,h]+lp[y,d,h] for h in range(24)),w24)
    # 2021 census holiday 0-7 are Sunday observations. No Monday observation here.
    hol={int(r[0]):list(map(int,r[1:])) for r in csv.reader((ROOT/'data/east_night.csv').open()) if r and r[0].isdigit()}
    # Sunday evening and weekday evening on the same section. Do not join
    # non-consecutive survey days as an observed single overnight series.
    ev=[]
    for h in range(19,24):
        ev.append(dict(hour=h,sun_L=hol[h][0],sun_H=hol[h][1],wk_L=total(h,'light'),wk_H=total(h,'heavy'),ratio_H=hol[h][1]/total(h,'heavy')))
    for start in (19,22):
        part=[i for i in ev[:5] if i['hour']>=start]
        row={k:sum(i[k] for i in part) for k in ('sun_L','sun_H','wk_L','wk_H')}
        ev.append(dict(hour=f'{start}-24',**row,ratio_H=row['sun_H']/row['wk_H']))
    write('sun_evening.csv',ev)
    close('Sunday_22_24',ev[-1]['sun_H'],724)
    close('Weekday_22_24',ev[-1]['wk_H'],1382)
    evr=ev[-1]['ratio_H']
    hh=[]
    for h in range(7):
        a=dict(hour=h,holiday_L=hol[h][0],holiday_H=hol[h][1],wk_L=total(h,'light'),wk_H=total(h,'heavy'),wk_up_H=weekday(h,'up'),wk_down_H=weekday(h,'down'))
        for y in [2023,2024]:
            for k,v in [('H',hp),('L',lp),('freight',freight)]:
                a[f'p{y}_{k}']=sum(v[y,d,h] for d in DIRECTIONS)
        hh.append(a)
    write('night_hour.csv',hh)
    pools=[]
    for name,group in [('0-5',hh[:5]),('5-7',hh[5:]),('0-7',hh)]:
        pools.append(dict(period=name,**{k:sum(a[k] for a in group) for k in hh[0] if k!='hour'}))
    write('night_sum.csv',pools)
    for k,v in [('wk_H',3655),('holiday_H',1147),('p2023_H',2358),('p2024_H',2301)]:close(k,pools[0][k],v)
    H24=sum(total(h,'heavy') for h in range(24));close('Census_24H',H24,17014)
    H05=pools[0]['wk_H']
    r=ref['mon_thu']
    def scaled(a,stop=5):return {(h,d):weekday(h,d)*a for d in DIRECTIONS for h in range(stop)}
    opts=[
        ('v5','第5版の平日値',{}),
        ('ratio_wed','0〜5時に日計の月／水比を仮適用',scaled(ref['mon_wed'])),
        ('ratio_thu','0〜5時に日計の月／木比を仮適用',scaled(r)),
        ('half_gap','日計減少分の半分が0〜5時に集中',scaled(1-(1-r)*H24/(2*H05))),
        ('all_gap','日計減少分の全てが0〜5時に集中',scaled(1-(1-r)*H24/H05)),
        ('scale_75','0〜5時の大型車を25%減',scaled(.75)),
        ('scale_50','0〜5時の大型車を50%減',scaled(.50)),
        ('zero','0〜5時の大型車をゼロと仮定',scaled(0)),
        ('evening_flat','日曜22〜24時の対平日比を0〜5時も維持',scaled(evr)),
        ('evening_recover','日曜22〜24時の対平日比から5時に平日並みへ直線的に回復',{(h,d):weekday(h,d)*(evr+(1-evr)*(h+.5)/5) for d in DIRECTIONS for h in range(5)}),
        ('ratio_wide','月曜0〜10時40分に月／木比を仮適用',scaled(r,11)),
        ('ratio_07','0〜7時に月／木比を仮適用',scaled(r,7)),
        ('scale_50_07','0〜7時の大型車を50%減',scaled(.5,7)),
        ('ratio_median','0〜5時に各週の月／木比の中央値を仮適用',scaled(ref['median_pair'])),
        ('sun_h','0〜5時の大型車を日曜早朝値で代用',{(h,d):X['E',i,1][(h-7)%24] for h in range(5) for i,d in enumerate(DIRECTIONS)})]
    for y in [2023,2024]:
        opts.append((f'police_{y}',f'0〜5時の大型車を小仏{y}年の金曜値に置換',{(h,d):hp[y,d,h] for h in range(5) for d in DIRECTIONS}))
        opts.append((f'police_{y}_07',f'0〜7時の大型車を小仏{y}年の金曜値に置換',{(h,d):hp[y,d,h] for h in range(7) for d in DIRECTIONS}))
    for k in [25,50,75,100,125]:
        if k not in (50,75,100):opts.append((f'scale_{k}',f'0〜5時の大型車を平日の{k}%に変更',scaled(k/100)))
    for case,label,ov in list(opts):
        if case in ('police_2023','police_2024','ratio_thu','scale_50'):
            opts.append(('mix_'+case,'補正後総数を維持し'+label,ov))
    results=[];audit=[];saved=[]
    for case,explanation,ov in opts:
        keep=case.startswith('mix_')
        res,tr=run('E',dict(monday_heavy=ov,keep_total=keep),True)
        def cnt(a,b,k):
            return sum(i[k] for i in tr if a<=i['t']<b)
        if case=='v5':
            original=res
            rt=tr
        close(case+'_delta',res['save'],res['A']-res['B'])
        close(case+'_time',res['pct_time'],(res['hours_A']-res['hours_B'])*100/res['hours_A'])
        close(case+'_checkA',res['A'],sum(i['base_yen'] for i in tr))
        close(case+'_checkB',res['B'],sum(i['timeB_yen'] for i in tr)+res['extra_op'])
        close(case+'_demand',res['demand']-original['demand'],0 if keep else sum((x-weekday(h,d))*(2/3 if h==10 else 1) for (h,d),x in ov.items()))
        close(case+'_night',cnt(24,29,'demand_H'),sum(ov.get((h,d),weekday(h,d)) for d in DIRECTIONS for h in range(5)))
        close(case+'_balance',res['attempt'],res['pass']+res['turn'])
        close(case+'_ops',res['extra_op'],original['extra_op'])
        key='demand' if keep else 'demand_L'
        assert len(tr)==616 and all(abs(x[key]-y[key])<1e-6 for x,y in zip(tr,rt))
        assert all(x['demand_H']==y['demand_H'] for x,y in zip(tr,rt) if not x['weekday_proxy'] or (int(x['t']-24),x['direction']) not in ov)
        assert all(x['r20_reopened']==int(x['t']>=29) for x in tr)
        results.append(dict(case=case,assumption=explanation,keep_total=int(keep),heavy_00_05=cnt(24,29,'demand_H'),heavy_05_07=cnt(29,31,'demand_H'),heavy_mon=cnt(24,35,'demand_H'),delta_save_base=res['save']-original['save'],**fields(res)))
        for h in range(11):
            for d in DIRECTIONS:
                rr=[i for i in tr if i['direction']==d and 24+h<=i['t']<25+h]
                audit.append(dict(case=case,hour=h,direction=d,minutes=40 if h==10 else 60,**{k:sum(i[k] for i in rr) for k in ['demand_L','demand_H','attempt','outflow','returned','base_yen','timeB_yen']},queue_end=rr[-1]['queue']))
        for relief in (0.,.25,.5):
            b=res if relief==.25 else run('E',dict(monday_heavy=ov,keep_total=keep,r20_relief=relief))[0]
            saved.append(dict(case=case,r20_relief=relief,**fields(b)))
    write('monday_cases.csv',results);write('monday_profile.csv',audit);write('monday_r20.csv',saved)
    # Conditional attribution to alternative actions, not a judgement of avoidable closure.
    hours=[]
    for end in (10,11,12):
        sel=[i for i in rt if 9<=i['t']<end]
        hours.append(dict(start='12/20 09:00',end=f'12/20 {end}:00',**{k:sum(i[k] for i in sel) for k in ['demand_L','demand_H','demand','base_yen']}))
    write('early_closure.csv',hours)
    close('v8_25h40',original['save'],82524801.03518412)
    close('early_1h',hours[0]['base_yen'],(1201+2003)*.9*43.74*60*1.5+(110+98)*101.93*60*2.5)
    write('monday_checks.csv',tests)
    print(len(tests),'weekday and cost checks',len(results),'demand cases')
if __name__=='__main__':main()
