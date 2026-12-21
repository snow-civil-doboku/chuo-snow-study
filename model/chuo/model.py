"""Chuo expressway, two independent screens. Python 3.10+ with stdlib only.
Each row of the FIFO contains cars (winter, chain, rejection) x (light, heavy).
2024 time values held constant, 2026 labor rates, prices in yen. Times are hours from Dec 20 00 JST.
"""
from pathlib import Path
from datetime import datetime
from labor import labor_by_direction
from collections import deque, defaultdict
import csv, json, math
from functools import lru_cache
ROOT=Path(__file__).resolve().parent
RES=ROOT/'results'
RES.mkdir(exist_ok=True)
def read(name):
    with (ROOT/'data'/name).open(encoding='utf-8-sig') as f: return list(csv.reader(f))[1:]
def write(name,rows):
    with (RES/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
SAMPLES={a:(int(b)/int(c),int(d)/int(e)) for a,b,c,d,e in read('surveys.csv')}
DIRECTIONS=('up','down')
def build_flows():
    # Tokyo holiday counts refer to 00-24 on Sunday. Reordering the columns for raking does not change that date.
    day=[list(map(int,v[1:])) for v in read('east_day.csv')]
    night=[list(map(int,v[1:])) for v in read('east_night.csv')]
    shape={(z,d,k): list(map(int,row)) for z,d,k,*row in read('weekday_shapes.csv')}
    x={};res=[]
    for i,k in enumerate(('light','heavy')):
        tar=(5803,1847)[i]  # 29288 - 23485, 3394 - 1547
        a,b=[shape['E',d,k][12:] for d in DIRECTIONS]
        # rake direction shares to published directional margins holding hourly totals fixed
        lo,hi=0.,30.
        for _ in range(70):
            m=(lo+hi)/2
            if sum(v[i]*m*u/(m*u+w) for v,u,w in zip(night,a,b))<tar: lo=m
            else:hi=m
        up=[v[i]*m*u/(m*u+w) for v,u,w in zip(night,a,b)]
        for j,d in enumerate(DIRECTIONS):
            x['E',j,i]=[v[2*j+i] for v in day]+[h if not j else v[i]-h for h,v in zip(up,night)]
            x['W',j,i]=[]
            for l,r,tot in [(0,12,(13751,1727)[i]),(12,24,(3593,2085)[i])]:
                f=tot/sum(sum(shape['W',p,k][l:r]) for p in DIRECTIONS)
                x['W',j,i].extend([f*t for t in shape['W',d,k][l:r]])
    assert abs(sum(x['E',0,0])-29288)<1e-7 and abs(sum(x['E',0,1])-3394)<1e-7
    for z,counts in [('E',(39793,2755,52073,5875)),('W',(13751,1727,17344,3812))]:
        for n in range(4):
            assert abs(sum(sum(x[z,j,n%2][:(12 if n<2 else 24)]) for j in (0,1))-counts[n])<1e-7
        for h in range(24):
            res.append(dict(zone=z,hour_JST=(h+7)%24,up_L=x[z,0,0][h],up_H=x[z,0,1][h],down_L=x[z,1,0][h],down_H=x[z,1,1][h],
                source=('observed' if h<12 else 'hourly_totals_raked') if z=='E' else 'holiday_totals_weekday_shape'))
    return x,res
X,PROFILE=build_flows()
# The holiday profile in X remains available for v4 reconstruction and controls.
ORIGIN=datetime.fromisoformat('2026-12-20T00:00+09:00')
WINDOW={}
for key,zone,start,end,minutes,scope,reference in read('windows.csv'):
    a,b=[(datetime.fromisoformat(t)-ORIGIN).total_seconds()/3600 for t in (start,end)]
    assert abs((b-a)*60-int(minutes))<1.e-8
    WINDOW[key]=(a,b)
assert WINDOW['R20_3']==WINDOW['R20_4']
WEEK={(z,d,k):tuple(map(float,v)) for z,d,k,*v in read('weekday_shapes.csv')}

BASE=dict(step=5,weatherL=.9,weatherH=1.,demand=1.,sample='',chainL=.25,chainH=.5,chain_all=False,
          rho=.25,refuse=.05,utime=30.,utrouble=150.,ubays=1,chainbays=20,ctime=15.,gate=2,seconds=6.3,
          K=100.,density=200.,plow=1.,main=900.,storm=450.,plowBase=.5,peakshift=0.,peakend=23.,
          loss=1.,meanL=1.5,meanH=2.5,relL=.25,relH=.50,snowkm=50.,side=.25,perception=1.,retExtra=.5,
          short_v4=False,weekday_from=24.,monday_scale=1.,r20_relief=0.25,
          hours_extra=0.,vL=43.74,vH=101.93,op=1.,remote=False,cutoff=0.,fixed=1000000.,
          staff="AB",night_pay=True,holiday20=False,expenses=True,relief=True,ic_case="base",booking_fee=1200000.,region_up="",region_down="",
          upbias=1.,winter=None,freeflow=False,force=0.,leakage=0.,chain_peak=False,holiday_shape=False,book=1.,plan_peak=0.)
def share(z,p):
    if p['winter']!=None: return p['winter']
    base='Dangozaka' if z=='E' else 'Suwako'
    sample=p['sample'] or base+'_202512'
    if sample=='Jan': sample=base+'_202601'
    return SAMPLES[sample]
def interval(z,p):
    s,e=WINDOW['E_short' if z=='E' and p['short_v4'] else z+'_full']
    # Hypothetical later activation of both plans. Never changes official input times.
    delay=p.get('start_delay_h',0.)
    if delay:
        assert z=='E' and not p['short_v4'] and 0<delay<=3 and delay*60%p['step']==0
    return (s+delay,e+p['hours_extra'])
def win(h):return '%02d:%02d'%(int(round(h*60))//60%24,int(round(h*60))%60)
def run(z,params=None,record=False):
    p=BASE| (params or {}); dt=p['step']/60.;beg,end=interval(z,p)
    if p['short_v4']:p.update(expenses=False,relief=False)
    start=(14. if z=='E' else 12.)+p['peakshift']; finish=p['peakend']
    east_full=z=='E' and not p['short_v4']
    if p['short_v4']:assert z=='E' and p['hours_extra']==0.
    assert 0<=p['r20_relief']<1 and p['monday_scale']>=0
    # Optional overrides apply only to the Monday demand in the full E window.
    h_override=p.get('monday_heavy',{})
    keep=p.get('keep_total',False)
    if keep:assert h_override and p['weatherL']>0
    if h_override:
        assert east_full and p['weekday_from']==24. and p['monday_scale']==1.
        assert all(0<=hour<=10 and direction in DIRECTIONS and volume>=0 for (hour,direction),volume in h_override.items())
    rates=share(z,p); v=(60*p['vL'],60*p['vH'])*3; theta=p['perception']
    ut=((1-p['refuse'])*p['utime']+p['refuse']*p['utrouble'])/3600
    mc=p['chainbays']*60/p['ctime']; mu=p['ubays']/ut; mi=p['gate']*3600/p['seconds']
    if p['freeflow']: mi=mc=mu=1.e8
    chainT=p['ctime']/60
    out=defaultdict(float); timeline=[]; masserr=0.; priceerr=0.
    def work(a,mg):
        return max(sum(a)/mi, sum(a[:4])/mg, (a[2]+a[3])/mc, (a[4]+a[5])/mu)
    for d in range(2):
        after_dir=0.;fifo=deque();q=[0.]*6;maxqueue=0.;ms=0.;plmax=0.;peakAt=beg;shut=False
        for t in range(int(60/dt)):
            h=beg+t*dt; live=h<end-1e-8
            if not live and sum(q)<1e-7:break
            if live: step=min(dt,end-h)
            else:
                h=end+(t-math.ceil((end-beg)/dt-1.e-8))*dt
                step=dt
            weekday=east_full and h>=p['weekday_from']-1.e-8
            r20_open=east_full and h>=WINDOW['R20_3'][1]-1.e-8
            scale=1.-p['r20_relief'] if r20_open else 1.
            vmax=[0.,0.]; raw=[0.,0.]
            storm=start<=h<finish
            n0=sum(q); leak=max(n0-p['K'],0.)
            # Time to traverse at most 10 km of affected 2-lane approach: 40 -> 8 km/h.
            period=p['plowBase']+p['plow']*min(10.,leak/p['density'])*(1/8-1/40)
            mg=(p['storm'] if storm else p['main'])*p['plowBase']/period
            if p['freeflow']: mg=1e8
            if not live: mg=max(mg,p['main'])   # no post-window arrivals; finish residual checks
            if p['cutoff'] and n0>=p['cutoff']: shut=True
            snow=p['snowkm']*(1/(40 if storm else 50)-1/80)
            passage=snow+p['seconds']/3600
            tt=(passage,passage,passage+chainT,passage+chainT,passage,passage)
            arr=[0.]*6; accepted=[0.]*6
            dem=[0.,0.]; alt=0.; gain=0.; expect=0.; vehiclecost=0.
            if live:
                idx=(int(h+1e-8)-7)%24
                for i in (0,1):
                    flow=X[z,d,i][idx]
                    if weekday:
                        flow=WEEK['E',DIRECTIONS[d],('light','heavy')[i]][idx]*p['monday_scale']
                        if i==0 and keep:
                            oldH=WEEK['E',DIRECTIONS[d],'heavy'][idx]
                            newH=h_override.get((int(h+1.e-8)-24,DIRECTIONS[d]),oldH)
                            # Keep demand AFTER the weather adjustments fixed in each direction and hour.
                            flow+=(oldH-newH)*p['weatherH']/p['weatherL']
                            assert flow>=0.
                        if i==1 and h_override:
                            flow=h_override.get((int(h+1.e-8)-24,DIRECTIONS[d]),flow)
                    if z=='W' and p['holiday_shape']:
                        # alternative Sunday directional pattern, preserving western day/night totals
                        sl=slice(0,12) if idx<12 else slice(12,24)
                        flow=X['E',d,i][idx]*sum(sum(X['W',j,i][sl]) for j in (0,1))/sum(sum(X['E',j,i][sl]) for j in (0,1))
                    elif z=='W' and p['upbias']!=1:
                        a,b=X[z,0,i][idx],X[z,1,i][idx]; up=a*p['upbias']/(a*p['upbias']+b)
                        flow=(a+b)*(up if d==0 else 1-up)
                    raw[i]=flow*step
                    dem[i]=flow*step*(p['weatherL'],p['weatherH'])[i]*p['demand']
                    # Standard program accepts winter tires or a fit chain. Optional all-chain stress.
                    r=0. if p['chain_all'] or (p['chain_peak'] and storm) else rates[i]
                    arr[i]=dem[i]*r
                    arr[2+i]=dem[i]*(1-r)*(p['chainL'],p['chainH'])[i]
                    arr[4+i]=dem[i]*(1-r)*(1-(p['chainL'],p['chainH'])[i])*p['rho']
                left=end-(h+step/2)
                vmax=tuple(2*p['loss']*scale*min(m,l*left) for m,l in zip((p['meanL'],p['meanH']),(p['relL'],p['relH'])))*3
                alt=sum(dem[i]*v[i]*vmax[i]/2 for i in (0,1))
                # Unweighted equivalent hours. No vehicle-class time value enters this sum.
                out['hours_A']+=sum(dem[i]*vmax[i]/2 for i in (0,1))
                def response(w):
                    return [a*max(p['force'],1-(tt[i]+theta*w)/vmax[i],0.) for i,a in enumerate(arr)]
                def implied(a):
                    # Virtual delay facing a cohort centered on midpoint of the step, fixed current conditions
                    return max(0.,work([q[i]+.5*a[i] for i in range(6)],mg)-step/2)
                if not shut:
                    if p['remote']:
                        # Proportional allocation. Some unallocated requests still arrive and join the same queue.
                        a=response(0.)
                        # Plans based on the declared quota, with no automatic update for a missed forecast
                        planned=(p['plan_peak'] if storm and p['plan_peak'] else mg)
                        frac=min(1.,p['book']*step/max(work(a,planned),1.e-15))
                        accepted=[b*(frac+(1-frac)*p['leakage']) for b in a]
                    else:
                        lo,hi=0.,implied(arr)+1e-10
                        for _ in range(35):
                            mid=(lo+hi)/2
                            if implied(response(mid))>mid:lo=mid
                            else:hi=mid
                        expect=(lo+hi)/2;accepted=response(expect)
                        priceerr=max(priceerr,abs(implied(accepted)-expect))
                # Uniform outside loss on [0,vmax]; participants come from its upper tail.
                for i in range(4):
                    a=accepted[i]
                    cut=min(vmax[i]*(1-p['force']),tt[i]+theta*expect)
                    out['hours_avoided']+=a*(vmax[i]+cut)/2
                    out['hours_travel']+=a*tt[i]
                    gain+=a*v[i]*(vmax[i]+cut)/2
                    vehiclecost+=a*v[i]*tt[i]
                out['A']+=alt
                out['avoided']+=gain;out['travel_fit']+=vehiclecost
                out['ureturn']+=sum(accepted[i]*v[i]*(p['retExtra']+ut+p['seconds']/3600) for i in (4,5))
                out['demand']+=sum(dem);out['attempt']+=sum(accepted)
                out['unready']+=sum(arr[4:]);out['pass']+=sum(accepted[:4]);out['fit']+=sum(accepted[2:4]);out['turn']+=sum(accepted[4:])
                out['peak_intent']=max(out['peak_intent'],sum(response(0.))/step)
                out['max_hr_demand']=max(out['max_hr_demand'],sum(dem)/step)
            before=q[:]
            if sum(accepted)>1e-10:
                fifo.append(accepted[:]); q=[a+b for a,b in zip(q,accepted)]
            # Head-of-line blocking: each batch is processed in the same mix in which it arrived.
            capacity=[step*x for x in (mi,mg,mc,mu)]; done=[0.]*6
            while fifo:
                a=fifo[0]; use=(sum(a),sum(a[:4]),sum(a[2:4]),sum(a[4:]))
                frac=min([1.]+[max(0.,r/x) for r,x in zip(capacity,use) if x>1.e-10])
                for i in range(4): capacity[i]-=frac*use[i]
                for i in range(6):
                    b=a[i]*frac;q[i]=max(0.,q[i]-b);done[i]+=b;a[i]-=b
                if frac>1.-1.e-10:fifo.popleft()
                else:break
            masserr=max(masserr,abs(sum(accepted)+n0-sum(done)-sum(q)))
            n=sum(q);over=max(0.,n-p['K'])
            if n>maxqueue:maxqueue=n;peakAt=h+step
            plmax=max(plmax,period*60)
            if n>p['K']+1e-6:ms+=step
            if live and h+step>=end-1e-8:out['at_end']+=n
            out['q_hours']+=(n+n0)*step*.5
            out['spill_hours']+=(over+leak)*step*.5
            out['wait']+=sum((q[i]+before[i])*v[i] for i in range(6))*step*.5
            out['served']+=sum(done);out['after']+=step if not live else 0.
            if not live: after_dir+=step
            if live and storm:out['cycles']+=step/period;out['cycles0']+=step/p['plowBase']
            if record:
                # Interval charges. Entry decisions/slow travel are assigned to the arrival interval,
                # queue and spill costs to their actual interval. Excludes operating expense.
                wait_cost=sum((q[i]+before[i])*v[i] for i in range(6))*step*.5
                turn_cost=sum(accepted[i]*v[i]*(p['retExtra']+ut+p['seconds']/3600) for i in (4,5))
                side_cost=(over+leak)*step*.5*p['side']*v[0]
                timeline.append(dict(zone=z,direction=DIRECTIONS[d],t=h,start=win(h),end=win(h+step),demand=sum(dem),attempt=sum(accepted),ready=sum(accepted[:2]),fit=sum(accepted[2:4]),reject=sum(accepted[4:]),outflow=sum(done[:4]),returned=sum(done[4:]),queue=n,spill=over,km_equiv=over/p['density'],plow_min=period*60,quota_per_h=mg,expected_wait_h=expect,base_yen=alt,avoided_yen=gain,
                    step_min=step*60,live=int(live),raw_L=raw[0],raw_H=raw[1],demand_L=dem[0],demand_H=dem[1],
                    day_offset=int(h//24),weekday_proxy=int(weekday),r20_reopened=int(r20_open),
                    outside_multiplier=scale,mean_L=vmax[0]/2,mean_H=vmax[1]/2,
                    timeB_yen=alt-gain+vehiclecost+wait_cost+turn_cost+side_cost))
        assert sum(q)<1e-6
        direction=DIRECTIONS[d]
        workcost=labor_by_direction(z,direction,p,beg,end+after_dir)
        out['after_'+direction]=after_dir
        for key in ('person_h','night_person_h','base_yen','night_yen','expenses_yen','labor_yen'):
            out[key]+=workcost[key]
        out['labor_'+direction]=workcost['labor_yen']
        out['Q_'+DIRECTIONS[d]]=maxqueue;out['peak_'+DIRECTIONS[d]]=peakAt
        out['max_q']=max(out['max_q'],maxqueue);out['spill_dir_h']+=ms
        out['max_plow_min']=max(out['max_plow_min'],plmax)
    out['side']=out['spill_hours']*p['side']*v[0]
    out['fixed_yen']=p['fixed']
    out['booking_yen']=p['booking_fee'] if p['remote'] else 0.
    # IC planning is independent of the representative traffic queue. The
    # historical 18h15 case keeps its originally published 12-person posts.
    from entrances import entrance_totals
    ag=entrance_totals(z,p['ic_case'],round(60*p.get('start_delay_h',0)),round(60*p['hours_extra'])) if not p['short_v4'] else {}
    out['main_op']=p['op']*(out['fixed_yen']+out['labor_yen']+out['booking_yen'])
    out['ic_op']=p['op']*ag.get('cost',0)
    out['extra_op']=out['main_op']+out['ic_op']
    out['ic_person_h']=ag.get('person_h',0)
    out['total_person_h']=out['person_h']+out['ic_person_h']
    out['ic_night_person_h']=ag.get('night_person_h',0)
    out['ic_peak']=ag.get('max_staff',0)
    out['main_peak']=2*(workcost['core']+workcost['relief'])
    out['combined_peak']=out['main_peak']+out['ic_peak']
    assert abs(out['person_h']-(2*(end-beg)+out['after'])*out['main_peak']/2)<1.e-5
    out['remain']=out['A']-out['avoided']
    out['B']=sum(out[k] for k in ('remain','travel_fit','ureturn','wait','side','extra_op'))
    out['save']=out['A']-out['B']
    out['hours_remain']=out['hours_A']-out['hours_avoided']
    out['hours_return']=out['turn']*(p['retExtra']+ut+p['seconds']/3600)
    out['hours_side']=out['spill_hours']*p['side']
    out['hours_B_trips']=out['hours_remain']+out['hours_travel']+out['q_hours']+out['hours_return']
    out['hours_B']=out['hours_B_trips']+out['hours_side']
    out['hours_saved']=out['hours_A']-out['hours_B']
    out['time_loss_B_yen']=out['B']-out['extra_op']
    out['saved_time_yen']=out['A']-out['time_loss_B_yen']
    # Areas and costs may be zero for artificial no-demand tests.
    def reduction(first,second):
        return 100*(first-second)/first if first else 0.
    out['pct_time']=reduction(out['hours_A'],out['hours_B'])
    out['pct_trips']=reduction(out['hours_A'],out['hours_B_trips'])
    out['pct_money']=reduction(out['A'],out['time_loss_B_yen'])
    out['pct_cost']=reduction(out['A'],out['B'])

    out['excess_km']=max(0.,out['max_q']-p['K'])/p['density']
    out['break_p']=out['save']/(3000*8*(.90*v[0]+.10*v[1]))
    out['turn_rate']=out['turn']/max(1.,out['attempt'])
    out['avgwait_min']=out['q_hours']*60/max(1.,out['attempt'])
    out['cycle_loss_pct']=100*(1-out['cycles']/max(1e-8,out['cycles0'])) if out['cycles0'] else 0.
    out['masserr']=max(masserr,abs(out['attempt']-out['served']),abs(out['pass']+out['turn']-out['attempt']))
    out['gap_h']=priceerr
    assert out['masserr']<1e-5 and priceerr<1e-6 and out['remain']>=-1e-5
    out['period_min']=round((end-beg)*60,6)
    out['r20_relief']=p['r20_relief'] if east_full else 0.
    out['weekday_from']=p['weekday_from'] if east_full else -1.
    out['monday_scale']=p['monday_scale'] if east_full else 0.
    return dict(out),timeline
