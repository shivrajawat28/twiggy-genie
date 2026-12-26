"""Create an isolated preview, then verify natural expiry over real HTTPS/MCP.

The private runner state must never be committed or uploaded as an artifact.
Use the two phases around the rest of hosted QA so no artificial time travel
or database mutation is necessary.
"""
import argparse,asyncio,json,os,time
from pathlib import Path
import httpx
from twiggy.client import session,decode

async def main(args):
    state=Path(args.state)
    if args.phase=='start':
        if state.exists():raise RuntimeError('Use a new private runner-state path')
        async with httpx.AsyncClient(base_url=os.environ['BASE_URL'],timeout=60,trust_env=False) as h:
            r=await h.post('/api/eval/token',json={'city':'Bengaluru','diet':'veg','allergens':['peanut'],'budget':500})
            r.raise_for_status();token=r.json()['token']
        async with session(token) as m:
            rs=decode(await m.call_tool('search_restaurants',{'limit':1}))
            dishes=decode(await m.call_tool('get_menu',{'restaurant_id':rs[0]['id']}))
            decode(await m.call_tool('add_to_cart',{'dish_id':dishes[0]['id']}))
            preview=decode(await m.call_tool('preview_order'))
        remain=preview['expires_at']-time.time()
        assert 0<remain<=310,'Unexpected confirmation TTL'
        with os.fdopen(os.open(state,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w') as f:
            json.dump({'token':token,'confirmation_id':preview['confirmation_id'],'expires_at':preview['expires_at']},f)
        print('PASS: private synthetic preview created; expiry will be checked later')
    else:
        try:
            p=json.loads(state.read_text())
            wait=p['expires_at']+1-time.time()
            if wait>310:raise RuntimeError('Unexpected expiration timestamp')
            if wait>0:await asyncio.sleep(wait)
            async with session(p['token']) as m:
                r=await m.call_tool('place_order',{'confirmation_id':p['confirmation_id']})
                assert r.isError,'Expired preview unexpectedly accepted'
                cart=decode(await m.call_tool('view_cart'))
                assert cart['items'],'Expired checkout unexpectedly altered the cart'
                fresh=decode(await m.call_tool('preview_order'))
                assert fresh['confirmation_id']!=p['confirmation_id']
                placed=decode(await m.call_tool('place_order',{'confirmation_id':fresh['confirmation_id']}))
                assert placed['total']==cart['total']
            async with httpx.AsyncClient(base_url=os.environ['BASE_URL'],timeout=60,trust_env=False) as h:
                r=await h.get('/api/orders',headers={'Authorization':'Bearer '+p['token']})
                r.raise_for_status();assert len(r.json())==1,'Expected exactly one order from fresh confirmation'
            report={'expired_confirmation_rejected':True,'cart_preserved':True,'fresh_confirmation_succeeded':True,'exactly_one_order':True,'natural_expiry':True}
            Path(args.output).write_text(json.dumps(report,indent=2)+'\n')
            print('PASS: natural confirmation expiry, cart preserved, fresh preview redeemed exactly once')
        finally:
            state.unlink(missing_ok=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('phase',choices=('start','verify'));p.add_argument('--state',required=True);p.add_argument('--output',default='hosted-expiry-results.json')
    asyncio.run(main(p.parse_args()))
