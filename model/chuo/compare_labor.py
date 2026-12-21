"""Reproduce wage and price sensitivity calculations and verify independently."""
from model import run, BASE, interval,write
from labor import labor_by_direction, night_hours
import math
variants={'base':{},'B_only':dict(staff='onlyB'),'worker_only':dict(staff='onlyWorker'),
          'mixed':dict(staff='mixed'),'one_A':dict(staff='oneA'),'no_relief':dict(relief=False),'v7_main':dict(relief=False,expenses=False),'without_night':dict(night_pay=False),
          'holiday20':dict(holiday20=True),'no_expenses':dict(expenses=False),'without_fixed':dict(fixed=0.),
          'Tokyo_both':dict(region_up='Tokyo'),'Kanagawa_both':dict(region_down='Kanagawa')}
def main():
    summary=[];items=[];tests=[]
    def test(z,name,a,b):
        assert abs(a-b)<1e-5,(z,name,a,b)
        tests.append(dict(zone=z,test=name,actual=a,reference=b,difference=a-b))
    for z in 'EW':
        s,e=interval(z,BASE)
        r,_=run(z)
        # Independent calculation using published rates and the assumed site locations.
        a,b,w=(20500+20200,18700*2,27000+26800) if z=='E' else (17100*2,15300*2,24600*2)
        h,t=(25+40/60,7.) if z=='E' else (18.,6.)
        std=(2*a+12*b)*h/8
        ca,cb=(30300+29800,27600*2) if z=='E' else (25300*2,22600*2)
        fees=(2*(ca-a)+12*(cb-b))*h/8
        premium=(2*a*.027+12*b*.028)*t
        test(z,'hours',r['person_h'],28*h)
        test(z,'night_h',r['night_person_h'],28*t)
        test(z,'day',r['base_yen'],std)
        test(z,'night',r['night_yen'],premium)
        test(z,'expenses',r['expenses_yen'],fees)
        test(z,'op',r['main_op'],1e6+std+premium+fees)
        test(z,'both',r['extra_op'],r['main_op']+r['ic_op'])
        test(z,'split',r['save'],r['A']-(r['B']-r['extra_op'])-r['extra_op'])
        for k,override in variants.items():
            if z=='W' and k.endswith('_both'):continue
            p=BASE|override
            result,_=run(z,p)
            parts=[labor_by_direction(z,d,p,s,e+result['after_'+d]) for d in ('down','up')]
            items.extend([dict(case=k,**part) for part in parts])
            test(z,'item_sum_'+k,sum(part['labor_yen'] for part in parts),result['labor_yen'])
            test(z,'same_time_cost_'+k,r['B']-r['extra_op'],result['B']-result['extra_op'])
            if k=='B_only':test(z,'B_only',result['labor_yen']-result['expenses_yen'],14*b*(h/8+.028*t))
            if k=='worker_only':test(z,'worker_only',result['labor_yen']-result['expenses_yen'],14*w*(h/8+.026*t))
            if k=='holiday20':
                sunday=24-s
                test(z,k,result['labor_yen'],(2*a+12*b)*(h-sunday)/8+(2*a*.145+12*b*.153)*sunday+premium+fees)
            summary.append(dict(zone=z,case=k,**{x:result[x] for x in ('person_h','night_person_h','base_yen','night_yen','expenses_yen','labor_yen','fixed_yen','main_op','ic_op','extra_op','A','B','save','max_q')}))
    for b,e,n in [(9,22,0),(9,27.25,5.25),(9,34+40/60,7),(9,28,6),(9,32,7),(22,29,7),(23,51,11)]:
        test('both','night_%g_%g'%(b,e),night_hours(b,e),n)
    write('labor.csv',summary);write('labor_by_direction.csv',items);write('labor_checks.csv',tests)
    print(len(tests),'labor tests passed')
if __name__=='__main__':main()
