"""Reproduce the v4 short window separately and audit the v8 calendar and phases."""
from model import run,write,BASE,WINDOW,RES
import csv,math
LABEL='暫定の短時間シナリオ'
FIELDS=['period_min','demand','pass','turn','fit','A','time_loss_B_yen','saved_time_yen','extra_op','B','save',
        'hours_A','hours_B','hours_saved','pct_time','pct_money','pct_cost','max_q','person_h','night_person_h']
def main():
    tests=[]
    def check(name,a,b,tol=1.e-5):
        assert abs(a-b)<tol,(name,a,b)
        tests.append(dict(check=name,actual=a,reference=b,error=a-b))
    old,to=run('E',dict(short_v4=True),True)
    now,tn=run('E',{},True)
    west,tw=run('W',{},True)
    for result,t,start,end,n,key in [(now,tn,540,2080,308,'E_full'),(old,to,540,1635,219,'E_short'),(west,tw,600,1680,216,'W_full')]:
        check(key+'_interval',result['period_min'],end-start)
        for d in ('up','down'):
            sel=[i for i in t if i['direction']==d]
            check(key+'_'+d+'_steps',len(sel),n)
            assert [round(i['t']*60) for i in sel]==list(range(start,end,5))
            check(key+'_'+d+'_end',sel[-1]['t']*60+sel[-1]['step_min'],end)
        check(key+'_closure_yen',sum(i['base_yen'] for i in t),result['A'])
        check(key+'_screening_yen',sum(i['timeB_yen'] for i in t),result['time_loss_B_yen'])
        check(key+'_demand',sum(i['demand'] for i in t),result['demand'])
    check('full_minus_short_minutes',now['period_min']-old['period_min'],445)
    check('post_reopening_minutes',(WINDOW['E_full'][1]-WINDOW['R20_3'][1])*60,340)
    check('night_person_hours',now['night_person_h'],28*7)
    check('person_hours',now['person_h'],28*1540/60)
    for field,ref in [('A',209994178.5121881),('B',173154725.96458763),('save',36839452.54760048),
                      ('hours_A',66451.02265625),('hours_B',58311.541967837),('pct_time',12.2488418734),
                      ('person_h',438),('demand',43338.875)]:
        check('v4_'+field,old[field],ref)
    check('west_v8_yen',west['save'],37196815.54544986)
    write('provisional_v4.csv',[dict(label=LABEL,zone='E',start='12/20 09:00',end='12/21 03:15',**old)])
    write('provisional_trace.csv',[dict(label=LABEL,**i) for i in to])
    def pack(label,z,start,end,info):
        return dict(label=label,zone=z,start=start,end=end,**{k:info[k] for k in FIELDS})
    write('windows_comparison.csv',[pack('八王子側・全期間','E','12/20 09:00','12/21 10:40',now),
          pack(LABEL,'E','12/20 09:00','12/21 03:15',old),pack('諏訪側・全期間','W','12/20 10:00','12/21 04:00',west)])
    bins=[(9,24,'20日 09:00–24:00'),(24,27.25,'21日 00:00–03:15'),(27.25,29,'21日 03:15–05:00'),(29,34+40/60,'21日 05:00–10:40')]
    def total(t,a,b,lab):
        sel=[i for i in t if a-1e-8<=i['t']<b-1e-8 and i['live']]
        raw={field:sum(i[field] for i in sel) for field in ['raw_L','raw_H','demand_L','demand_H','demand','attempt','outflow','returned','base_yen','timeB_yen']}
        return dict(period=lab,minutes=round((b-a)*60),**raw,time_saving_yen=raw['base_yen']-raw['timeB_yen'])
    report=[total(tn,*row) for row in bins]
    write('phases_E.csv',report)
    for j,ref in enumerate([41680.3,2750.975,1698.725,12493.5]):
        check('phase_'+str(j)+'_flow',report[j]['demand'],ref)
    check('phase_A',sum(i['base_yen'] for i in report),now['A'])
    check('phase_B',sum(i['timeB_yen'] for i in report),now['time_loss_B_yen'])
    check('phase_savings_minus_ops',sum(i['time_saving_yen'] for i in report)-now['extra_op'],now['save'])
    for i in tn:
        minute=round(i['t']*60)
        assert i['weekday_proxy']==(minute>=1440) and i['r20_reopened']==(minute>=1740)
        assert i['outside_multiplier']==(.75 if minute>=1740 else 1.)
    check('last_hour_raw_L',sum(i['raw_L'] for i in tn if i['t']>=34),(674+1277)*40/60)
    check('last_hour_raw_H',sum(i['raw_H'] for i in tn if i['t']>=34),(448+485)*40/60)
    profile=[]
    for z,trip,begin,last in [('E',tn,9,34+40/60),('W',tw,10,28.)]:
        for h in range(begin,math.ceil(last)):
            b=min(h+1,last)
            for d in ('up','down'):
                sl=[row for row in trip if row['direction']==d]
                k=total(sl,h,b,f'12/{20+h//24} {h%24:02d}:00')
                profile.append(dict(zone=z,direction=d,source='W_holiday_split' if z=='W' else 'E_weekday_proxy' if h>=24 else 'E_holiday',
                                   r20_relief=.25 if z=='E' and h>=29 else 0.,**k))
    write('profile.csv',profile)
    scenarios=[]
    for change in (24.,29.,31.):
        for multiplier in (.8,1.,1.2):
            for relief in (0.,.25,.5):
                r,tr=run('E',dict(weekday_from=change,monday_scale=multiplier,r20_relief=relief),True)
                scenarios.append(dict(weekday_switch_hour=change-24,monday_scale=multiplier,r20_relief=relief,**{k:r[k] for k in FIELDS}))
                if multiplier==1. and change==24.:
                    check('pre05_unchanged_'+str(relief),sum(i['base_yen'] for i in tr if i['t']<29),sum(i['base_yen'] for i in tn if i['t']<29))
                    check('same_demand_'+str(relief),r['demand'],now['demand'])
    write('weekday_r20.csv',scenarios)
    write('period_checks.csv',tests)
    print(len(tests),'period checks passed')
if __name__=='__main__':main()
