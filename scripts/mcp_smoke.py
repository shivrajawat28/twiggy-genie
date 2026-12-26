"""Live MCP client smoke and adversarial tests against a running server."""
import asyncio,os,httpx
from twiggy.client import session,decode
async def main():
 base=os.getenv('BASE_URL','http://127.0.0.1:8000')
 async with httpx.AsyncClient(base_url=base,trust_env=False) as h:
  async def token(**p):
   r=await h.post('/api/eval/token',json=p);r.raise_for_status();return r.json()['token']
  assert (await h.post('/mcp',json={})).status_code==401
  a=await token(city='Bengaluru',diet='veg',allergens=['peanuts'],budget=1000)
  b=await token(city='Bengaluru',diet='veg',budget=1000)
  async with session(a) as m:
   ts=(await m.list_tools()).tools;tools={t.name:t for t in ts}
   required={'search_restaurants','get_menu','add_to_cart','view_cart','preview_order','place_order','track_order','cancel_order'}
   assert required<=tools.keys()
   assert all(tools[n].inputSchema and tools[n].outputSchema for n in required)
   res=decode(await m.call_tool('search_restaurants',{'limit':10}));assert res and 'description' not in res[0]
   menu=decode(await m.call_tool('get_menu',{'restaurant_id':res[0]['id']}));assert menu
   d=menu[0];assert d['veg_type']=='veg' and 'peanut' not in d['allergens']
   assert (await m.call_tool('place_order',{'confirmation_id':'invented'})).isError
   c=decode(await m.call_tool('add_to_cart',{'dish_id':d['id'],'quantity':1}));assert c['total']==d['price']
   p=decode(await m.call_tool('preview_order',{}))
   async with session(b) as n:
    assert decode(await n.call_tool('view_cart',{}))['total']==0
    assert (await n.call_tool('place_order',{'confirmation_id':p['confirmation_id']})).isError
   o=decode(await m.call_tool('place_order',{'confirmation_id':p['confirmation_id']}))
   assert o['status']=='PLACED'
   assert (await m.call_tool('place_order',{'confirmation_id':p['confirmation_id']})).isError
   assert decode(await m.call_tool('track_order',{'order_id':o['order_id']}))['order_id']==o['order_id']
   assert decode(await m.call_tool('cancel_order',{'order_id':o['order_id']}))['status']=='CANCELLED'
  print('PASS: live SDK discovery/schema/auth/cart/confirmation/replay/tracking/cancellation')
if __name__=='__main__':asyncio.run(main())
