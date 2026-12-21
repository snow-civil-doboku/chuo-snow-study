"""Operating costs of B, in yen. March 2026 MLIT rates, refs [17]-[20].
A and B in this module's job counts refer to the ranks of traffic guards.
The managed line is treated as a single work location in each direction.
Unqualified-only prices are arithmetic comparators, not deployment plans.
"""
from pathlib import Path
import csv, math
with (Path(__file__).resolve().parent/'data'/'labor_202603.csv').open(encoding='utf-8-sig') as f:
    RATES={(r['pref'],r['job']):tuple(float(r[x]) for x in
        ('day_yen','night_add','holiday_hour','with_expenses_yen')) for r in csv.DictReader(f)}
PREF={'E':{'down':'Tokyo','up':'Kanagawa'},'W':{'down':'Nagano','up':'Nagano'}}
def night_hours(start,end):
    # Union of 22:00 - 05:00 intervals, time in hours since 2026-12-20 00:00 JST.
    return sum(max(0.,min(end,24*j+29)-max(start,24*j+22))
               for j in range(math.floor(start/24)-1,math.floor(end/24)+1))
def labor_by_direction(zone,d,params,start,end):
    p=params
    pref=p.get('region_'+d) or PREF[zone][d]
    core=3*p['gate']+6
    relief=math.ceil(core/6) if p.get('relief',True) else 0
    jobs=core+relief
    nA=1+int(relief>0)
    staffing=p.get('staff','AB')
    counts={'AB':(nA,jobs-nA,0),'onlyB':(0,jobs,0),'onlyWorker':(0,0,jobs),
            'oneA':(1,jobs-1,0),'mixed':(nA,jobs-nA-6,6)}[staffing]
    span=end-start
    # Weekend service roster is normal by default. Stress case uses Dec 20 as a statutory holiday.
    hol=max(0.,min(end,24.)-max(0.,start)) if p.get('holiday20',False) else 0.
    nh=night_hours(start,end) if p.get('night_pay',True) else 0.
    basic=night=expenses=0.
    for j,n in zip(('A','B','worker'),counts):
        day,k,kh,inc=RATES[pref,j]
        basic+=n*day*((span-hol)/8+hol*kh)
        night+=n*day*k*nh
        if p.get('expenses',False):
            expenses+=n*(inc-day)*span/8
    return dict(zone=zone,direction=d,pref=pref,core=core,relief=relief,n_A=counts[0],n_B=counts[1],n_worker=counts[2],
                hours=span,night=nh,holiday=hol,person_h=span*jobs,night_person_h=nh*jobs,
                base_yen=basic,night_yen=night,expenses_yen=expenses,labor_yen=basic+night+expenses)
