"""Rebuild the public-facing data from the frozen v8 results using Python 3.10+."""
from pathlib import Path
import io,csv,json,zipfile,math
DIR=Path(__file__).resolve().parents[1]/'docs'
def rows(z,n):
    return list(csv.DictReader(io.StringIO(z.read('中央道の大雪時規制/chuo/results/'+n+'.csv').decode('utf-8-sig'))))
def select(r,fields):
    return {k:float(r[k]) for k in fields.split()}
def main():
    with zipfile.ZipFile(DIR/'files/recalculation.zip') as z:
        data={}
        cases=rows(z,'cases')
        eco=rows(z,'economic')
        trace=rows(z,'trace')
        for zone,n in [('E',308),('W',216)]:
            q=next(r for r in eco if r['zone']==zone and r['case']=='base')
            area=data[zone]=select(q,'arrivals delay_cost_per_min tipping_min')
            for key in ['base','four_gates','forty_spaces','winter_high','all_ready','book80_05','book80_error','tiny_loss']:
                r=next(r for r in cases if r['zone']==zone and r['case']==key)
                x=area[key]=select(r,'A B extra_op save hours_A hours_B max_q pass')
                assert abs(x['A']-x['B']-x['save'])<1e-5
                assert float(r['period_min'])==n*5
            assert abs(area['base']['save']/area['delay_cost_per_min']-area['tipping_min'])<1e-6
            for direction in ['up','down']:
                a=[r for r in trace if r['case']=='base' and r['zone']==zone and r['direction']==direction]
                assert len(a)==n
                area[direction]=[0]+[round(float(r['queue']),3) for r in a]
                assert math.isclose(max(area[direction]),max(map(lambda r:float(r['queue']),a)),abs_tol=.001)
            assert round(max(area['up']+area['down']))==round(area['base']['max_q'])
        data['ics']=[dict(zone=r['zone'],name=r['name'],**select(r,'points peak_flow max_staff cost assign')) for r in rows(z,'base_ics')]
        assert len(data['ics'])==20
        for z0 in 'EW':
            assert abs(sum(c['cost'] for c in data['ics'] if c['zone']==z0)-float(next(r for r in eco if r['zone']==z0 and r['case']=='base')['cost'])) < 1e-5
        dest=DIR/'assets/study-data.js'
        dest.write_text('// 第8版の固定値。再生成は python tools/web_data.py\nconst study = '+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf-8',newline='\n')
if __name__=='__main__':main()
