"""第8版の配布ファイル、内部リンク、時系列と費用を点検。Python標準ライブラリのみ。"""
import csv,io,json,zipfile,subprocess,sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse,unquote
ROOT=Path(__file__).resolve().parents[1]
docs=ROOT/'docs'
class Items(HTMLParser):
    def __init__(self):
        super().__init__();self.ids=set();self.refs=[]
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if 'id' in d:
            assert d['id'] not in self.ids,d['id']
            self.ids.add(d['id'])
        for k in ('href','src','action'):
            if k in d:self.refs.append((tag,d[k]))
def verify():
    pages={}
    for p in docs.glob('*.html'):
        page=Items();page.feed(p.read_text(encoding='utf-8'));pages[p]=page
    for p,page in pages.items():
        for tag,l in page.refs:
            link=urlparse(l)
            if link.scheme or link.netloc:
                assert tag=='a' and link.scheme in ('http','https'),l
                continue
            dest=p.parent/unquote(link.path) if link.path else p
            assert dest.is_file() and dest.resolve().is_relative_to(docs.resolve()),(p,l)
            if link.fragment and dest in pages:assert link.fragment in pages[dest].ids,(p,l)
    data=(docs/'assets/study-data.js').read_bytes()
    subprocess.run([sys.executable,str(ROOT/'tools/web_data.py')],check=True)
    assert data==(docs/'assets/study-data.js').read_bytes()
    model=json.loads(data.decode().split('const study = ',1)[1].strip().rstrip(';'))
    for z,expected,delay30 in [('E',8252.5,-1397.2),('W',3719.7,570.8)]:
        area=model[z];r=area['base']
        assert round(r['save']/10000,1)==expected
        assert round((r['save']-30*area['delay_cost_per_min'])/10000,1)==delay30
        assert round(max(area['up']+area['down']))==round(r['max_q'])
    assert len(model['ics'])==20
    assert sum(x['points'] for x in model['ics'])==26
    with zipfile.ZipFile(docs/'files/recalculation.zip') as z:
        assert z.testzip() is None
        for p in (ROOT/'model/chuo').rglob('*'):
            if p.is_file() and p.suffix in ('.py','.csv','.md','.html') and 'results' not in p.parts:
                assert p.read_bytes()==z.read('中央道の大雪時規制/'+p.relative_to(ROOT/'model').as_posix()),p
        for p in (ROOT/'report').glob('*.md'):
            assert p.read_bytes()==z.read('中央道の大雪時規制/'+p.name)
        assert len(list(csv.DictReader(io.StringIO(z.read('中央道の大雪時規制/chuo/data/references.csv').decode('utf-8-sig')))))==68
    print('OK | 3 pages, local links, 2 sections, 20 entrances, 68 references, model and archive')
if __name__=='__main__':verify()
