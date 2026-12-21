"""中央道・第8版　IC入口人員と追加費用。Python 3.10以上、標準ライブラリのみ。
入力と出力の定義を同梱の「README.md」に記載。時刻は12/20 00時からの経過分。
"""
from pathlib import Path
import math, csv, json
from functools import lru_cache
from datetime import datetime
P=Path(__file__).resolve().parent
IN,OUT=P/'data',P/'results'
def load(f):
    with (IN/(f+'.csv')).open(encoding='utf-8-sig') as fp:return list(csv.DictReader(fp))
def save(f,rows):
    OUT.mkdir(exist_ok=True)
    with (OUT/(f+'.csv')).open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=rows[0].keys()); w.writeheader();w.writerows(rows)
from model import PROFILE
base={};mon={}
def result(f):
    with (OUT/(f+'.csv')).open(encoding='utf-8-sig') as fp:return list(csv.DictReader(fp))
origin=datetime.fromisoformat('2026-12-20T00:00+09:00')
def stamp(x):return round((datetime.fromisoformat(x)-origin).total_seconds()/60)
window={i['case_id']:(stamp(i['start_JST']),stamp(i['end_JST'])) for i in load('windows')}
partial=window['E_short'][1]
loc=load('entrances')
pref={(r['pref'],r['job']):tuple(float(r[k]) for k in ['day_yen','night_add','with_expenses_yen']) for r in load('labor_202603')}
holiday={(r['zone'],int(r['hour_JST']),d,k):float(r[d+'_'+k]) for r in PROFILE for k in ('L','H') for d in ('up','down')}
wd={(r['zone'],h,r['direction'],r['vehicle'][0].upper()):float(r['%02d'%h]) for r in load('weekday_shapes') for h in range(24)}
def rates(r):
    return float(r['light_yes'])/float(r['light_n']),float(r['heavy_yes'])/float(r['heavy_n'])
winter={r['sample'].split('_')[0]:rates(r) for r in load('surveys') if r['sample'].endswith('202512')}
def two(i,day,m):
    a,b,k=[float(i[x]) for x in ['x','y','coef']]
    method=i['method']
    if method=='ramp':return a,b
    if method=='twoway':return a/2,b/2
    if method=='annual':return a/b/2,a/b/2
    if method=='endtotal':return a/b/2*k,0
    if method=='weekend':a=(a,b)[day]
    if method in ('weekend','total','access'):return a/4,a/4
    if method=='half':return max(a-b,0)/2,max(b-a,0)/2
    assert method in ('mix','outer')
    v=min(a,b)*k*m
    return (max(a-b,0)+v)/2 if method=='mix' else 0,(max(b-a,0)+v)/2
def zonesample(i,p):
    z=i['zone']
    name='Dangozaka' if z=='E' else 'Suwako'
    if p['local'] and i['pref']=='Tokyo':name='Ishikawa'
    if p['local'] and z=='W' and i['pref']=='Yamanashi':name='Futaba'
    return winter[name]
@lru_cache(None)
def profile(z,d,day,nolorry):
    src=wd if day and z=='E' else holiday
    v=[[src[z,h,d,k] if k=='L' or not nolorry else 0 for k in ('L','H')] for h in range(24)]
    total=sum(sum(pair) for pair in v)
    return [[a/total,b/total] for a,b in v]
def hourly(i,d,t,p):
    z=i['zone']; dd=int(t>=1440); hour=t//60%24
    if i['id']=='5' and t>=partial and d=='up':return [0.]*7
    s=two(i,dd,p['mix'])[int(d=='down')]*p['scale']*p['by_ic'].get(i['name'],1)
    wl,wh=zonesample(i,p)
    raw=profile(z,d,dd,i['id']=='8')[hour]
    mn=p['mon'] if z=='E' and dd and hour<5 else 1.
    y=[s*raw[0]*.9,s*raw[1]*mn]
    chains=[y[j]*(1-w)*c for j,(w,c) in enumerate([(wl,.25),(wh,.50)])]
    reject=[(y[j]*(1-w)-chains[j])*p['rho'] for j,w in enumerate((wl,wh))]
    check=[y[j]*w+chains[j]+reject[j] for j,w in enumerate((wl,wh))]
    return [sum(y),*check,sum(chains),sum(reject),*chains]
def ceil(v):return math.ceil(v-1.e-9)
def payroll(i,nt,na,dur,night,p):
    std=extra=add=0.
    for job,count in (('A',na),('B',nt-na)):
        rate,u,inc=pref[i['pref'],job]
        h=8 if p['fullpay'] else dur
        std+=count*rate*h/8
        extra+=count*rate*u*night
        add+=count*(inc-rate)*h/8 if p['expenses'] else 0.
    return std,extra,add
def group(i,p):
    a,b=two(i,0,p['mix']); d=[n for n,v in zip(['up','down'],[a,b]) if v>0]
    separate=p['layout']=='split' or (p['layout']=='standard' and i['split']=='1')
    return [[k] for k in d] if separate else [d]
def spans(start,end):
    points=sorted({start,end}|{t for t in range(0,end+60,60) if start<t<end}|({partial} if start<partial<end else set()))
    return list(zip(points,points[1:]))
def site_rows(i,dirs,p):
    start,end=window[i['zone']+'_full']
    if (int(i['id'])<=4 or (i['id']=='5' and dirs==['up'])):end=partial
    start+=int(p['shift_start'])
    if end!=partial:end+=int(p['shift_end'])
    assert start<end
    info=dict(zone=i['zone'],id=i['id'],name=i['name'],pref=i['pref'],group='+'.join(dirs))
    shifts=[];series=[]
    for block,t0 in enumerate(range(start,end,480),1):
        t1=min(t0+480,end)
        hs=[]
        for a,b in spans(t0,t1):
            normal,l,h,c,u,cl,ch=map(sum,zip(*(hourly(i,d,a,p) for d in dirs)))
            hr=dict(**info,block=block,start=a,end=b,span_h=(b-a)/60,after_weather_h=normal,light_h=l,heavy_h=h,arrivals_h=l+h,chain_h=c,return_h=u,chain_light_h=cl,chain_heavy_h=ch)
            hs.append(hr)
        series+=hs
        def peak(k):return max(v[k+'_h'] for v in hs)
        def total(k):return sum(v[k+'_h']*v['span_h'] for v in hs)
        lanes=max(1,ceil(peak('arrivals')*p['sec']/3600/p['target']))
        bays=ceil(peak('chain')*p['chain_min']/60/p['target'])
        turns=max(1,ceil(peak('return')*p['turn_sec']/3600/p['target']))
        duty=3*lanes+6+max(0,ceil(bays/20)-1)+2*(turns-1)
        if p['compact'] and lanes==turns==1 and bays<=10 and peak('arrivals')<=200:
            duty-=3
        relief=ceil(duty*p['relief'])
        n=duty+relief; na=1+int(relief>0)
        dur=(t1-t0)/60;night=max(0,min(t1,1740)-max(t0,1320))/60
        pay,premium,social=payroll(i,n,na,dur,night,p)
        fixed=p['fixed']*10000 if block==1 else 0.
        sh=dict(**info,block=block,start=t0,end=t1,duration=dur,night=night,raw=total('after_weather'),arrivals=total('arrivals'),light=total('light'),heavy=total('heavy'),chain=total('chain'),uturn=total('return'),
                flow_peak=peak('arrivals'),chain_peak=peak('chain'),return_peak=peak('return'),lanes=lanes,turn_lanes=turns,bays=bays,duty=duty,relief=relief,staff=n,rankA=na,rankB=n-na,
                person_h=n*dur,night_person_h=n*night,paid_h=n*(8 if p['fullpay'] else dur),direct=pay,night_yen=premium,labor=pay+premium,expense=social,fixed=fixed,cost=pay+premium+social+fixed)
        shifts.append(sh)
    return shifts,series
DEFAULT=dict(layout='standard',scale=1.,sec=6.3,target=.8,turn_sec=36.,chain_min=15.,rho=.25,relief=1/6,expenses=True,fullpay=False,fixed=50.,mix=1.,local=False,mon=1.,by_ic={},compact=False,shift_start=0,shift_end=0)
options={
    'base':{},'v7labor':dict(relief=0,expenses=False,fixed=0),'no_kit':dict(fixed=0),
    'pool':dict(layout='pool'),'split':dict(layout='split'),
    'half':dict(scale=.5),'high':dict(scale=1.5),'double':dict(scale=2),
    'low_mix':dict(mix=.5),'high_mix':dict(mix=2),
    'local':dict(local=True),'turnout':dict(rho=.6),'all':dict(rho=1.),
    'slow':dict(sec=12.),'slow_turn':dict(turn_sec=90.),
    'shift8':dict(fullpay=True),'kit100':dict(fixed=100.),'kit200':dict(fixed=200.),
    'complex':dict(layout='split',scale=1.5,sec=12.,turn_sec=60.,local=True,rho=.6,fullpay=True,fixed=100.),
    'mon_ratio':dict(mon=108300/123600),
    'mon_low':dict(mon=724/1382),
    'adverse':dict(rho=.60,turn_sec=54.),
    'adverse_plus':dict(layout='split',rho=.60,turn_sec=54.,sec=12.,fullpay=True,fixed=100.),
    'compact':dict(compact=True),
    'hachioji_low':dict(by_ic={'八王子':.5}),'hachioji_high':dict(by_ic={'八王子':1.5}),
    'v7level':dict(expenses=False,relief=0),
    'u_after':dict(by_ic={'上野原':1-1000/7289,'諏訪':1-3100/(2*2685000/365)}),
}
def valid(p):
    if unknown:=set(p)-set(DEFAULT):raise KeyError(f"設定名を確認してください {unknown}")
    assert p["mon"]>=0
    assert p['layout'] in ('pool','split','standard') and p['mix']>0 and p['scale']>0 and p['sec']>0 and 0<p['target']<=1 and 0<=p['rho']<=1
    assert min(p['relief'],p['fixed'])>=0 and p['chain_min']>0 and p['turn_sec']>0
    assert all(n in [i['name'] for i in loc] and v>0 for n,v in p['by_ic'].items())
def aggregate(s,r):
    tot={k:sum(v[k] for v in s) for k in ['raw','arrivals','light','heavy','chain','uturn','person_h','night_person_h','paid_h','direct','night_yen','labor','expense','fixed','cost']}
    tot.update(nIC=len({v['id'] for v in s}),points=sum(1 for v in s if v['block']==1),shifts=len(s),assign=sum(v['staff'] for v in s),assign_A=sum(v['rankA'] for v in s))
    for k in ['staff','lanes','bays','turn_lanes','duty','rankA','relief']:
        tot['max_'+k]=max(sum(v[k] for v in s if v['start']<=t<v['end']) for t in {v['start'] for v in s})
    tot['peak_flow']=max(sum(v['arrivals_h'] for v in r if v['start']<=t<v['end']) for t in {v['start'] for v in r})
    return tot
def econom(z,key,ag,allcost):
    src=base[z,'base']
    if z=='E' and key in ('mon_ratio','mon_low'):src=mon['ratio_thu' if key=='mon_ratio' else 'evening_flat']
    if key in ('adverse','adverse_plus'):src=base[z,'adverse']
    a,t,op,ha,hb=(float(src[k]) for k in ['A','time_loss_B_yen','main_op','hours_A','hours_B'])
    c=ag['cost'];diff=a-t-op-c
    value=ag['light']*43.74+ag['heavy']*101.93
    return dict(model=src['case'],A=a,main_op=op,timeB=t,IC=c,B=t+op+c,gap_before_ic=a-t-op,gap=diff,cost_cut_pct=100*diff/a,
                op_total=op+c,delay_cost_per_min=value,tipping_min=diff/value,kit_limit_per_point=(diff+ag['fixed'])/ag['points'],
                gap_ic_only=a-t-c,gap_all_ic=a-t-op-allcost,hours_A=ha,hours_B=hb,time_cut_pct=100*(ha-hb)/ha,
                break_delay_min=60*(ha-hb)/ag['arrivals'],minimum_retained_pct=100*(op+c)/(a-t),
                combined_max_staff=ag['max_staff']+28,combined_person_h=ag['person_h']+28*(1540/60 if z=='E' else 18))
@lru_cache(None)
def entrance_totals(z,key='base',start_min=0,end_min=0):
    """Each entry post costs only once. Mainline inputs never include these amounts."""
    p=DEFAULT|options[key]|dict(shift_start=start_min,shift_end=end_min)
    s=[];r=[]
    for i in loc:
        if i['zone']!=z:continue
        for dirs in group(i,p):
            u,v=site_rows(i,dirs,p);s+=u;r+=v
    return aggregate(s,r)
def run(key='base',settings=None):
    p=DEFAULT|(options[key] if settings is None else settings)
    valid(p)
    s=[];r=[];ics=[];areas=[];times=[]
    for i in loc:
        rows=[];series=[]
        for dirs in group(i,p):
            u,v=site_rows(i,dirs,p);rows+=u;series+=v
        s+=rows;r+=series
        a,b=two(i,0,p['mix'])
        k=p['scale']*p['by_ic'].get(i['name'],1)
        ics.append(dict(id=i['id'],zone=i['zone'],name=i['name'],pref=i['pref'],source=i['source'],day_up=a*k,day_down=b*k,daily=(a+b)*k,**aggregate(rows,series)))
    all_=aggregate(s,r)
    for z in 'EW':
        ag=aggregate([i for i in s if i['zone']==z],[i for i in r if i['zone']==z])
        areas.append(dict(case=key,zone=z,**ag,**econom(z,key,ag,all_['cost'])))
    breaks=sorted({u[k] for u in s for k in ['start','end']})
    for t,t1 in zip(breaks,breaks[1:]):
        active=[u for u in s if u['start']<=t<u['end']]
        times.append(dict(start=t,end=t1,nIC=len(set(u['id'] for u in active)),points=len(active),east=sum(u['staff'] for u in active if u['zone']=='E'),
                          west=sum(u['staff'] for u in active if u['zone']=='W'),**{k:sum(u[k] for u in active) for k in ['staff','rankA','rankB','duty','relief','lanes','turn_lanes','bays']}))
    return all_,areas,ics,s,r,times
def parking(series):
    # Separate check of an isolated, parallel chain fitting area. Fluid FIFO, deterministic rates.
    # At the end of controls, entrants still waiting are released, with no subsequent delay attached.
    sites=sorted({(v['zone'],v['name'],v['group']) for v in series})
    res=[]
    for size in (5,10,20,40):
        for z,name,g in sites:
            rows=[v for v in series if (v['zone'],v['name'],v['group'])==(z,name,g)]
            finish=rows[-1]['end'];mu=size*4.;peak=0.;q=0.;tt=0.;cost=0.;served=0.;area=0.
            for v in rows:
                rate=v['chain_h'];h=v['span_h'];left=(finish-v['start'])/60
                # w(t) = min(remaining time, max(0, initial queue / mu + (rate/mu-1)*t)).
                # Integrate the truncated linear function with its two possible breakpoints.
                knots={0.,h}
                if rate<mu:knots.add(min(h,q/(mu-rate)))
                if rate>0:knots.add(max(0.,min(h,(mu*left-q)/rate)))
                knots=sorted(knots)
                w=lambda t:min(left-t,max(0.,(q+(rate-mu)*t)/mu))
                avg=sum((w(a)+w(b))*(b-a)/2 for a,b in zip(knots,knots[1:]))
                tt+=avg*rate;cost+=avg*60*(43.74*v['chain_light_h']+101.93*v['chain_heavy_h'])
                nxt=max(0.,q+(rate-mu)*h)
                area+=(q+nxt)*.5*(q/(mu-rate) if rate<mu and nxt==0. else h)
                served+=rate*h+q-nxt;q=nxt;peak=max(peak,q)
            assert abs(area-tt)<1e-6 and abs(served+q-sum(i['chain_h']*i['span_h'] for i in rows))<1e-6
            res.append(dict(zone=z,name=name,group=g,spaces=size,peak_queue=peak,end_queue=q,delay_h=tt,delay_yen=cost))
    save('bay_by_site',res)
    sums=[]
    for b in (5,10,20,40):
        for z in 'EW':
            r=[v for v in res if v['zone']==z and v['spaces']==b]
            big=max(r,key=lambda i:i['peak_queue'])
            sums.append(dict(zone=z,spaces=b,most=big['name'],group=big['group'],max_queue=big['peak_queue'],sites_overloaded=sum(i['peak_queue']>1e-5 for i in r),end_total=sum(i['end_queue'] for i in r),delay_h=sum(i['delay_h'] for i in r),delay_yen=sum(i['delay_yen'] for i in r)))
    save('bay_limit',sums)
def compare_editions(areas):
    out=[]
    for line in areas[:2]:
        z=line['zone'];a,b=window[z+'_full'];dur=(b-a)/60
        nh=(min(b,1740)-max(a,1320))/60
        sites=['Tokyo','Kanagawa'] if z=='E' else ['Nagano','Nagano']
        for label,n,na,expenses,inc in [('第7版',12,1,False,False),('第7版補足・旧基本',12,1,False,True),('第8版・基本',14,2,True,True)]:
            pay=[payroll({'pref':i},n,na,dur,nh,DEFAULT|dict(expenses=expenses)) for i in sites]
            direct=sum(m[0]+m[1] for m in pay);fees=sum(m[2] for m in pay)
            op=1000000+direct+fees;ic=line['cost'] if inc else 0.
            if expenses:assert abs(op-line['main_op'])<1e-6
            out.append(dict(edition=label,zone=z,main_staff=n*2,main_person_h=n*2*dur,main_direct=direct,main_expense=fees,
                main_fixed=1000000,main_op=op,ic_cost=ic,op_total=op+ic,staff=n*2+(line['max_staff'] if inc else 0),
                A=line['A'],timeB=line['timeB'],B=line['timeB']+op+ic,gap=line['A']-line['timeB']-op-ic))
    save('editions',out)
def main():
    base.update({(i['zone'],i['case']):i for i in result('cases')})
    mon.update({i['case']:i for i in result('monday_cases')})
    tot=[];areas=[];ic=[];cases=options.copy()
    if (P/'custom.json').exists():
        custom=json.loads((P/'custom.json').read_text(encoding='utf-8-sig'))
        if not isinstance(custom,dict) or 'shift_start' in custom or 'shift_end' in custom:
            raise ValueError('README.md のIC追加条件に記載した項目を指定してください。')
        cases['custom']=custom
    for key,settings in cases.items():
        a,b,c,s,r,t=run(key,settings)
        tot.append(dict(case=key,**a));areas+=b;ic+=[dict(case=key,**x) for x in c]
        if key=='base':parking(r)
        if key in ('base','custom'):
            for label,vals in [('ics',c),('shifts',s),('hours',r),('schedule',t)]:save(key+'_'+label,vals)
    compare_editions(areas)
    save('ic_all',ic);save('staffing',tot);save('economic',areas);save('settings',[dict(case=n,**(DEFAULT|v)) for n,v in cases.items()])
    save('delay_test',[dict(zone=b['zone'],added_min=m,loss_yen=m*b['delay_cost_per_min'],gap=b['gap']-m*b['delay_cost_per_min'],hours_gap=b['hours_A']-b['hours_B']-m*b['arrivals']/60) for b in areas[:2] for m in (0,5,10,15,20,30,45,60)])
    print('IC別の試算',len(tot),'条件を計算しました。')
if __name__=='__main__':main()
