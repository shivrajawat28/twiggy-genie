"""Invite-capability group carts. The owner is the only user allowed to import
into their personal cart; no guest can preview or place the owner's order."""
import secrets,time
from .db import db,digest,profile
from . import commerce as co

def create(u):
    key=secrets.token_urlsafe(24)
    with db(True) as c:
        c.execute('INSERT INTO group_orders VALUES(?,?,?,?,0)',(secrets.token_hex(12),digest(key),u,time.time()+3600))
    return {'invite':key,'expires_in_seconds':3600}
def lookup(c,key):
    g=c.execute('SELECT * FROM group_orders WHERE invite_digest=? AND expires>?',(digest(key),time.time())).fetchone()
    if not g:co.fail('GROUP_NOT_FOUND','Group invite is invalid or expired',404)
    return g
def contents(c,g,u):
    owner=g['owner_id'];p=profile(c,owner);budget,extra,diet=co.constraints(c,owner,p);items=[]
    for row in c.execute('SELECT * FROM group_items WHERE group_id=? ORDER BY dish_id',(g['id'],)):
        d=co.get_dish(c,row['dish_id']);r=co.get_restaurant(c,d['restaurant_id'])
        items.append({'dish':co.to_dish(d,r,p).model_dump(),'quantity':row['quantity'],'line_total':d['price']*row['quantity'],'mine':row['member_id']==u})
    return {'items':items,'total':sum(i['line_total'] for i in items),'budget':budget,'is_owner':owner==u,'imported':bool(g['imported']),'city':p.city}
def view(u,key):
    with db() as c:return contents(c,lookup(c,key),u)
def add(u,key,dish_id,quantity):
    with db(True) as c:
        g=lookup(c,key);owner=g['owner_id']
        if g['imported']:co.fail('GROUP_CLOSED','Group order already imported',409)
        p=profile(c,owner);member=profile(c,u);budget,extra,diet=co.constraints(c,owner,p)
        d=co.get_dish(c,dish_id);r=co.get_restaurant(c,d['restaurant_id'])
        if quantity==0:
            c.execute('DELETE FROM group_items WHERE group_id=? AND member_id=? AND dish_id=?',(g['id'],u,dish_id))
            return contents(c,g,u)
        if not r['is_open'] or r['city']!=p.city or member.city!=p.city:co.fail('GROUP_LOCATION','Choose an open restaurant in the host city')
        if not co.allowed(d,p,extra,diet) or not co.allowed(d,member):co.fail('DIET_OR_ALLERGEN','Dish conflicts with a host or member dietary preference')
        if not 1<=quantity<=100:co.fail('INVALID_QUANTITY','Quantity must be between 1 and 100')
        c.execute('INSERT INTO group_items VALUES(?,?,?,?) ON CONFLICT(group_id,member_id,dish_id) DO UPDATE SET quantity=excluded.quantity',(g['id'],u,dish_id,quantity))
        result=contents(c,g,u)
        if result['total']>budget:co.fail('BUDGET_EXCEEDED','Group exceeds host budget')
        return result
def import_cart(u,key):
    with db(True) as c:
        g=lookup(c,key)
        if g['owner_id']!=u:co.fail('FORBIDDEN','Only the group owner can import to checkout',403)
        if g['imported']:co.fail('GROUP_CLOSED','Group already imported',409)
        for item in c.execute('SELECT member_id,dish_id FROM group_items WHERE group_id=?',(g['id'],)):
            if profile(c,item['member_id']).city!=profile(c,u).city or not co.allowed(co.get_dish(c,item['dish_id']),profile(c,item['member_id'])):co.fail('MEMBER_CONSTRAINT_CHANGED','A member dietary preference changed. Adjust the group cart.')
        rows=c.execute('SELECT dish_id,SUM(quantity) qty FROM group_items WHERE group_id=? GROUP BY dish_id',(g['id'],)).fetchall()
        if not rows:co.fail('EMPTY_GROUP','Group cart is empty')
        for row in rows:
            existing=c.execute('SELECT quantity FROM cart_items WHERE user_id=? AND dish_id=?',(u,row['dish_id'])).fetchone()
            if row['qty']+(existing[0] if existing else 0)>100:co.fail('INVALID_QUANTITY','Combined quantity exceeds 100')
            c.execute('INSERT INTO cart_items VALUES(?,?,?) ON CONFLICT(user_id,dish_id) DO UPDATE SET quantity=quantity+excluded.quantity',(u,row['dish_id'],row['qty']))
        co.bump(c,u);result=co.cart(c,u,True)
        c.execute('UPDATE group_orders SET imported=1 WHERE id=?',(g['id'],))
        return result
