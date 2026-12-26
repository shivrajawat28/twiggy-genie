import os, sqlite3, json, hashlib, secrets, time, re
from pathlib import Path
from contextlib import contextmanager
from .models import Profile
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'/'twiggy_genie_v1'
DB_PATH=os.getenv('TWIGGY_DB',str(ROOT/'storage'/'twiggy.sqlite3'))
class CommerceError(Exception):
    def __init__(self,code,message,status=400):
        super().__init__(message); self.code=code; self.status=status
@contextmanager
def db(write=False):
    Path(DB_PATH).parent.mkdir(parents=True,exist_ok=True)
    conn=sqlite3.connect(DB_PATH,timeout=15,isolation_level=None)
    conn.row_factory=sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    try:
        conn.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
        yield conn
        conn.commit()
    except BaseException:
        conn.rollback(); raise
    finally: conn.close()

def init():
    Path(DB_PATH).parent.mkdir(parents=True,exist_ok=True)
    conn=sqlite3.connect(DB_PATH)
    conn.execute('PRAGMA journal_mode=WAL')
    conn.executescript('''
    CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY,email TEXT UNIQUE,password TEXT,profile TEXT NOT NULL,version INTEGER NOT NULL DEFAULT 0);
    CREATE TABLE IF NOT EXISTS tokens(digest TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id),expires REAL NOT NULL);
    CREATE TABLE IF NOT EXISTS restaurants(id TEXT PRIMARY KEY,city TEXT NOT NULL,data TEXT NOT NULL);
    CREATE INDEX IF NOT EXISTS restaurants_city ON restaurants(city);
    CREATE TABLE IF NOT EXISTS dishes(id TEXT PRIMARY KEY,restaurant_id TEXT NOT NULL REFERENCES restaurants(id),data TEXT NOT NULL);
    CREATE INDEX IF NOT EXISTS dishes_restaurant ON dishes(restaurant_id);
    CREATE TABLE IF NOT EXISTS cart_items(user_id TEXT REFERENCES users(id),dish_id TEXT REFERENCES dishes(id),quantity INTEGER CHECK(quantity BETWEEN 1 AND 100),PRIMARY KEY(user_id,dish_id));
    CREATE TABLE IF NOT EXISTS cart_constraints(user_id TEXT PRIMARY KEY REFERENCES users(id),max_total INTEGER,extra_allergens TEXT NOT NULL DEFAULT '[]',diet TEXT);
    CREATE TABLE IF NOT EXISTS confirmations(digest TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id),version INTEGER NOT NULL,cart_hash TEXT NOT NULL,expires REAL NOT NULL,used INTEGER NOT NULL DEFAULT 0);
    CREATE INDEX IF NOT EXISTS confirmations_user ON confirmations(user_id);
    CREATE TABLE IF NOT EXISTS orders(id TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id),snapshot TEXT NOT NULL,created REAL NOT NULL,cancelled REAL);
    CREATE INDEX IF NOT EXISTS orders_user ON orders(user_id,created);
    CREATE TABLE IF NOT EXISTS group_orders(id TEXT PRIMARY KEY, invite_digest TEXT UNIQUE NOT NULL, owner_id TEXT NOT NULL REFERENCES users(id), expires REAL NOT NULL, imported INTEGER NOT NULL DEFAULT 0);
    CREATE TABLE IF NOT EXISTS group_items(group_id TEXT REFERENCES group_orders(id),member_id TEXT REFERENCES users(id),dish_id TEXT REFERENCES dishes(id),quantity INTEGER CHECK(quantity BETWEEN 1 AND 100),PRIMARY KEY(group_id,member_id,dish_id));
    CREATE TABLE IF NOT EXISTS chat_state(user_id TEXT PRIMARY KEY REFERENCES users(id),state TEXT NOT NULL);
    ''')
    # Idempotent schema upgrades from v1; serialize initializations.
    conn.execute('BEGIN IMMEDIATE')
    for table,column,ddl in [
        ('cart_constraints','max_eta_minutes','INTEGER'),
        ('confirmations','high_value_ack_at','REAL')
    ]:
        if column not in {r[1] for r in conn.execute(f'PRAGMA table_info({table})')}:
            conn.execute(f'ALTER TABLE {table} ADD COLUMN {column} {ddl}')
    for fname,table in [('restaurants','restaurants'),('dishes','dishes')]:
        values=json.loads((DATA/f'{fname}.json').read_text())
        conn.executemany(f'INSERT OR IGNORE INTO {table} VALUES(?,?,?)',[(x['id'],x['city'] if table=='restaurants' else x['restaurant_id'],json.dumps(x)) for x in values])
    conn.commit(); conn.close()
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def password_hash(p,salt=None):
    salt=salt or secrets.token_hex(16)
    return salt+':'+hashlib.scrypt(p.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()
def mint(c,user):
    token=secrets.token_urlsafe(32)
    c.execute('INSERT INTO tokens VALUES(?,?,?)',(digest(token),user,time.time()+7*86400))
    return token
def create_user(profile,email=None,password=None):
    if email:
        email=email.strip().lower()
        if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email): raise CommerceError('EMAIL_INVALID','Enter a valid email')
    u=secrets.token_hex(12)
    hashed=password_hash(password) if password else None
    try:
        with db(True) as c:
            c.execute('INSERT INTO users(id,email,password,profile) VALUES(?,?,?,?)',(u,email,hashed,profile.model_dump_json()))
            return mint(c,u)
    except sqlite3.IntegrityError: raise CommerceError('EMAIL_EXISTS','Email already exists',409)
def login(email,password):
    with db() as c:
        r=c.execute('SELECT * FROM users WHERE email=?',(email.strip().lower(),)).fetchone()
    stored=r['password'] if r else None
    candidate=password_hash(password,stored.split(':')[0] if stored else '0'*32)
    if not stored or not secrets.compare_digest(stored,candidate): raise CommerceError('INVALID_LOGIN','Invalid email or password',401)
    with db(True) as c:return mint(c,r['id'])
def logout(header):
    authenticate(header)
    with db(True) as c:c.execute('DELETE FROM tokens WHERE digest=?',(digest(header.split(None,1)[1]),))
def authenticate(header):
    if not header or len(header.split())!=2 or header.split()[0].lower()!='bearer': raise CommerceError('UNAUTHORIZED','Bearer token required',401)
    with db() as c:
        r=c.execute('SELECT user_id FROM tokens WHERE digest=? AND expires>?',(digest(header.split()[1]),time.time())).fetchone()
    if not r: raise CommerceError('UNAUTHORIZED','Invalid or expired token',401)
    return r['user_id']
def profile(c,u):
    r=c.execute('SELECT profile FROM users WHERE id=?',(u,)).fetchone()
    return Profile.model_validate_json(r['profile'])
def get_profile(u):
    with db() as c: return profile(c,u)
def update_profile(u,p):
    with db(True) as c:
        c.execute('UPDATE users SET profile=?,version=version+1 WHERE id=?',(p.model_dump_json(),u))
        # Clear pending cart to avoid stale dietary/address constraints.
        c.execute('DELETE FROM cart_items WHERE user_id=?',(u,))
        c.execute('DELETE FROM cart_constraints WHERE user_id=?',(u,))
        c.execute('DELETE FROM chat_state WHERE user_id=?',(u,))
    return p
def state(u):
    with db() as c:
        r=c.execute('SELECT state FROM chat_state WHERE user_id=?',(u,)).fetchone()
        return json.loads(r['state']) if r else {}
def save_state(u,s):
    with db(True) as c:
        c.execute('INSERT INTO chat_state VALUES(?,?) ON CONFLICT(user_id) DO UPDATE SET state=excluded.state',(u,json.dumps(s)))
