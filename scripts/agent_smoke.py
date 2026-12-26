"""Multi-turn and high-value path using real HTTP chat endpoint."""
import asyncio,os,httpx
from scripts.evaluate import chat
async def main():
 async with httpx.AsyncClient(base_url=os.getenv('BASE_URL','http://127.0.0.1:8000'),trust_env=False,timeout=60) as h:
  async def token(budget):
   return (await h.post('/api/eval/token',json={'city':'Bengaluru','diet':'veg','allergens':['peanut'],'budget':budget})).json()['token']
  t=await token(1500)
  r=await chat(h,t,'something spicy vegetarian');assert r['action']=='preview',r
  original=r['preview']['cart']['items'][0]['dish']['id']
  r=await chat(h,t,'make it two');assert r['action']=='preview' and r['preview']['cart']['items'][0]['quantity']==2,r
  r=await chat(h,t,'swap for something less spicy');assert r['action']=='preview' and r['preview']['cart']['items'][0]['dish']['id']!=original and r['preview']['cart']['items'][0]['dish']['spice_level']<=2,r
  r=await chat(h,t,'yes');assert r['action']=='placed',r
  t=await token(30000)
  r=await chat(h,t,'order 40 veg dishes');assert r['action']=='preview' and r['preview']['cart']['total']>2000,r
  r=await chat(h,t,'yes');assert r['action']=='high_value_confirmation',r
  assert not (await h.get('/api/orders',headers={'Authorization':'Bearer '+t})).json()
  r=await chat(h,t,'yes');assert r['action']=='placed',r
  print('PASS: multi-turn quantity, swap, exact preview, consent and two-step high-value checkout')
if __name__=='__main__':asyncio.run(main())
