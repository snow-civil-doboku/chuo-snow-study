"""Independent aggregate identities and sanity checks. Run after run.py."""
import csv, json, math
from model import ROOT,RES,run,X,SAMPLES,write
def load(name):
    with (RES/name).open(encoding='utf-8-sig') as f: return list(csv.DictReader(f))
r=load('cases.csv');t=load('trace.csv')
out=[]
for z in 'EW':
    def val(k,s='base'):
        return float(next(a[k] for a in r if a['case']==s and a['zone']==z))
    sel=[a for a in t if a['case']=='base' and a['zone']==z]
    def check(test,a,b,tol):
        assert abs(a-b)<tol,(z,test,a,b)
        out.append(dict(zone=z,test=test,actual=a,reference=b,abs_error=abs(a-b),tolerance=tol))
    check('cost_addition',sum(val(k) for k in ['remain','wait','ureturn','side','travel_fit','extra_op']),val('B'),1.e-5)
    check('actual_flow',sum(float(a['outflow']) for a in sel),val('pass'),1.e-5)
    check('actual_return',sum(float(a['returned']) for a in sel),val('turn'),1.e-5)
    check('max_net_inventory',val('max_q'),max(float(a['queue']) for a in sel),1.e-6)
    # Cumulative arrivals minus departures (Little's integral, 5 min intervals).
    hold=0.
    for direction in ['up','down']:
        accum=0.
        for a in sel:
            if a['direction']!=direction: continue
            hold+=accum/24
            accum+=float(a['attempt'])-float(a['outflow'])-float(a['returned'])
            hold+=accum/24
        check('final_outstanding_'+direction,accum,0.,1.e-6)
    check('total_vehicle_hours',hold,val('q_hours'),1.e-6)
    # Comparative time steps. 0.2% bound on conditional B.
    check('timestep_relative_diff',val('B')/val('B','step_1'),1.,.002)
    check('flow_residual_max',max(float(a['masserr']) for a in r if a['zone']==z),0.,1e-5)
    check('expectation_residual_max',max(float(a['gap_h']) for a in r if a['zone']==z),0.,1e-6)
    check('all_scenario_pass_balance',max(abs(float(a['attempt'])-float(a['turn'])-float(a['pass'])) for a in r if a['zone']==z),0.,1e-6)
    if z=='E':
        check('daily_traffic',sum(sum(X['E',j,i]) for i in (0,1) for j in (0,1)),57948.,1.e-6)
        check('potential_demand',(41947+883+9181+2/3)*.9+3928+3655+4230,val('demand'),1.e-6)
    else:
        check('daily_traffic',sum(sum(X['W',j,i]) for i in (0,1) for j in (0,1)),21156.,1.e-6)
write('checks.csv',out)
# Compute a demand-side, no-queue resource test for the actual census peak direction.
peak=[]
for z in 'EW':
    for name,p in [('base',{}),('winter_high',dict(sample='Jan')),('all_winter',dict(winter=(1.,1.))),('no_unready',dict(rho=0)),('more_unready',dict(rho=.6))]:
        _,data=run(z,p|dict(freeflow=True),True)
        a=max(data,key=lambda q:q['attempt'])
        g=900 if (z=='E' and a['t']<14) or (z=='W' and a['t']<12) else 450
        x,y,u,admit=[12*a[k] for k in ('attempt','fit','reject','outflow')]
        share=min(1.,(7200/6.3)/max(x,1e-8),80/max(y,1e-8),100/max(u,1e-8),g/max(admit,1e-8))
        peak.append(dict(zone=z,case=name,direction=a['direction'],time=a['start'],arrive=x,fit=y,turn=u,admit=admit,
                         min_gates=math.ceil(x*6.3/3600),min_spaces=math.ceil(y/4),min_return_bays=math.ceil(u/100),
                         need_main=admit,service_fraction=share))
write('instant.csv',peak)
a=peak[0]
d=2724*.9;h=128
wt=(d*71/130)*(1-(.375+6.3/3600)/3)+(h*54/55)*(1-(.375+6.3/3600)/5)
assert abs(wt+a['fit']-a['admit'])<1e-6
assert len(load('grid.csv'))==1056
print('Verified',len(out),'balances, limits and timestep tests, and peak equations')
