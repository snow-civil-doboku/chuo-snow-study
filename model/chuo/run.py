from model import *
from compare_labor import variants
import itertools, concurrent.futures, os, sys
CASES={
'base':{},'one_gate':dict(gate=1),'four_gates':dict(gate=4),'slow_inspect':dict(seconds=10.),
'upper_sort':dict(seconds=6.05),'two_returns':dict(ubays=2),'forty_spaces':dict(chainbays=40),
'slow_turn':dict(utime=60,utrouble=300),'all_cooperate':dict(refuse=0),'difficult':dict(refuse=.2),
'poor_notice':dict(rho=.6),'hard_turn':dict(rho=.6,refuse=.2),'worst_turn':dict(rho=1.,refuse=.2),
'no_turn':dict(rho=0.),'winter_high':dict(sample='Jan'),'uniform_95':dict(winter=(.95,.99)),
'side_zero':dict(side=0.),'side_one':dict(side=1.),'no_plow_feedback':dict(plow=0.),
'low_storage':dict(K=50.),'high_storage':dict(K=300.),
'half_wait':dict(perception=.5),'short_wait':dict(perception=.7),'remote':dict(remote=True),
'book80':dict(remote=True,book=.8),'book80_05':dict(remote=True,book=.8,leakage=.05),
'book80_10':dict(remote=True,book=.8,leakage=.1),'book80_15':dict(remote=True,book=.8,leakage=.15),
'book80_error':dict(remote=True,book=.8,leakage=.05,plan_peak=450.,storm=250.),
'book80_flexible':dict(remote=True,book=.8,leakage=.05,storm=250.),
'remote_05':dict(remote=True,leakage=.05),'remote_10':dict(remote=True,leakage=.10),
'remote_25':dict(remote=True,leakage=.25),'remote_50':dict(remote=True,leakage=.50),
'cut':dict(cutoff=100.),'cut_before':dict(cutoff=50.),'all_chain':dict(chain_all=True),'peak_chain':dict(chain_peak=True),
'skew_w':dict(upbias=2.),'sun_w':dict(holiday_shape=True),'low_mobility':dict(demand=.5),'higher':dict(demand=1.2),
'no_weather':dict(weatherL=1.,weatherH=1.),'early_peak':dict(peakshift=-2.),'late_peak':dict(peakshift=2.),
'quota250':dict(storm=250.),'quota600':dict(storm=600.),'quota900':dict(storm=900.),
'bad_weather':dict(main=600.,storm=250.,peakshift=-2.,peakend=25.),
'strong_loss':dict(loss=1.5),'small_loss':dict(loss=.5),'tiny_loss':dict(loss=.25),'slow75':dict(snowkm=75.),
'early_reluctance':dict(demand=.7,rho=.1),'adverse':dict(perception=.7,rho=.6,refuse=.2,ic_case='adverse'),
'op3':dict(op=3),'vot_mix':dict(vL=(37826*43.74+1967*52.07)/39793,vH=(319*386.79+2436*101.93)/2755),
'step_15':dict(step=15),'step_2_5':dict(step=2.5),'step_1':dict(step=1),
'base_plus2':dict(hours_extra=2.),'base_plus3':dict(hours_extra=3.),
'sunny_holiday':dict(holiday_shape=True,sample='Jan'),
'combined_stress':dict(holiday_shape=True,sample='Jan',storm=250.,refuse=.2,perception=.7),
'no_chain_issue':dict(chainL=0.,chainH=0.),
'west_survey':dict(sample='Suwako_202512'),'east_survey':dict(sample='Dangozaka_202512'),
'all_ready':dict(winter=(1.,1.)),'all_ready_mainonly':dict(winter=(1.,1.),gate=2,seconds=0.01),
'winter_only':dict(chainL=0.,chainH=0.,rho=0.),
'no_aux_limit':dict(chainbays=500,ubays=50),
'book80_loss_half':dict(remote=True,book=.8,leakage=.05,loss=.5),
'book80_demand_high':dict(remote=True,book=.8,leakage=.05,demand=1.25),
}
EXTRA_E={
'open_no_relief':dict(r20_relief=0.),'open_half':dict(r20_relief=.5),
'monday80':dict(monday_scale=.8),'monday120':dict(monday_scale=1.2),
'switch05':dict(weekday_from=29.),'switch07':dict(weekday_from=31.),
'Ishikawa':dict(sample='Ishikawa_202512'),'Futaba':dict(sample='Futaba_202512'),
         'evening_spike':dict(demand=1.25,rho=.4,refuse=.2,perception=.65)}
def trial(item):
    z,k,p=item
    r,h=run(z,p,k in ('base','remote','remote_05','remote_10','adverse','peak_chain','sun_w','book80_05','book80_error','cut_before'))
    return (dict(zone=z,case=k,**r),[dict(case=k,**x) for x in h])
def grid(item):
    z,d,r,g,a=item
    y,_=run(z,dict(demand=d,rho=r,storm=g,perception=a))
    h0,h1=interval(z,BASE)
    rates={}
    for key in ('base','B_only','mixed','worker_only','no_expenses','holiday20','one_A'):
        rates['w_'+key]=sum(labor_by_direction(z,di,BASE|variants[key],h0,h1+y['after_'+di])['labor_yen'] for di in ('down','up'))
    assert abs(rates['w_base']-y['labor_yen'])<1.e-6
    return dict(zone=z,scale=d,rho=r,quota=g,perception=a,**{k:y[k] for k in
        ('A','B','save','demand','pass','turn','max_q','excess_km','cycle_loss_pct','avgwait_min',
         'wait','side','fit','spill_dir_h','person_h','night_person_h','extra_op','after_up','after_down','main_op','ic_op','ic_person_h','ic_night_person_h','combined_peak','hours_A','hours_B','hours_B_trips','hours_side','period_min','r20_relief','pct_time','pct_money','pct_trips')},**rates)
def tests():
    for z in 'EW':
        a,_=run(z,dict(freeflow=True))
        assert a['max_q']<1.e-7
        b,_=run(z,dict(demand=0))
        assert b['A']==0 and b['pass']==0 and b['B']==b['extra_op']
        c,_=run(z,dict(remote=True)); assert c['max_q']<1e-5
        d,_=run(z,dict(rho=0,winter=(0.,0.),chainL=0,chainH=0))
        assert d['pass']==d['turn']==0 and abs(d['B']-d['extra_op']-d['A'])<1e-3
        e,_=run(z,dict(winter=(1.,1.)))
        assert e['turn']==e['fit']==0
        assert abs(a['A']-c['A'])<1e-4
def compute_cutoff(z,arg,lo,hi,metric,crit,up=True,extra={}):
    def diff(x):
        r,_=run(z,{arg:x}|extra)
        return (r[metric]-crit)*(1 if up else -1)
    assert diff(lo)<0<=diff(hi),(arg,lo,hi,diff(lo),diff(hi))
    for _ in range(18):
        m=(lo+hi)/2
        if diff(m)>=0: hi=m
        else: lo=m
    return dict(zone=z,axis=arg,setting=json.dumps(extra),metric=metric,level=crit,threshold=(lo+hi)/2)
def cuts(args): return compute_cutoff(*args)
def main():
    tests();write('reference_profile.csv',PROFILE)
    (RES/'assumptions.json').write_text(json.dumps({'window_hours_JST':WINDOW,'base':BASE,'overrides':CASES,'east_only':EXTRA_E},indent=2),encoding='utf8')
    cases=[(z,k,p) for z in 'EW' for k,p in (CASES|(EXTRA_E if z=='E' else {})).items()]
    with concurrent.futures.ProcessPoolExecutor(max_workers=min(os.cpu_count() or 1,6)) as pool:
        casesdone=list(pool.map(trial,cases))
        write('cases.csv',[x[0] for x in casesdone]);write('trace.csv',[r for _,h in casesdone for r in h])
        print('Case tests OK',len(casesdone),flush=True)
        if '--quick' in sys.argv: return
        args=[(z,'demand',.10,1.9,'max_q',100) for z in 'EW']+[
            ('E','perception',.2,1.0,'save',0),('E','leakage',0.,.6,'max_q',100,True,dict(remote=True)),
            ('E','leakage',0.,.6,'max_q',100,True,dict(remote=True,book=.8)),
            ('W','storm',220.,600.,'max_q',100,False),
            ('E','rho',0.,.75,'turn_rate',3000/46000),('W','rho',0.,.8,'turn_rate',3000/46000)]
        write('cutpoints.csv',list(pool.map(cuts,args)))
        tasks=list(itertools.product('EW',[.3,.4,.5,.6,.7,.8,.9,1.,1.1,1.2,1.4],[0,.1,.25,.4,.6,1.],[250,450,600,900],[.7,1.]))
        data=list(pool.map(grid,tasks,chunksize=3));write('grid.csv',data)
        print('Grid complete',len(data))
if __name__=='__main__':main()
