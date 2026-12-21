"""Audit equivalent loss hours in the two base cases (both directions).
Class-specific replays assign a value of 1 per vehicle-hour to one class and
zero to the other. Cost weights do not affect behaviour or service in model.py.
We also audit the sum with the original prices and the queue integral.
"""
from model import run,write,BASE,RES,read
import csv,math
def main():
    results=[]; tests=[]; classes=[]; staffing=[]
    def check(z,name,actual,ref,tol=1.e-5):
        assert abs(actual-ref)<tol,(z,name,actual,ref)
        tests.append(dict(zone=z,test=name,actual=actual,reference=ref,error=abs(actual-ref)))
    for z in 'EW':
        r,tr=run(z,record=True)
        direct,_=run(z,dict(side=0,op=0))
        unit,_=run(z,dict(vL=1/60,vH=1/60,op=0))
        check(z,'A_hours',r['hours_A'],unit['A'])
        check(z,'B_hours',r['hours_B'],unit['B'])
        check(z,'B_direct_hours',r['hours_B_trips'],unit['B']-unit['side'])
        check(z,'side_hours',r['hours_side'],unit['side'])
        check(z,'reduction_hours_pct',r['pct_time'],100*unit['save']/unit['A'])
        check(z,'A_all_losses',r['A'],direct['A'])
        check(z,'B_all_losses',r['time_loss_B_yen'],direct['B']+r['side'])
        check(z,'B_social_cost',r['B'],direct['B']+r['side']+r['extra_op'])
        check(z,'hours_additivity',r['hours_B'],sum(r[k] for k in ('hours_remain','hours_travel','q_hours','hours_return','hours_side')))
        # 5-minute steps exactly tile each base period, at both measurement sites.
        assert r['after']==0
        check(z,'queue_hours',r['q_hours'],sum(k['queue'] for k in tr)*5/60)
        check(z,'outside_hours',r['spill_hours'],sum(k['spill'] for k in tr)*5/60)
        check(z,'B_time_pct',r['pct_money'],100*(1-(direct['B']+r['side'])/r['A']))
        check(z,'social_pct',r['pct_cost'],100*(1-r['B']/r['A']))
        m={}
        for k in ('L','H'):
            f,_=run(z,dict(vL=(k=='L')/60,vH=(k=='H')/60,side=0,op=0))
            v=BASE['v'+k]*60
            m[k]=f
            check(z,'attempts_'+k,f['attempt'],r['attempt'])
            check(z,'queue_peak_'+k,f['max_q'],r['max_q'])
            classes.append(dict(zone=z,vehicle_class=k,yen_per_vehicle_hour=v,hours_A=f['A'],hours_B=f['B'],
                            hours_remain=f['remain'],hours_travel=f['travel_fit'],hours_wait=f['wait'],
                            hours_turn=f['ureturn'],hours_saved=f['save'],pct_time=100*f['save']/f['A'],
                            yen_A=f['A']*v,yen_B=f['B']*v))
        for col in ('A','B','remain','wait','ureturn','travel_fit','avoided'):
            check(z,'original_yen_'+col,sum(m[k][col]*BASE['v'+k]*60 for k in ('L','H')),direct[col])
        check(z,'trip_hours_sum',m['L']['B']+m['H']['B'],r['hours_B_trips'])
        check(z,'A_hours_sum',m['L']['A']+m['H']['A'],r['hours_A'])
        for measure,a,b in [('trip_hours',r['hours_A'],r['hours_B_trips']),('all_hours',r['hours_A'],r['hours_B']),
                            ('trip_loss_yen',direct['A'],direct['B']),('time_loss_yen',r['A'],r['time_loss_B_yen']),
                            ('incl_operation_yen',r['A'],r['B'])]:
            results.append(dict(zone=z,measure=measure,A=a,B=b,A_minus_B=a-b,reduction_pct=100*(a-b)/a))
        posts=r['main_peak']
        teams=4 if z=='E' else 3
        staffing.append(dict(zone=z,posts=posts,person_hours=r['person_h'],night_person_hours=r['night_person_h'],
                    person_days_8h=r['person_h']/8,example_teams=teams,example_people=posts*teams,example_qualified=4*teams,
                    example_others=teams*(posts-4),ic_staff_peak=r['ic_peak'],total_staff_peak=r['combined_peak'],all_person_h=r['total_person_h']))
    write('time_comparison.csv',results)
    write('time_by_class.csv',classes)
    write('time_checks.csv',tests)
    write('staffing_example.csv',staffing)
    print(len(tests),'equivalent time and cost checks passed')
if __name__=='__main__': main()
