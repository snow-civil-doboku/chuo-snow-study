"""Check the western profile with volumes held fixed inside the analysis window.
Run in this directory after run.py and verify.py. Standard library only.
No permanent change is made to the data files or model parameters.
"""
import csv
from copy import deepcopy
from model import run, X,RES,write,interval,BASE

def results():
    backup=deepcopy(X)
    first,last=interval('W',BASE)
    assert (first,last)==(10.,28.)
    # Indices 3...20, since profile[0]=07:00. Day 10-19, night 19-04.
    windows=[(3,12),(12,21)]
    def volume(zone,vehicle,a,b):
        return sum(sum(X[zone,d,vehicle][a:b]) for d in (0,1))
    out=[]
    try:
        for name,params in [('base',{}),('sun_w',{'holiday_shape':True}),('sun_matched',{})]:
            if name=='sun_matched':
                for i in (0,1):
                    for l,r in windows:
                        orig=volume('W',i,l,r)
                        scale=orig/volume('E',i,l,r)
                        for d in (0,1):
                            X['W',d,i][l:r]=[x*scale for x in X['E',d,i][l:r]]
                        assert abs(volume('W',i,l,r)-orig)<1e-7
            vals,ts=run('W',params,record=True)
            out.append(dict(zone='W',case=name,**vals))
            if name=='sun_matched':
                write('matched_trace.csv',ts)
        assert abs(out[0]['demand']-out[2]['demand'])<1.e-6
        write('matched.csv',out)
        print([(r['case'],r['demand'],r['A']/1e4,r['B']/1e4,r['max_q'],r['Q_up'],r['Q_down']) for r in out])
    finally:
        X.clear()
        X.update(backup)
if __name__=='__main__': results()
