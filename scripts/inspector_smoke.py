"""External MCP Inspector CLI conformance and read-only load check.
Install official @modelcontextprotocol/inspector; set INSPECTOR_BIN to its executable.
Uses fresh evaluation token. Never writes tokens to report or logs.
"""
import json,os,subprocess,shutil,time
from pathlib import Path
import httpx
ROOT=Path(__file__).resolve().parents[1]
base=os.getenv('BASE_URL','http://127.0.0.1:8000')
cli=os.getenv('INSPECTOR_BIN') or shutil.which('mcp-inspector')
if not cli:raise SystemExit('Install @modelcontextprotocol/inspector and set INSPECTOR_BIN')
r=httpx.post(base+'/api/eval/token',json={'diet':'veg','allergens':['peanut'],'city':'Bengaluru','budget':500},trust_env=False);r.raise_for_status();token=r.json()['token']
checks=[]
def invoke(method,extra=None):
    result=subprocess.run([cli,'--cli',base+'/mcp','--transport','http','--method',method,*(extra or []),'--header','Authorization: Bearer '+token],capture_output=True,text=True,timeout=90)
    if result.returncode:raise RuntimeError((result.stderr or result.stdout).replace(token,'[redacted]')[-1500:])
    return json.loads(result.stdout)
def call(name,**args):
    cmd=['--tool-name',name]
    if args:cmd+=['--tool-arg',*[f'{k}={v if isinstance(v,str) else json.dumps(v)}' for k,v in args.items()]]
    out=invoke('tools/call',cmd)
    assert not out.get('isError'),name
    val=out.get('structuredContent')
    if isinstance(val,dict) and set(val)=={'result'}:val=val['result']
    if val is None:val=json.loads(out['content'][0]['text'])
    checks.append(name);return val
tools=invoke('tools/list',['--strict'])
required={'search_restaurants','get_menu','add_to_cart','view_cart','preview_order','place_order','track_order','cancel_order'}
assert required<={t['name'] for t in tools['tools']}
checks.append('tools/list strict')
rs=call('search_restaurants',limit=5,max_price=500);assert rs
ds=call('get_menu',restaurant_id='R001');assert ds
d=next(d for d in ds if d['id']=='D0001')
c=call('add_to_cart',dish_id=d['id'],quantity=1);assert c['total']==d['price']
assert call('view_cart')['items']==c['items']
pv=call('preview_order')
order=call('place_order',confirmation_id=pv['confirmation_id'])
assert order['total']==c['total'] and order['status']=='PLACED'
assert call('track_order',order_id=order['order_id'])['order_id']==order['order_id']
assert call('cancel_order',order_id=order['order_id'])['status']=='CANCELLED'
load=invoke('tools/call',['--tool-name','search_restaurants','--tool-arg','limit=5','--load','--load-requests','60','--load-concurrency','8','--load-connections','8'])
version=subprocess.run([cli,'--version'],capture_output=True,text=True,check=True).stdout.strip()
report={'inspector_version':version,'strict_schema_check':'passed','tools_discovered':len(tools['tools']),'checks':checks,'read_only_load':load}
print(json.dumps(report,indent=2))
(ROOT/'inspector-results.json').write_text(json.dumps(report,indent=2)+'\n')
