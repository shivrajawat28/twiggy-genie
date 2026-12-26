"""Regression, invariant fuzzing and offline LLM provider-response tests."""
import asyncio,json,os,random,tempfile,time,unittest
from unittest.mock import patch
from types import SimpleNamespace
import httpx
from twiggy import db,commerce as co,agent
from twiggy.models import Profile,normalize_allergens
from scripts.qa_harness import DS,R,oracle
class ReleaseInvariants(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=db.DB_PATH;cls.tmp=tempfile.TemporaryDirectory();db.DB_PATH=cls.tmp.name+'/release.sqlite3';db.init()
    @classmethod
    def tearDownClass(cls):db.DB_PATH=cls.old;cls.tmp.cleanup()
    def user(self,**kwargs):
        p=Profile(**{'city':'Bengaluru','diet':'veg','budget':1000,**kwargs});t=db.create_user(p)
        return db.authenticate('Bearer '+t),p
    def choose(self,u,predicate=lambda d:True):
        return next(d for r in co.search(u,limit=100) for d in co.menu(u,r.id) if predicate(d))
    def assert_cart(self,u,p):
        c=co.view(u)
        self.assertEqual(c.total,sum(i.quantity*i.dish.price for i in c.items));self.assertLessEqual(c.total,p.budget)
        self.assertEqual(c.eta_minutes,max((i.dish.eta_minutes for i in c.items),default=0))
        for i in c.items:self.assertTrue(oracle(next(x for x in DS if x['id']==i.dish.id),p.model_dump()))
        return c
    def test_restart_seed_idempotent(self):
        u,p=self.user();d=self.choose(u);c=co.mutate(u,d.id);db.init();db.init()
        self.assertEqual(co.view(u).model_dump(),c.model_dump())
        with db.db() as conn:
            self.assertEqual(conn.execute('SELECT count(*) FROM dishes').fetchone()[0],3000)
            self.assertEqual(conn.execute('SELECT count(*) FROM restaurants').fetchone()[0],120)
    def test_expired_auth(self):
        token=db.create_user(Profile())
        with db.db(True) as c:c.execute('UPDATE tokens SET expires=? WHERE digest=?',(time.time()-1,db.digest(token)))
        with self.assertRaises(db.CommerceError):db.authenticate('Bearer '+token)
    def test_high_value_direct_flag_rejected(self):
        u,p=self.user(budget=30000);d=self.choose(u,lambda d:d.price>=100);co.mutate(u,d.id,30)
        pv=co.preview(u)
        with self.assertRaises(db.CommerceError):co.place(u,pv.confirmation_id,True)
        self.assertEqual(co.history(u),[])
        co.acknowledge_high_value(u,pv.confirmation_id)
        self.assertEqual(co.place(u,pv.confirmation_id,True).status,'PLACED')
    def test_high_value_ack_stale(self):
        u,p=self.user(budget=30000);d=self.choose(u,lambda d:d.price>=100)
        co.mutate(u,d.id,30);pv=co.preview(u);co.acknowledge_high_value(u,pv.confirmation_id)
        co.mutate(u,d.id,29,'set')
        with self.assertRaises(db.CommerceError):co.place(u,pv.confirmation_id,True)
    def test_tightening_incompatible_cart(self):
        u,p=self.user(diet='nonveg');d=self.choose(u,lambda d:'dairy' in d.allergens)
        co.mutate(u,d.id);pv=co.preview(u)
        self.assertEqual(co.set_constraints(u,exclude_allergens=['milk']).items,[])
        with self.assertRaises(db.CommerceError):co.mutate(u,d.id)
        with self.assertRaises(db.CommerceError):co.place(u,pv.confirmation_id)
    def test_requested_diet_cannot_be_relaxed(self):
        u,p=self.user(diet='nonveg');co.set_constraints(u,diet='jain')
        for r in co.search(u,diet='nonveg',limit=100):
            self.assertTrue(all(x.jain_friendly for x in co.menu(u,r.id,diet='nonveg')))
    def test_allergen_normalizer(self):
        self.assertEqual(normalize_allergens([' PEANUTS ','ground nuts','tree-nuts','milk','eggs','soya','nuts']),{'peanut','tree_nut','dairy','egg','soy'})
    def test_unsupported_allergen_fail_closed(self):
        u,p=self.user(allergens=['sesame']);self.assertEqual(co.search(u),[])
        with self.assertRaises(db.CommerceError):co.mutate(u,'D0001')
    def test_swap_same_item_bounds(self):
        u,p=self.user(budget=100000);d=self.choose(u)
        co.mutate(u,d.id,100)
        self.assertEqual(co.swap(u,d.id,d.id,100).items[0].quantity,100)
        with self.assertRaises(db.CommerceError):co.swap(u,d.id,d.id,101)
    def test_seeded_randomized_transaction_invariants(self):
        rng=random.Random(20261225)
        for diet in ('veg','jain','eggetarian','nonveg'):
            u,p=self.user(diet=diet,allergens=['peanut'],budget=1000)
            for _ in range(60):
                before=co.view(u);op=rng.choice(('add','set','clear','preview'))
                d=rng.choice(DS);q=rng.choice([-1,0,1,2,3,100,101])
                try:
                    if op=='add':co.mutate(u,d['id'],q)
                    elif op=='set':co.mutate(u,d['id'],q,'set')
                    elif op=='clear':co.clear(u)
                    else:
                        pv=co.preview(u)
                        if rng.randrange(4)==0:
                            o=co.place(u,pv.confirmation_id);self.assertEqual(o.total,pv.cart.total)
                except db.CommerceError:
                    self.assertEqual(co.view(u).model_dump(),before.model_dump())
                self.assert_cart(u,p)
class ModelContractTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        agent._provider_attempts.clear()
        agent._provider_blocked_until=0.0
    async def asyncTearDown(self):
        agent._provider_attempts.clear()
        agent._provider_blocked_until=0.0
    async def extract(self,content,utterance='order spicy vegetarian under 300',http_error=False):
        fake=httpx.AsyncClient(transport=httpx.MockTransport(lambda req:httpx.Response(503 if http_error else 200,json={'choices':[{'message':{'tool_calls':[{'function':{'name':agent.INTENT_TOOL,'arguments':json.dumps(content)}}]}}],'usage':{'prompt_tokens':10,'completion_tokens':5}},request=req)))
        env={'LLM_API_KEY':'not-a-real-key','LLM_MODEL':'mock','LLM_BASE_URL':'https://mock.example/v1','LLM_INPUT_USD_PER_MILLION':'1','LLM_OUTPUT_USD_PER_MILLION':'2'}
        with patch.dict(os.environ,env),patch.object(agent.httpx,'AsyncClient',return_value=fake):
            return await agent.interpret(utterance,{})
    async def test_explicit_constraints_override_model(self):
        plan,meta=await self.extract({'action':'search','diet':'nonveg','max_total':9999,'spice_min':0})
        self.assertEqual(plan['diet'],'veg');self.assertEqual(plan['max_total'],300);self.assertEqual(plan['spice_min'],4)
        self.assertEqual(meta['mode'],'llm');self.assertAlmostEqual(meta['cost_usd'],.00002)
    async def test_malformed_schema_falls_back(self):
        plan,meta=await self.extract({'action':'search','max_total':'9999','quantity':1000})
        self.assertEqual(meta['mode'],'deterministic_fallback');self.assertEqual(plan['max_total'],300)
    async def test_invented_placement_action_rejected(self):
        plan,meta=await self.extract({'action':'place_order','confirmation_id':'forged'})
        self.assertEqual(meta['mode'],'deterministic_fallback');self.assertNotEqual(plan['action'],'place_order')
    async def test_provider_failure_falls_back(self):
        plan,meta=await self.extract({},http_error=True)
        self.assertEqual(meta['mode'],'deterministic_fallback');self.assertEqual(meta['provider_error'],'http_503');self.assertEqual(plan['diet'],'veg')
    async def test_model_cannot_drop_and_can_add_allergens(self):
        plan,meta=await self.extract({'action':'search','exclude_allergens':['dairy']},utterance='order veg no peanuts')
        self.assertEqual(set(plan['exclude_allergens']),{'peanut','dairy'})
        self.assertEqual(meta['mode'],'llm')
    async def test_ambiguous_model_cannot_cancel(self):
        plan,meta=await self.extract({'action':'cancel'},utterance='something nice')
        self.assertEqual(plan['action'],'clarify')
    async def test_generic_meal_is_not_a_dish_name(self):
        for msg,query in (('get me a light Jain lunch','light Jain lunch'),
                          ('a vegetarian dinner without dairy under 350','vegetarian dinner'),
                          ('a dessert under 150','dessert')):
            with self.subTest(msg=msg):
                plan,meta=await self.extract({'action':'search','query':query,'cuisine':'Indian'},utterance=msg)
                self.assertNotIn('query',plan)
                self.assertNotEqual(plan.get('cuisine'),'Indian')
                self.assertEqual(meta['mode'],'llm')
    async def test_invented_dish_and_restaurant_are_not_search_filters(self):
        plan,_=await self.extract({'action':'search','query':'chicken roll','restaurant':'Fake Cafe','cuisine':'Chinese'},utterance='order vegetarian under 300')
        self.assertNotIn('query',plan);self.assertNotIn('restaurant',plan);self.assertNotIn('cuisine',plan)
        self.assertEqual(plan['diet'],'veg')
    async def test_unlisted_but_explicit_dish_remains_searchable(self):
        plan,_=await self.extract({'action':'search','query':'poha'},utterance='order poha under 300')
        self.assertEqual(plan['query'],'poha')
    async def test_model_cannot_turn_vague_request_into_unfiltered_search(self):
        plan,_=await self.extract({'action':'search','query':'something nice'},utterance='something nice')
        self.assertEqual(plan['action'],'clarify')
    async def test_transient_timeout_retried_with_minimal_thinking(self):
        requests=[]
        def response(req):
            requests.append(json.loads(req.content))
            if len(requests)==1:raise httpx.ReadTimeout('test timeout',request=req)
            return httpx.Response(200,json={'choices':[{'message':{'tool_calls':[{'function':{'name':agent.INTENT_TOOL,'arguments':'{"action":"search","diet":"veg"}'}}]}}],'usage':{'prompt_tokens':10,'completion_tokens':5}},request=req)
        fake=httpx.AsyncClient(transport=httpx.MockTransport(response))
        with patch.dict(os.environ,{'LLM_API_KEY':'mock','LLM_MODEL':'gemini-3.1-flash-lite'}),patch.object(agent.httpx,'AsyncClient',return_value=fake):
            agent._provider_attempts.clear()
            plan,meta=await agent.interpret('order vegetarian',{})
        self.assertEqual(len(requests),2);self.assertEqual(requests[0]['reasoning_effort'],'minimal')
        self.assertEqual(plan['diet'],'veg');self.assertEqual(meta['mode'],'llm')
        self.assertEqual(meta['provider_retries'],['timeout']);self.assertEqual(meta['provider_attempts'],2)
    async def test_rate_limit_short_retry_returns_actual_model(self):
        attempts=[]
        def response(req):
            attempts.append(req)
            if len(attempts)==1:return httpx.Response(429,headers={'Retry-After':'0'},json={'error':{'message':'quota'}},request=req)
            return httpx.Response(200,json={'choices':[{'message':{'tool_calls':[{'function':{'name':agent.INTENT_TOOL,'arguments':'{"action":"search","diet":"jain"}'}}]}}]},request=req)
        fake=httpx.AsyncClient(transport=httpx.MockTransport(response))
        with patch.dict(os.environ,{'LLM_API_KEY':'mock','LLM_MODEL':'mock'}),patch.object(agent.httpx,'AsyncClient',return_value=fake):
            plan,meta=await agent.interpret('Jain food without peanuts',{})
        self.assertEqual(len(attempts),2);self.assertEqual(meta['mode'],'llm')
        self.assertEqual(meta['provider_retries'],['http_429']);self.assertEqual(meta['provider_attempts'],2)
        self.assertEqual(plan['diet'],'jain');self.assertIn('peanut',plan['exclude_allergens'])
    async def test_long_rate_limit_opens_cooldown_without_retry(self):
        requests=[]
        def response(req):
            requests.append(req)
            return httpx.Response(429,headers={'Retry-After':'60'},request=req)
        # Two separate clients, same process-local protection.
        with patch.dict(os.environ,{'LLM_API_KEY':'mock','LLM_MODEL':'mock'}):
            for reason in ('http_429','provider_cooldown'):
                fake=httpx.AsyncClient(transport=httpx.MockTransport(response))
                with patch.object(agent.httpx,'AsyncClient',return_value=fake):
                    plan,meta=await agent.interpret('vegetarian food no peanuts',{})
                self.assertEqual(meta['mode'],'deterministic_fallback');self.assertEqual(meta['provider_error'],reason)
                self.assertEqual(plan['diet'],'veg');self.assertIn('peanut',plan['exclude_allergens'])
        self.assertEqual(len(requests),1)
    async def test_auth_failure_never_retried(self):
        calls=[]
        def response(req):
            calls.append(req);return httpx.Response(401,request=req)
        fake=httpx.AsyncClient(transport=httpx.MockTransport(response))
        with patch.dict(os.environ,{'LLM_API_KEY':'mock'}),patch.object(agent.httpx,'AsyncClient',return_value=fake):
            _,meta=await agent.interpret('vegetarian food',{})
        self.assertEqual(len(calls),1);self.assertEqual(meta['provider_error'],'http_401')
    def test_retry_delay_structured_google_info(self):
        r=httpx.Response(429,json={'error':{'details':[{'retryDelay':'12.5s'}]}})
        self.assertEqual(agent.retry_delay(r),12.5)
        self.assertEqual(agent.retry_delay(httpx.Response(429,headers={'Retry-After':'bogus'})),6)
    async def test_swap_target_and_ambiguous_confirmation(self):
        p=agent.parse('swap paneer for masala dosa')
        self.assertEqual(p['action'],'swap');self.assertEqual(p['query'],'masala dosa')
        self.assertNotIn(agent.precise_consent('yes?'),agent.YES)
        self.assertNotIn(agent.precise_consent('yes but do not order'),agent.YES)
class EvalGateTests(unittest.TestCase):
    def test_gate_does_not_hide_failures_or_fallback(self):
        from scripts.evaluate import gate_errors
        cases=[{'success':True,'mode':'llm','violations':[]},{'success':False,'mode':'llm','violations':[],'availability_note':'No open matching restaurant'}]
        report={'cases':cases,'metrics':{'intents':2,'live_llm_cases':2,'constraint_violation_cases':0}}
        self.assertEqual(gate_errors(report,2,True),[])
        cases[1]['availability_note']=None
        self.assertIn('unexpected_task_failure',gate_errors(report,2,True))
        cases[1]['availability_note']='No open matching restaurant';cases[0]['mode']='deterministic_fallback'
        self.assertIn('provider_not_live',gate_errors(report,2,True))
        cases[1]['violations']=['allergen']
        self.assertIn('constraint_violation',gate_errors(report,2,True))
if __name__=='__main__':unittest.main()
