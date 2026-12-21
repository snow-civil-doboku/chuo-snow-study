"""第8版の代表断面を再計算し、入口配置表・経済性・感度分析を照合する。標準ライブラリのみ。"""
import math, csv, sys
from pathlib import Path
from collections import defaultdict
from datetime import date,timedelta
P=Path(__file__).resolve().parent
if not __debug__:raise RuntimeError('検証時はPythonの最適化オプションを外してください。')
def read(f,root='results'):
    def parse(v):
        try:return float(v)
        except ValueError:return v
    with (P/root/(f+'.csv')).open(encoding='utf-8-sig') as fp:
        return [{k:parse(v) for k,v in i.items()} for i in csv.DictReader(fp)]
count=0
def eq(a,b):
    global count
    assert math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-5),(a,b)
    count+=1
def screencheck():
    from model import run,PROFILE,WEEK
    for r,i in zip(read('reference_profile'),PROFILE,strict=True):
        for k in ['up_L','up_H','down_L','down_H']:eq(r[k],i[k])
        assert i['zone']==r['zone'] and i['hour_JST']==r['hour_JST']
    obs={date.fromisoformat(x['date']):x['heavy_day'] for x in read('dec_counts','data')}
    m=[d for d in obs if d.weekday()==0 and d.month==12]
    mon=sum(obs[d] for d in m)/sum(obs[d+timedelta(days=3)] for d in m)
    eq(mon,108300/123600)
    civil={(x['zone'],x['case']):x for x in read('cases')}
    mon_data={v['case']:v for v in read('monday_cases')}
    for zone in 'EW':
        for name,values in [('base',{}),('adverse',dict(perception=.7,rho=.6,refuse=.2,ic_case="adverse")),('ratio_thu',mon),('evening_flat',724/1382)]:
            if isinstance(values,dict):
                ref=civil[zone,name];par=values
            elif zone=='E':
                ref=mon_data[name]
                par=dict(monday_heavy={(h,d):WEEK['E',d,'heavy'][(h-7)%24]*values for h in range(5) for d in ('up','down')},keep_total=False)
            else:continue
            calc,_=run(zone,par,True)
            for k in ('A','B','extra_op','hours_A','hours_B','period_min','demand','pass','max_q'):eq(calc[k],ref[k])
            eq(calc['period_min'],1540 if zone=='E' else 1080)
    print('第8版の基本・転回難航・月曜補正の計6例を再現しました。')
def verify():
    scope=read('ic_scope','data')
    active={s['name'] for s in scope if s['initial']==1}
    later={s['name'] for s in scope if s['after_0315']==1 and s['zone']=='E'}
    sites=read('base_ics')
    assert {r['name']+'IC' for r in sites}==active and len(sites)==20
    assert len(later)==7
    shifts=read('base_shifts');hrs=read('base_hours')
    rates={(i['pref'],i['job']):i for i in read('labor_202603','data')}
    grp=defaultdict(list);series=defaultdict(list)
    for h in hrs:
        series[h['id'],h['group'],h['block']].append(h)
        eq(h['chain_h'],h['chain_light_h']+h['chain_heavy_h'])
        eq(h['light_h']+h['heavy_h'],h['arrivals_h'])
        assert h['chain_h']+h['return_h']<=h['arrivals_h']+1e-8<=h['after_weather_h']+1e-7
        eq(h['span_h'],(h['end']-h['start'])/60)
    for s in shifts:
        grp[s['id'],s['group']].append(s)
        sub=series.pop((s['id'],s['group'],s['block']))
        eq(s['start'],sub[0]['start']);eq(s['end'],sub[-1]['end'])
        for a,b in zip(sub,sub[1:]):eq(a['end'],b['start'])
        t=sum(x['span_h'] for x in sub)
        assert 0<t<=8
        eq(s['duration'],t);eq(s['night'],sum(x['span_h'] for x in sub if 1320<=x['start']<1740))
        for a,b in [('light','light'),('heavy','heavy'),('uturn','return'),('chain','chain'),('arrivals','arrivals')]:
            eq(s[a],sum(h[b+'_h']*h['span_h'] for h in sub))
        for k,rate,col,minimum in [('arrivals',3600/6.3,'lanes',1),('return',100.,'turn_lanes',1),('chain',4.,'bays',0)]:
            demand=max(h[k+'_h'] for h in sub)
            assert s[col]*rate*.8>=demand-1e-7
            if s[col]>minimum:assert (s[col]-1)*rate*.8<demand+1e-7
        duty=3*s['lanes']+6+2*(s['turn_lanes']-1)+max(0,math.ceil(s['bays']/20)-1)
        eq(duty,s['duty']);eq(duty+math.ceil(duty/6),s['staff']);eq(s['rankA'],2)
        eq(s['staff'],s['rankA']+s['rankB']);eq(s['person_h'],s['staff']*t)
        wage=prem=exp=0.
        for j in 'AB':
            r=rates[s['pref'],j];n=s['rank'+j];v=r['day_yen']
            wage+=v*n*t/8
            prem+=v*n*r['night_add']*s['night']
            exp+=n*(r['with_expenses_yen']-v)*t/8
        eq(s['direct'],wage);eq(s['night_yen'],prem);eq(s['expense'],exp)
        eq(s['cost'],wage+prem+exp+500000*(s['block']==1))
    assert not series and len(grp)==26
    for (i,d),g in grp.items():
        for a,b in zip(g,g[1:]):eq(a['end'],b['start'])
        if i<=11:
            eq(g[0]['start'],540)
            eq(g[-1]['end'],1635 if i<=4 or (i==5 and d=='up') else 2080)
        else:eq(g[0]['start'],600);eq(g[-1]['end'],1680)
    assert {r['name']+'IC' for r in shifts if r['zone']=='E' and r['end']>1635}==later
    sch=read('base_schedule')
    for s in sch:
        g=[i for i in shifts if i['start']<=s['start']<i['end']]
        eq(len(g),s['points']);eq(len({x['id'] for x in g}),s['nIC'])
        for k in ('staff','duty','relief','rankA','rankB','bays','turn_lanes','lanes'):eq(sum(q[k] for q in g),s[k])
    for a,b in zip(sch,sch[1:]):eq(a['end'],b['start'])
    eq(sum((r['end']-r['start'])/60*r['staff'] for r in sch),sum(i['person_h'] for i in sites))
    print('20IC、26か所、%d勤務枠、%d時間区分の配置・給与と規制時刻を確認しました。'%(len(shifts),len(hrs)))
    staff={r['case']:r for r in read('staffing')}
    ec={(r['case'],r['zone']):r for r in read('economic')};all_ic=read('ic_all')
    assert len(ec)==2*len(staff) and len(all_ic)==20*len(staff)
    cols=['arrivals','uturn','chain','light','heavy','labor','fixed','expense','cost','points','assign','person_h','paid_h']
    for c,v in staff.items():
        s=[i for i in all_ic if i['case']==c]
        assert len(s)==20 and len({i['name'] for i in s})==20
        for k in cols:eq(v[k],sum(t[k] for t in s))
        for z in 'EW':
            x=ec[c,z]
            for k in cols:eq(x[k],sum(t[k] for t in s if t['zone']==z))
            eq(x['IC'],x['fixed']+x['expense']+x['labor'])
            eq(x['timeB']+x['main_op']+x['IC'],x['B'])
            eq(x['gap'],x['A']-x['B'])
            eq(x['gap_all_ic'],x['A']-x['timeB']-x['main_op']-v['cost'])
            eq(x['gap'],x['tipping_min']*(43.74*x['light']+101.93*x['heavy']))
            eq(x['gap']+x['fixed'],x['kit_limit_per_point']*x['points'])
    for u in read("editions"):
        v=ec['base',u['zone']]
        eq(u['main_op'],u['main_direct']+u['main_expense']+u['main_fixed'])
        eq(u['op_total'],u['main_op']+u['ic_cost']);eq(u['gap'],v['A']-v['timeB']-u['op_total'])
        if u['edition']=='第8版・基本':eq(u['staff'],v['max_staff']+28)
    for z in 'EW':
        x=ec['base',z]
        for row in read('delay_test'):
            if row['zone']==z:eq(row['gap'],x['gap']-x['delay_cost_per_min']*row['added_min'])
        b=[r for r in read('bay_limit') if r['zone']==z]
        assert all(a['delay_yen']>=c['delay_yen'] for a,c in zip(b,b[1:]))
    print('%d条件のIC別集計・費用差・分岐点を確認しました。'%len(staff))
if __name__=='__main__':
    screencheck();verify();print('数値照合 %d 件が一致しました。'%count)
