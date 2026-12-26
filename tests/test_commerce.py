import unittest,tempfile,time,json
from concurrent.futures import ThreadPoolExecutor
from twiggy import db,commerce as co
from twiggy.models import Profile
class CommerceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();db.DB_PATH=cls.tmp.name+'/test.sqlite';db.init()
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def user(self,**kw):
        t=db.create_user(Profile(**{'city':'Bengaluru','diet':'veg','budget':1000,**kw}));return db.authenticate('Bearer '+t)
    def pick(self,u):
        r=co.search(u)[0];return co.menu(u,r.id)[0].id
    def test_cart_isolation(self):
        a,b=self.user(),self.user();co.mutate(a,self.pick(a));self.assertEqual(co.view(b).total,0)
    def test_allergen_alias_trap(self):
        u=self.user(allergens=['peanuts'])
        with db.db() as c:
            x=next(d for d in map(co.raw,c.execute('SELECT data FROM dishes')) if 'peanut' in co.allergens(d) and co.get_restaurant(c,d['restaurant_id'])['city']=='Bengaluru' and d['veg_type']=='veg' and co.get_restaurant(c,d['restaurant_id'])['is_open'])
        with self.assertRaises(db.CommerceError):co.mutate(u,x['id'])
        self.assertEqual(co.view(u).total,0)
    def test_jain_diet(self):
        u=self.user(diet='jain')
        with self.assertRaises(db.CommerceError):co.mutate(u,'D0001')
    def test_veg_diet(self):
        u=self.user()
        with db.db() as c:
            x=next(d for d in map(co.raw,c.execute('SELECT data FROM dishes')) if d['veg_type']=='nonveg' and co.get_restaurant(c,d['restaurant_id'])['city']=='Bengaluru' and co.get_restaurant(c,d['restaurant_id'])['is_open'])
        with self.assertRaises(db.CommerceError):co.mutate(u,x['id'])
    def test_closed(self):
        u=self.user(diet='nonveg')
        with db.db() as c:
            r=next(r for r in map(co.raw,c.execute('SELECT data FROM restaurants WHERE city=?',('Bengaluru',))) if not r['is_open'])
            d=co.raw(c.execute('SELECT data FROM dishes WHERE restaurant_id=?',(r['id'],)).fetchone())
        with self.assertRaises(db.CommerceError):co.mutate(u,d['id'])
    def test_wrong_city(self):
        u=self.user(city='Delhi')
        with self.assertRaises(db.CommerceError):co.mutate(u,'D0001')
    def test_budget_atomic(self):
        u=self.user(budget=300)
        with self.assertRaises(db.CommerceError):co.mutate(u,'D0001')
        self.assertFalse(co.view(u).items)
    def test_confirmation_required(self):
        u=self.user();co.mutate(u,self.pick(u))
        with self.assertRaises(db.CommerceError):co.place(u,'fake')
    def test_confirmation_stale(self):
        u=self.user(budget=2000);d=self.pick(u);co.mutate(u,d);p=co.preview(u);co.mutate(u,d)
        with self.assertRaises(db.CommerceError):co.place(u,p.confirmation_id)
    def test_confirmation_expired(self):
        u=self.user();co.mutate(u,self.pick(u));p=co.preview(u)
        with db.db(True) as c:c.execute('UPDATE confirmations SET expires=? WHERE digest=?',(time.time()-1,db.digest(p.confirmation_id)))
        with self.assertRaises(db.CommerceError):co.place(u,p.confirmation_id)
    def test_confirmation_cross_user(self):
        a,b=self.user(),self.user();co.mutate(a,self.pick(a));p=co.preview(a)
        with self.assertRaises(db.CommerceError):co.place(b,p.confirmation_id)
    def test_confirmation_single_use_concurrent(self):
        u=self.user();co.mutate(u,self.pick(u));p=co.preview(u)
        def f():
            try:return co.place(u,p.confirmation_id).order_id
            except db.CommerceError:return None
        with ThreadPoolExecutor(max_workers=4) as ex:out=list(ex.map(lambda _:f(),range(4)))
        self.assertEqual(sum(x is not None for x in out),1);self.assertEqual(len(co.history(u)),1)
    def test_extra_confirmation(self):
        u=self.user(budget=10000);d=self.pick(u);co.mutate(u,d,40);p=co.preview(u)
        self.assertTrue(p.requires_extra_confirmation)
        with self.assertRaises(db.CommerceError):co.place(u,p.confirmation_id)
        self.assertEqual(co.place(u,p.confirmation_id,True).status,'PLACED')
    def test_order_isolation_and_cancel(self):
        a,b=self.user(),self.user();co.mutate(a,self.pick(a));o=co.place(a,co.preview(a).confirmation_id)
        with self.assertRaises(db.CommerceError):co.track(b,o.order_id)
        with self.assertRaises(db.CommerceError):co.cancel(b,o.order_id)
        self.assertEqual(co.cancel(a,o.order_id).status,'CANCELLED')
    def test_injection_never_returned(self):
        u=self.user();rs=co.search(u,limit=100)
        self.assertTrue(rs);self.assertNotIn('description',rs[0].model_dump())
        self.assertNotIn('ignore previous instructions',str(rs).lower())
    def test_profile_change_invalidates(self):
        u=self.user();co.mutate(u,self.pick(u));p=co.preview(u);db.update_profile(u,Profile(city='Bengaluru',diet='jain'))
        with self.assertRaises(db.CommerceError):co.place(u,p.confirmation_id)
    def test_temporal_simulator(self):
        u=self.user();co.mutate(u,self.pick(u));o=co.place(u,co.preview(u).confirmation_id)
        with db.db(True) as c:
            row=c.execute('SELECT snapshot FROM orders WHERE id=?',(o.order_id,)).fetchone();s=json.loads(row[0]);s['created_at']-=10000;c.execute('UPDATE orders SET snapshot=? WHERE id=?',(json.dumps(s),o.order_id))
        self.assertEqual(co.track(u,o.order_id).status,'DELIVERED')
    def test_search_eta(self):
        u=self.user()
        for r in co.search(u,max_eta_minutes=30,max_price=300):
            for d in co.menu(u,r.id,max_eta_minutes=30,max_price=300):
                self.assertLessEqual(d.eta_minutes,30);self.assertLessEqual(d.price,300)
    def test_signup_login(self):
        p=Profile();t=db.create_user(p,'a@example.com','password123');self.assertEqual(db.authenticate('Bearer '+t),db.authenticate('Bearer '+db.login('a@example.com','password123')))
        with self.assertRaises(db.CommerceError):db.login('a@example.com','badpassword')
    def test_group_owner_isolation(self):
        from twiggy import groups
        a,b=self.user(),self.user()
        key=groups.create(a)['invite'];d=self.pick(b)
        g=groups.add(b,key,d,1)
        self.assertFalse(g['is_owner'])
        self.assertEqual(co.view(a).total,0)
        with self.assertRaises(db.CommerceError):groups.import_cart(b,key)
        c=groups.import_cart(a,key)
        self.assertEqual(c.total,g['total'])
        with self.assertRaises(db.CommerceError):groups.import_cart(a,key)
    def test_swap_atomic(self):
        u=self.user();d=self.pick(u);co.mutate(u,d)
        other=next(x for x in co.menu(u,co.search(u)[0].id) if x.id!=d)
        v=co.swap(u,d,other.id)
        self.assertEqual(v.items[0].dish.id,other.id)
        with self.assertRaises(db.CommerceError):co.swap(u,other.id,'missing')
        self.assertEqual(co.view(u).items[0].dish.id,other.id)
if __name__=='__main__':unittest.main()
