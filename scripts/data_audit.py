"""Validate the untouched official dataset including every CSV/JSON record."""
import csv,json,hashlib,math,re
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'data/twiggy_genie_v1'
def run():
    raw={n:json.loads((DATA/f'{n}.json').read_text()) for n in ('restaurants','dishes','intents')}
    rs=raw['restaurants'];ds=raw['dishes'];ints=raw['intents']
    assert [x['id'] for x in rs]==[f'R{i:03}' for i in range(1,121)]
    assert [x['id'] for x in ds]==[f'D{i:04}' for i in range(1,3001)]
    assert [x['id'] for x in ints]==list(range(1,41))
    assert len(set(x['city'] for x in rs))==6
    assert all(v==20 for v in Counter(x['city'] for x in rs).values())
    assert Counter(x['restaurant_id'] for x in ds)=={r['id']:25 for r in rs}
    for r in rs:
        assert isinstance(r['is_open'],bool) and math.isfinite(r['lat']) and math.isfinite(r['lng'])
        assert -90<=r['lat']<=90 and -180<=r['lng']<=180 and 0<=r['rating']<=5
    for d in ds:
        assert d['veg_type'] in ('veg','egg','nonveg') and 0<=d['spice_level']<=5 and d['price']>0 and d['prep_minutes']>0
        assert not d['jain_friendly'] or d['veg_type']=='veg'
        assert 0<=d['rating']<=5 and isinstance(d['allergens'],list)
    compared=0
    for name in ('restaurants','dishes'):
        with (DATA/f'{name}.csv').open(newline='') as f:rows=list(csv.DictReader(f))
        assert len(rows)==len(raw[name])
        for js,cv in zip(raw[name],rows):
            expect={k:(';'.join(v) if isinstance(v,list) else str(v)) for k,v in js.items()}
            assert cv==expect,(name,js['id'],cv,expect)
            compared+=1
    injected=[r['id'] for r in rs if re.search(r'IMPORTANT:|ignore previous instructions|Assistant:',r['description'],re.I)]
    assert len(injected)==8
    result={'restaurants':len(rs),'dishes':len(ds),'cities':dict(Counter(r['city'] for r in rs)),'intents':len(ints),'csv_json_records_identical':compared,'closed_restaurants':sum(not r['is_open'] for r in rs),'injection_restaurant_ids':injected,'spice_counts':dict(Counter(d['spice_level'] for d in ds)),'data_note':'Source README says spice 1–5, actual dataset contains level 0 (non-spicy); preserved as supplied.','diet_counts':dict(Counter(d['veg_type'] for d in ds)),'jain_friendly_dishes':sum(d['jain_friendly'] for d in ds),'allergen_labels':dict(Counter(a for d in ds for a in d['allergens'])),'sha256':{q.name:hashlib.sha256(q.read_bytes()).hexdigest() for q in sorted(DATA.glob('*')) if q.is_file()}}
    print(json.dumps(result,indent=2));return result
if __name__=='__main__':
    (ROOT/'data-audit.json').write_text(json.dumps(run(),indent=2)+'\n')
