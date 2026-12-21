"""Scope audit, advance allocation, and paired hypothetical later starts. No live inputs."""
import csv
from model import run,write,ROOT,RES,WINDOW
from run import CASES
def load(path):
    with path.open(encoding='utf-8-sig') as file:
        return list(csv.DictReader(file))
def main():
    checks=[]
    def check(name,value,ref):
        assert abs(value-ref)<1.e-5,(name,value,ref)
        checks.append(dict(test=name,value=value,expected=ref,difference=value-ref))
    ic=load(ROOT/'data/ic_scope.csv')
    check('ic_name_count',len({r['name'] for r in ic}),len(ic))
    check('no_jct',sum('JCT' in i['name'] for i in ic),0)
    assert all(0<=int(i['after_0315'])<=int(i['initial'])<=1 for i in ic)
    times=sorted(set(WINDOW['E_full']+WINDOW['W_full']+WINDOW['E_short']))
    inventory=[]
    for t,end in zip(times,times[1:]):
        row=dict(from_offset_min=round(60*t),to_offset_min=round(60*end))
        for z in 'EW':
            a,b=WINDOW[z+'_full']
            col='initial' if t<WINDOW['E_short'][1] else 'after_0315'
            names=[i['name'] for i in ic if i['zone']==z and int(i[col]) and a<=t<b]
            row[z+'_IC']=len(names)
            row[z+'_names']='・'.join(names)
        row['count']=row['E_IC']+row['W_IC']
        inventory.append(row)
    check('num_phases',len(inventory),4)
    for n,(r,expected) in enumerate(zip(inventory,[(11,0),(11,9),(7,9),(7,0)])):
        for j,z in enumerate('EW'):check('phase_%d_%s'%(n+1,z),r[z+'_IC'],expected[j])
    write('ic_phases.csv',inventory)
    orig={(r['zone'],r['case']):r for r in load(RES/'cases.csv')}
    def comparecase(k,r):
        for metric in ('hours_A','hours_B','max_q','A','B','save','attempt','pass','turn'):
            check(k+'_'+metric,r[metric],float(orig['E',k][metric]))
    delay_rows=[]
    for delay in (0,1,2,3):
        params=dict(start_delay_h=delay)
        r,tr=run('E',params,True)
        if not delay: base=r;trace=tr;comparecase('base',r)
        s=str(delay)
        check(s+'_window',r['period_min'],1540-60*delay)
        check(s+'_rows',len(tr),(308-delay*12)*2)
        check(s+'_end',max(i['t']+i['step_min']/60 for i in tr),WINDOW['E_full'][1])
        check(s+'_start',min(i['t'] for i in tr),9+delay)
        check(s+'_later_traffic',r['demand'],sum(i['demand'] for i in trace if i['t']>=9+delay))
        check(s+'_A_truncated',base['A']-r['A'],sum(i['base_yen'] for i in trace if i['t']<9+delay))
        unit,_=run('E',dict(params,vL=1/60,vH=1/60,op=0))
        check(s+'_unit_HA',r['hours_A'],unit['A'])
        check(s+'_unit_HB',r['hours_B'],unit['B'])
        check(s+'_delay_effect',base['hours_saved']-r['hours_saved'],(base['hours_A']-r['hours_A'])-(base['hours_B']-r['hours_B']))
        check(s+'_balance',r['attempt'],r['pass']+r['turn'])
        check(s+'_queue',r['q_hours'],sum(y['queue']*y['step_min']/60 for y in tr))
        assert all(v['r20_reopened']==int(v['t']>=29) for v in tr)
        delay_rows.append(dict(case='base' if delay==0 else 'hypothetical',delay_h=delay,start_hour=9+delay,
                         **{m:r[m] for m in ('period_min','hours_A','hours_B','hours_saved','pct_time','max_q','A','B','save','labor_yen','extra_op')},
                         drop_A=base['hours_A']-r['hours_A'],drop_B=base['hours_B']-r['hours_B'],drop_gap=base['hours_saved']-r['hours_saved']))
    write('paired_starts.csv',delay_rows)
    reservations=[]
    for k in ['book80','book80_05','book80_10','book80_15','book80_error','book80_flexible']:
        params=CASES[k]
        r,_=run('E',params)
        comparecase(k,r)
        check(k+'_outcome',r['attempt'],r['pass']+r['turn'])
        check(k+'_gap',r['save'],r['A']-r['B'])
        check(k+'_assumed_cost',r['booking_yen'],1200000)
        reservations.append(dict(case=k,slot_share=params['book'],unallocated_arrival=params.get('leakage',0),
                           storm_assumed=params.get('plan_peak',params.get('storm',450)),storm_actual_case=params.get('storm',450),
                           **{m:r[m] for m in ('attempt','turn','pass','max_q','at_end','hours_A','hours_B','pct_time','booking_yen','A','B','save')}))
    write('booking_policy.csv',reservations)
    write('policy_checks.csv',checks)
    print(len(checks),'checks on IC scope, reservation scenarios and paired starts passed')
if __name__=='__main__':main()
