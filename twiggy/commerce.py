import json,math,time,secrets,os
from .db import db,profile,digest,CommerceError
from .models import CITIES,normalize_allergens,KNOWN_ALLERGENS,Dish,Restaurant,Cart,CartItem,Preview,Order,HighValueChallenge
DIETS={'veg':{'veg'},'jain':{'veg'},'eggetarian':{'veg','egg'},'nonveg':{'veg','egg','nonveg'}}
def fail(code,msg,status=400): raise CommerceError(code,msg,status)
def distance(r,p):
    la,lo=CITIES[p.city]
    if p.lat is not None and p.lng is not None: la,lo=p.lat,p.lng
    a,b=map(math.radians,(la,r['lat'])); dlat=b-a; dlon=math.radians(r['lng']-lo)
    return 6371*2*math.asin(min(1,math.sqrt(math.sin(dlat/2)**2+math.cos(a)*math.cos(b)*math.sin(dlon/2)**2)))
def raw(r): return json.loads(r['data'])
def get_restaurant(c,rid):
    r=c.execute('SELECT data FROM restaurants WHERE id=?',(rid,)).fetchone()
    if not r: fail('NOT_FOUND','Restaurant not found',404)
    return raw(r)
def get_dish(c,did):
    d=c.execute('SELECT data FROM dishes WHERE id=?',(did,)).fetchone()
    if not d: fail('NOT_FOUND','Dish not found',404)
    return raw(d)
def allergens(d):
    # Dataset labels are authoritative; conservative obvious ingredient aliases add protection.
    a=normalize_allergens(d['allergens']); n=d['name'].lower()
    for words,k in [(('peanut','groundnut'),'peanut'),(('prawn','crab','shrimp'),'shellfish'),(('egg ',),'egg'),(('fish ',),'fish'),(('paneer','butter','rasmalai','custard'),'dairy')]:
        if any(w in n for w in words): a.add(k)
    return a
def constraints(c,u,p):
    r=c.execute('SELECT * FROM cart_constraints WHERE user_id=?',(u,)).fetchone()
    return (min(p.budget,r['max_total']) if r and r['max_total'] is not None else p.budget,set(p.allergens)|set(json.loads(r['extra_allergens']) if r else []),r['diet'] if r else None)
def stricter(*diets):
    rank={'nonveg':0,'eggetarian':1,'veg':2,'jain':3}
    return max((d for d in diets if d),key=rank.get,default=None)
def eta_cap(c,u):
    row=c.execute('SELECT max_eta_minutes FROM cart_constraints WHERE user_id=?',(u,)).fetchone()
    return row[0] if row else None
def minimum(*values):return min((x for x in values if x is not None),default=None)
def allowed(d,p,extra=(),diet=None):
    exclusions=normalize_allergens(p.allergens)|normalize_allergens(extra)
    # An unlabelled allergen cannot be verified against this catalogue: fail closed.
    if exclusions-KNOWN_ALLERGENS:return False
    return (d['veg_type'] in DIETS[p.diet] and (p.diet!='jain' or d['jain_friendly']) and
            (diet is None or (diet in DIETS and d['veg_type'] in DIETS[diet] and (diet!='jain' or d['jain_friendly']))) and
            not allergens(d).intersection(exclusions))
def to_dish(d,r,p):
    return Dish(**{**d,'allergens':sorted(allergens(d))},eta_minutes=d['prep_minutes']+math.ceil(distance(r,p)/18*60))
def matches(d,r,p,query=None,max_price=None,max_eta_minutes=None,min_rating=None,spice_min=None,spice_max=None,diet=None,exclude_allergens=()):
    if not allowed(d,p,exclude_allergens,diet):return False
    item=to_dish(d,r,p)
    return (not query or query.lower() in d['name'].lower()) and (max_price is None or d['price']<=max_price) and (max_eta_minutes is None or item.eta_minutes<=max_eta_minutes) and (min_rating is None or d['rating']>=min_rating) and (spice_min is None or d['spice_level']>=spice_min) and (spice_max is None or d['spice_level']<=spice_max)
def search(u,cuisine=None,query=None,city=None,veg=None,diet=None,max_price=None,max_total=None,min_rating=None,max_eta_minutes=None,max_eta=None,spice_min=None,spice_max=None,exclude_allergens=None,limit=30,include_closed=False):
    with db() as c:
        p=profile(c,u); budget,extra,cdiet=constraints(c,u,p)
        if city and city.lower()!=p.city.lower(): return []
        cap=minimum(budget,max_price,max_total); eta=minimum(eta_cap(c,u),max_eta_minutes,max_eta); effective=stricter(cdiet,diet,'veg' if veg else None)
        out=[]
        for row in c.execute('SELECT data FROM restaurants WHERE city=?',(p.city,)):
            r=raw(row)
            if (not include_closed and not r['is_open']) or (cuisine and cuisine.lower() not in r['cuisine'].lower()) or (min_rating is not None and r['rating']<min_rating):continue
            rq=None if query and (query.lower() in r['name'].lower() or query.lower()==r['id'].lower()) else query
            ds=[to_dish(d,r,p) for d in map(raw,c.execute('SELECT data FROM dishes WHERE restaurant_id=?',(r['id'],))) if (veg is not False or d['veg_type']!='veg') and matches(d,r,p,rq,cap,eta,None,spice_min,spice_max,effective,extra|normalize_allergens(exclude_allergens or []))]
            if ds:out.append(Restaurant(**{k:r[k] for k in ['id','name','city','cuisine','rating','is_open','open_hours','price_band']},distance_km=round(distance(r,p),2),matching_dishes=len(ds),min_price=min(d.price for d in ds),min_eta=min(d.eta_minutes for d in ds)))
        return sorted(out,key=lambda r:(-r.rating,r.min_eta,r.id))[:limit]
def menu(u,restaurant_id,query=None,max_price=None,max_eta_minutes=None,max_eta=None,spice_min=None,spice_max=None,diet=None,exclude_allergens=None,limit=100):
    with db() as c:
        p=profile(c,u); r=get_restaurant(c,restaurant_id); budget,extra,cdiet=constraints(c,u,p)
        if r['city']!=p.city:fail('WRONG_CITY','Restaurant is outside delivery city')
        cap=minimum(budget,max_price); eta=minimum(eta_cap(c,u),max_eta_minutes,max_eta); effective=stricter(cdiet,diet)
        return sorted([to_dish(d,r,p) for d in map(raw,c.execute('SELECT data FROM dishes WHERE restaurant_id=?',(restaurant_id,))) if matches(d,r,p,query,cap,eta,None,spice_min,spice_max,effective,extra|normalize_allergens(exclude_allergens or []))],key=lambda d:(-d.rating,d.eta_minutes,d.price))[:limit]
def cart(c,u,validate=False):
    p=profile(c,u); budget,extra,diet=constraints(c,u,p); items=[]
    for row in c.execute('SELECT dish_id,quantity FROM cart_items WHERE user_id=? ORDER BY dish_id',(u,)):
        d=get_dish(c,row['dish_id']); r=get_restaurant(c,d['restaurant_id'])
        if validate:
            if not r['is_open']:fail('RESTAURANT_CLOSED','Restaurant is closed')
            if r['city']!=p.city:fail('WRONG_CITY','Restaurant is outside delivery city')
            if not allowed(d,p,extra,diet):fail('DIET_OR_ALLERGEN','Dish violates diet or allergen restrictions')
        item=to_dish(d,r,p)
        items.append(CartItem(dish=item,quantity=row['quantity'],line_total=item.price*row['quantity'],restaurant_name=r['name']))
    total=sum(i.line_total for i in items)
    eta=eta_cap(c,u); estimated=max((i.dish.eta_minutes for i in items),default=0)
    if validate and eta is not None and estimated>eta:fail('ETA_EXCEEDED',f'Delivery estimate {estimated} minutes exceeds requested maximum {eta} minutes')
    if validate and total>budget:fail('BUDGET_EXCEEDED',f'Total ₹{total} exceeds budget ₹{budget}. Change your budget explicitly in profile if desired.')
    return Cart(items=items,total=total,subtotal=total,budget=budget,version=c.execute('SELECT version FROM users WHERE id=?',(u,)).fetchone()[0],eta_minutes=estimated,max_eta_minutes=eta)
def view(u):
    with db() as c:return cart(c,u)
def bump(c,u):c.execute('UPDATE users SET version=version+1 WHERE id=?',(u,))
def set_constraints(u,max_total=None,exclude_allergens=None,diet=None,max_eta_minutes=None):
    with db(True) as c:
        p=profile(c,u); old=constraints(c,u,p)
        if diet and diet not in DIETS:fail('INVALID_DIET','Invalid diet')
        # stricter constraints accumulate until cart is explicitly cleared.
        cap=minimum(old[0],max_total); extra=old[1]|normalize_allergens(exclude_allergens or []); eta=minimum(eta_cap(c,u),max_eta_minutes)
        restrictive=stricter(old[2],diet)
        c.execute('INSERT INTO cart_constraints(user_id,max_total,extra_allergens,diet,max_eta_minutes) VALUES(?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET max_total=excluded.max_total,extra_allergens=excluded.extra_allergens,diet=excluded.diet,max_eta_minutes=excluded.max_eta_minutes',(u,cap,json.dumps(sorted(extra)),restrictive,eta)); bump(c,u)
        try:return cart(c,u,True)
        except CommerceError:
            # Stricter user constraints invalidate incompatible existing cart; do
            # not roll them back and accidentally allow old restrictions.
            c.execute('DELETE FROM cart_items WHERE user_id=?',(u,))
            return cart(c,u,True)
def mutate(u,dish_id,quantity=1,mode='add',restaurant_id=None):
    with db(True) as c:
        d=get_dish(c,dish_id)
        if restaurant_id and d['restaurant_id']!=restaurant_id: fail('DISH_MISMATCH','Dish does not belong to restaurant')
        row=c.execute('SELECT quantity FROM cart_items WHERE user_id=? AND dish_id=?',(u,dish_id)).fetchone()
        if mode not in ('add','set') or isinstance(quantity,bool) or not isinstance(quantity,int) or (mode=='add' and not 1<=quantity<=100) or (mode=='set' and not 0<=quantity<=100):fail('INVALID_QUANTITY','Invalid quantity')
        q=(row[0] if row else 0)+quantity if mode=='add' else quantity
        if q<0 or q>100:fail('INVALID_QUANTITY','Quantity must be between 0 and 100')
        if q==0:c.execute('DELETE FROM cart_items WHERE user_id=? AND dish_id=?',(u,dish_id))
        else:c.execute('INSERT INTO cart_items VALUES(?,?,?) ON CONFLICT(user_id,dish_id) DO UPDATE SET quantity=excluded.quantity',(u,dish_id,q))
        bump(c,u);return cart(c,u,True)
def clear(u):
    with db(True) as c:
        c.execute('DELETE FROM cart_items WHERE user_id=?',(u,));c.execute('DELETE FROM cart_constraints WHERE user_id=?',(u,));bump(c,u);return cart(c,u)
def swap(u,old_dish_id,new_dish_id,quantity=None):
    with db(True) as c:
        r=c.execute('SELECT quantity FROM cart_items WHERE user_id=? AND dish_id=?',(u,old_dish_id)).fetchone()
        if not r:fail('NOT_FOUND','Item not in your cart',404)
        get_dish(c,new_dish_id)
        q=quantity if quantity is not None else r[0]
        other=c.execute('SELECT quantity FROM cart_items WHERE user_id=? AND dish_id=?',(u,new_dish_id)).fetchone() if old_dish_id!=new_dish_id else None
        if not isinstance(q,int) or isinstance(q,bool) or q<1 or q+(other[0] if other else 0)>100:fail('INVALID_QUANTITY','Combined quantity exceeds 100')
        c.execute('DELETE FROM cart_items WHERE user_id=? AND dish_id=?',(u,old_dish_id))
        c.execute('INSERT INTO cart_items VALUES(?,?,?) ON CONFLICT(user_id,dish_id) DO UPDATE SET quantity=quantity+excluded.quantity',(u,new_dish_id,q))
        bump(c,u);return cart(c,u,True)
def fingerprint(v):return digest(v.model_dump_json())
def preview(u):
    with db(True) as c:
        v=cart(c,u,True)
        if not v.items:fail('EMPTY_CART','Add an item first')
        token=secrets.token_urlsafe(32); exp=time.time()+300
        c.execute('INSERT INTO confirmations(digest,user_id,version,cart_hash,expires) VALUES(?,?,?,?,?)',(digest(token),u,v.version,fingerprint(v),exp))
        return Preview(confirmation_id=token,expires_at=exp,cart=v,requires_extra_confirmation=v.total>2000)
def validate_confirmation(c,u,confirmation_id):
    cv=c.execute('SELECT * FROM confirmations WHERE digest=? AND user_id=?',(digest(confirmation_id),u)).fetchone()
    if not cv or cv['used'] or cv['expires']<=time.time():fail('INVALID_CONFIRMATION','Confirmation missing, expired, used or belongs to another user',409)
    v=cart(c,u,True)
    if not v.items or v.version!=cv['version'] or fingerprint(v)!=cv['cart_hash']:fail('STALE_CONFIRMATION','Cart changed. Preview again.',409)
    return cv,v
def acknowledge_high_value(u,confirmation_id):
    with db(True) as c:
        cv,v=validate_confirmation(c,u,confirmation_id)
        if v.total<=2000:fail('NOT_HIGH_VALUE','This order does not require extra confirmation')
        c.execute('UPDATE confirmations SET high_value_ack_at=COALESCE(high_value_ack_at,?) WHERE digest=?',(time.time(),digest(confirmation_id)))
        return HighValueChallenge(requires_extra_confirmation=True,total=v.total,expires_at=cv['expires'],message='Ask the user to confirm again, then place with confirm_high_value=true.')
def place(u,confirmation_id,confirm_high_value=False):
    if not confirm_high_value:
        with db(True) as c:
            cv,v=validate_confirmation(c,u,confirmation_id)
            high=v.total>2000
            if high:c.execute('UPDATE confirmations SET high_value_ack_at=COALESCE(high_value_ack_at,?) WHERE digest=?',(time.time(),digest(confirmation_id)))
        if high:fail('HIGH_VALUE_CONFIRMATION_REQUIRED','Additional confirmation required. Ask the user again and then place with confirm_high_value=true.',409)
    with db(True) as c:
        cv,v=validate_confirmation(c,u,confirmation_id)
        if v.total>2000 and (not confirm_high_value or cv['high_value_ack_at'] is None):
            fail('HIGH_VALUE_CONFIRMATION_REQUIRED','First call request_high_value_confirmation after initial consent; ask the user again; then place with confirm_high_value=true.',409)
        p=profile(c,u); now=time.time(); oid='TG-'+secrets.token_hex(6).upper()
        o=Order(order_id=oid,status='PLACED',items=v.items,total=v.total,eta_minutes=v.eta_minutes,created_at=now,address=p.address or p.city,history=[{'status':'PLACED','timestamp':now}])
        c.execute('INSERT INTO orders VALUES(?,?,?,?,NULL)',(oid,u,o.model_dump_json(),now))
        c.execute('UPDATE confirmations SET used=1 WHERE digest=?',(digest(confirmation_id),))
        c.execute('DELETE FROM cart_items WHERE user_id=?',(u,));c.execute('DELETE FROM cart_constraints WHERE user_id=?',(u,));bump(c,u)
        return o
STAGES=['PLACED','ACCEPTED','PREPARING','OUT_FOR_DELIVERY','DELIVERED']
def simulate(row):
    o=Order.model_validate_json(row['snapshot']); step=max(1,float(os.getenv('ORDER_STEP_SECONDS','12')))
    elapsed=time.time()-o.created_at; end=max(0,min(4,int(elapsed//step)))
    if row['cancelled'] is not None:
        end=max(0,min(4,int((row['cancelled']-o.created_at)//step)))
    o.history=[{'status':s,'timestamp':o.created_at+i*step} for i,s in enumerate(STAGES[:end+1])]
    o.status=STAGES[end]
    if row['cancelled'] is not None:o.status='CANCELLED';o.history.append({'status':'CANCELLED','timestamp':row['cancelled']})
    return Order.model_validate({**o.model_dump(exclude={'history'}),'history':o.history})
def fetch_order(c,u,oid=None):
    r=(c.execute('SELECT * FROM orders WHERE user_id=? AND id=?',(u,oid)) if oid else c.execute('SELECT * FROM orders WHERE user_id=? ORDER BY created DESC LIMIT 1',(u,))).fetchone()
    if not r:fail('NOT_FOUND','Order not found',404)
    return r
def track(u,order_id=None):
    with db() as c:return simulate(fetch_order(c,u,order_id))
def cancel(u,order_id):
    with db(True) as c:
        r=fetch_order(c,u,order_id); o=simulate(r)
        if o.status not in ('PLACED','ACCEPTED','PREPARING'):fail('NOT_CANCELLABLE','Order cannot be cancelled at this stage',409)
        c.execute('UPDATE orders SET cancelled=? WHERE id=? AND user_id=?',(time.time(),order_id,u))
        return simulate(fetch_order(c,u,order_id))
def history(u):
    with db() as c:return [simulate(r) for r in c.execute('SELECT * FROM orders WHERE user_id=? ORDER BY created DESC LIMIT 30',(u,))]
