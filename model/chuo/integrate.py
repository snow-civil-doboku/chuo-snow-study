"""第8版の費用内訳、同時配置、損益分岐と検証結果。E・Wで利用者便益は合算しない。"""
from model import write,RES
import csv,math
def get(name):
    def val(t):
        try:return float(t)
        except ValueError:return t
    with (RES/(name+'.csv')).open(encoding='utf-8-sig') as f:
        return [{k:val(v) for k,v in r.items()} for r in csv.DictReader(f)]
def main():
    metrics=[];schedule=[];checks=[]
    def eq(key,a,b):
        assert abs(a-b)<1e-5,(key,a,b)
        checks.append(dict(check=key,value=a,expected=b,error=a-b))
    rows={(r['case'],r['zone']):r for r in get('cases')}
    ic={(r['case'],r['zone']):r for r in get('economic')}
    for z in 'EW':
        r=rows['base',z];x=ic['base',z];posts=r['main_peak'];teams=math.ceil(r['period_min']/480)
        for loc,duty,relief,rankA,person,night,assign,aa,direct,premium,expense,fixed,op,pts in [
            ('main',24,4,4,r['person_h'],r['night_person_h'],posts*teams,4*teams,
             r['base_yen'],r['night_yen'],r['expenses_yen'],r['fixed_yen'],r['main_op'],2),
            ('IC',x['max_duty'],x['max_relief'],x['max_rankA'],x['person_h'],x['night_person_h'],x['assign'],x['assign_A'],
             x['direct'],x['night_yen'],x['expense'],x['fixed'],x['cost'],x['points'])]:
            metrics.append(dict(zone=z,location=loc,points=pts,core=duty,relief=relief,staff=duty+relief,rankA=rankA,rankB=duty+relief-rankA,
                                person_h=person,night_h=night,assign=assign,assign_A=aa,direct=direct,night_yen=premium,labor=direct+premium,
                                expense=expense,fixed=fixed,cost=op))
            eq(z+loc+'_op',op,direct+premium+expense+fixed)
        for case in ['base','adverse']:
            for a,b in [('B','B'),('save','gap'),('extra_op','op_total'),('main_op','main_op'),('combined_peak','combined_max_staff'),('ic_op','cost')]:
                eq(z+case+a,rows[case,z][a],ic[case,z][b])
        for k in ['mon_ratio','mon_low']:
            x=ic[k,z];r2=next(v for v in get('monday_cases') if v['case']==x['model']) if z=='E' else r
            eq(z+k,x['gap'],r2['save'])
    for item in get('base_schedule'):
        start=item['start'];east=28 if 540<=start<2080 else 0;west=28 if 600<=start<1680 else 0
        schedule.append(dict(start=start,end=item['end'],IC_E=item['east'],IC_W=item['west'],IC=item['staff'],main_E=east,main_W=west,
                       main=east+west,E=east+item['east'],W=west+item['west'],staff=east+west+item['staff'],
                       core=(east+west)*6/7+item['duty'],relief=(east+west)/7+item['relief'],rankA=(east+west)/7+item['rankA']))
    sums=metrics[:]
    for z in ('E','W','EW'):
        for part in ('main','IC','both'):
            if len(z)==1 and part!='both':continue
            s=[x for x in metrics if x['zone'] in z and (part=='both' or x['location']==part)]
            sums.append(dict(zone=z,location=part,**{k:sum(v[k] for v in s) for k in metrics[0] if k not in ('zone','location')}))
    tot=sums[-1]
    for k in ['staff','core','relief','rankA']:eq(k,tot[k],max(i[k] for i in schedule))
    eq('person_hours',tot['person_h'],sum(i['staff']*(i['end']-i['start'])/60 for i in schedule))
    eq('all_op',tot['cost'],sum(rows['base',z]['extra_op'] for z in 'EW'))
    eq('combined_peak',tot['staff'],369);eq('cost',tot['cost'],40393476.43333334)
    for k,r in rows.items():
        eq('_'.join(k)+'_sum',r['B'],r['time_loss_B_yen']+r['main_op']+r['ic_op'])
    for x in get('grid'):
        if x['scale']==1 and x['rho']==.25 and x['quota']==450 and x['perception']==1:
            eq(x['zone']+'_grid',x['save'],rows['base',x['zone']]['save'])
    write('integrated.csv',sums);write('schedule.csv',schedule);write('integrated_checks.csv',checks)
    print('本線・ICの合算と費用の照合',len(checks),'項目')
if __name__=='__main__':main()
