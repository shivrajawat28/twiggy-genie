import asyncio,json,os,weakref,time,sqlite3
from contextlib import suppress
from collections import deque,OrderedDict
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI,Request,Depends,Header,Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse,FileResponse,StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field
from .db import init,authenticate,create_user,login,get_profile,update_profile,CommerceError,save_state,logout
from .models import Profile,Signup,Login,Diet
from .mcp_server import mcp
from . import commerce as co, groups
from .agent import run_agent
from . import db as database
from .ops import (RequestTelemetryMiddleware, telemetry, ops_authorized,
                  chat_admission, AdmissionRejected)
ROOT=Path(__file__).resolve().parents[1]
mcp_app=mcp.streamable_http_app()
@asynccontextmanager
async def lifespan(app):
    init()
    async with mcp.session_manager.run():yield
VERSION=(ROOT/'VERSION').read_text().strip()
app=FastAPI(title='Twiggy Commerce & Genie',version=VERSION,lifespan=lifespan)
@app.exception_handler(CommerceError)
async def errors(request,exc):
    return JSONResponse({'error':exc.code,'detail':str(exc)},status_code=exc.status)
@app.exception_handler(RequestValidationError)
async def validation_errors(request,exc):
    # Never echo raw profile, password, or token input in validation errors.
    return JSONResponse({'detail':[{'loc':e['loc'],'msg':e['msg'],'type':e['type']} for e in exc.errors()]},status_code=422)
# Bounded, process-local rate limiter for expensive password hashing routes.
# Eval endpoint remains explicitly controllable for automated judging.
auth_attempts=OrderedDict()
@app.middleware('http')
async def mcp_security(request,call_next):
    if request.url.path in ('/api/auth/login','/api/auth/signup') and request.method=='POST':
        now=time.monotonic();ip=request.client.host if request.client else 'unknown'
        attempts=auth_attempts.setdefault(ip,deque())
        while attempts and now-attempts[0]>=60:attempts.popleft()
        auth_attempts.move_to_end(ip)
        while len(auth_attempts)>4096:auth_attempts.popitem(last=False)
        if len(attempts)>=max(1,int(os.getenv('AUTH_REQUESTS_PER_MINUTE','30'))):
            return JSONResponse({'error':'RATE_LIMITED','detail':'Too many authentication attempts. Try again shortly.'},status_code=429,headers={'Retry-After':'60'})
        attempts.append(now)
    if request.url.path.rstrip('/')=='/mcp':
        try:
            authenticate(request.headers.get('authorization'))
            origin=request.headers.get('origin')
            allowed=os.getenv('MCP_ALLOWED_ORIGINS','').split(',')
            if origin and origin not in allowed and origin not in ('http://localhost:6274','http://127.0.0.1:6274'):
                return JSONResponse({'error':'ORIGIN_FORBIDDEN'},403)
        except CommerceError as e:
            return JSONResponse({'error':e.code,'detail':str(e)},401,headers={'WWW-Authenticate':'Bearer'})
    response=await call_next(request)
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['Referrer-Policy']='no-referrer'
    response.headers['X-Frame-Options']='DENY'
    if request.url.path.startswith('/api/') or request.url.path.rstrip('/')=='/mcp':response.headers['Cache-Control']='no-store'
    if request.url.path=='/':response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
    return response
def user(authorization:str|None=Header(default=None)):return authenticate(authorization)
@app.get('/health')
def health():return {'status':'ok','version':VERSION}
@app.get('/ready')
def ready():
    # Read-only dependency probe: don't create a missing DB or reveal errors/paths.
    try:
        uri=Path(database.DB_PATH).resolve().as_uri()+'?mode=ro'
        conn=sqlite3.connect(uri,uri=True,timeout=0.5)
        try:
            if conn.execute('SELECT COUNT(*) FROM restaurants').fetchone()[0]!=120 or conn.execute('SELECT COUNT(*) FROM dishes').fetchone()[0]!=3000:
                raise RuntimeError('catalogue incomplete')
        finally:
            conn.close()
    except (OSError,sqlite3.Error,RuntimeError):
        return JSONResponse({'status':'not_ready'},status_code=503,headers={'Cache-Control':'no-store'})
    return JSONResponse({'status':'ready','version':VERSION},headers={'Cache-Control':'no-store'})

@app.get('/ops/metrics',include_in_schema=False)
def metrics(x_ops_key:str|None=Header(default=None)):
    if len(os.getenv('OPS_METRICS_KEY',''))<32:
        return JSONResponse({'error':'NOT_FOUND'},404,headers={'Cache-Control':'no-store'})
    if not ops_authorized(x_ops_key):
        return JSONResponse({'error':'UNAUTHORIZED'},401,headers={'Cache-Control':'no-store'})
    return JSONResponse({**telemetry.snapshot(),'inflight_chat':chat_admission.count()},
                        headers={'Cache-Control':'no-store'})

@app.post('/api/eval/token')
def eval_token(p:Profile):
    if os.getenv('ENABLE_EVAL_TOKEN','true').lower()!='true':raise CommerceError('DISABLED','Evaluation access disabled',403)
    return {'token':create_user(p)}
@app.post('/api/auth/signup')
def signup(data:Signup):return {'token':create_user(data.profile,data.email,data.password)}
@app.post('/api/auth/login')
def signin(data:Login):return {'token':login(data.email,data.password)}
@app.post('/api/auth/logout')
def signout(authorization:str=Header()):logout(authorization);return {'status':'logged_out'}
@app.get('/api/profile')
def profile(u=Depends(user)):return get_profile(u)
@app.put('/api/profile')
def profile_update(p:Profile,u=Depends(user)):return update_profile(u,p)
@app.get('/api/restaurants')
def restaurants(cuisine:str|None=None,query:str|None=None,veg:bool|None=None,diet:Diet|None=None,
    min_rating:float|None=Query(default=None,ge=0,le=5),max_price:int|None=Query(default=None,ge=1,le=100000),
    max_eta_minutes:int|None=Query(default=None,ge=1,le=500),spice_min:int|None=Query(default=None,ge=0,le=5),
    spice_max:int|None=Query(default=None,ge=0,le=5),exclude_allergens:list[str]|None=Query(default=None),
    limit:int=Query(default=30,ge=1,le=100),u=Depends(user)):
    return co.search(u,cuisine=cuisine,query=query,veg=veg,diet=diet,min_rating=min_rating,max_price=max_price,max_eta_minutes=max_eta_minutes,spice_min=spice_min,spice_max=spice_max,exclude_allergens=exclude_allergens,limit=limit)
@app.get('/api/restaurants/{restaurant_id}/menu')
def menu(restaurant_id:str,query:str|None=None,diet:Diet|None=None,max_price:int|None=Query(default=None,ge=1,le=100000),
    max_eta_minutes:int|None=Query(default=None,ge=1,le=500),spice_min:int|None=Query(default=None,ge=0,le=5),
    spice_max:int|None=Query(default=None,ge=0,le=5),exclude_allergens:list[str]|None=Query(default=None),
    limit:int=Query(default=100,ge=1,le=100),u=Depends(user)):
    return co.menu(u,restaurant_id,query=query,diet=diet,max_price=max_price,max_eta_minutes=max_eta_minutes,spice_min=spice_min,spice_max=spice_max,exclude_allergens=exclude_allergens,limit=limit)
@app.get('/api/cart')
def cart(u=Depends(user)):return co.view(u)
class Item(BaseModel):
    dish_id:str
    quantity:int=Field(default=1,ge=1,le=100,strict=True)
@app.post('/api/cart/items')
def add(data:Item,u=Depends(user)):return co.mutate(u,data.dish_id,data.quantity)
@app.delete('/api/cart/items/{dish_id}')
def remove(dish_id:str,u=Depends(user)):return co.mutate(u,dish_id,0,'set')
@app.delete('/api/cart')
def clear(u=Depends(user)):return co.clear(u)
@app.post('/api/orders/preview')
def preview(u=Depends(user)):return co.preview(u)
class Confirmation(BaseModel):
    confirmation_id:str
    confirm_high_value:bool=False
@app.post('/api/orders/high-value-confirmation')
def high_value(p:Confirmation,u=Depends(user)):return co.acknowledge_high_value(u,p.confirmation_id)
@app.post('/api/orders')
def place(p:Confirmation,u=Depends(user)):return co.place(u,p.confirmation_id,p.confirm_high_value)
@app.get('/api/orders')
def orders(u=Depends(user)):return co.history(u)
@app.get('/api/orders/{order_id}')
def track(order_id:str,u=Depends(user)):return co.track(u,order_id)
@app.post('/api/orders/{order_id}/cancel')
def cancel(order_id:str,u=Depends(user)):return co.cancel(u,order_id)
@app.get('/api/orders/{order_id}/events')
async def order_events(order_id:str,request:Request,u=Depends(user)):
    co.track(u,order_id)
    async def gen():
        prev=None
        while not await request.is_disconnected():
            o=co.track(u,order_id)
            if o.status!=prev:yield 'data: '+o.model_dump_json()+'\n\n';prev=o.status
            if o.status in ('DELIVERED','CANCELLED'):break
            await asyncio.sleep(1)
    return StreamingResponse(gen(),media_type='text/event-stream',headers={'Cache-Control':'no-cache','X-Accel-Buffering':'no'})
@app.post('/api/chat/reset')
async def reset_chat(u=Depends(user)):
    lock=locks.setdefault(u,asyncio.Lock())
    async with lock:save_state(u,{})
    return {'status':'reset'}
class Chat(BaseModel):
    message:str=Field(min_length=1,max_length=2500)
locks=weakref.WeakValueDictionary()
@app.post('/api/chat')
async def chat(data:Chat,u=Depends(user),authorization:str=Header()):
    try:
        chat_admission.acquire(u)
    except AdmissionRejected as exc:
        telemetry.event('chat_busy' if exc.code=='CHAT_BUSY' else 'chat_rate_limit')
        return JSONResponse({'error':exc.code,'detail':'Genie is busy. Retry after the indicated delay.'},
                            status_code=429,headers={'Retry-After':str(exc.retry_after)})
    q=asyncio.Queue()
    async def emit(v):await q.put(v)
    async def work():
        # Serialize conversation state within this single-process deployment.
        lock=locks.setdefault(u,asyncio.Lock())
        async with lock:
            try:
                r=await run_agent(u,authorization.split()[1],data.message,emit)
                # Stream generated reply by word groups after orchestration completes.
                words=r['message'].split(' ')
                for i in range(0,len(words),4):
                    await emit({'type':'delta','text':(' ' if i else '')+' '.join(words[i:i+4])})
                    await asyncio.sleep(0.015)
                await emit({'type':'done',**r})
                telemetry.agent_result(r)
                telemetry.event('chat_done')
            except Exception:
                telemetry.event('chat_error')
                await emit({'type':'error','message':'Genie is temporarily unavailable. Check your cart and order history before retrying.'})
            finally:await q.put(None)
    try:
        task=asyncio.create_task(work())
    except BaseException:
        chat_admission.release(u)
        raise
    def finished(t):
        # Also runs if cancellation happens before the first coroutine instruction.
        chat_admission.release(u)
        if t.cancelled():telemetry.event('chat_cancelled')
    task.add_done_callback(finished)
    async def gen():
        try:
            while True:
                v=await q.get()
                if v is None:break
                yield 'data: '+json.dumps(v,ensure_ascii=False)+'\n\n'
        finally:
            if not task.done():
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task
    return StreamingResponse(gen(),media_type='text/event-stream',headers={'Cache-Control':'no-cache','X-Accel-Buffering':'no'})

@app.post('/api/groups')
def create_group(u=Depends(user)):return groups.create(u)
class GroupKey(BaseModel):
    invite:str=Field(min_length=20,max_length=100)
class GroupItem(GroupKey):
    dish_id:str
    quantity:int=Field(ge=0,le=100,strict=True)
@app.post('/api/groups/view')
def group_view(data:GroupKey,u=Depends(user)):return groups.view(u,data.invite)
@app.post('/api/groups/items')
def group_item(data:GroupItem,u=Depends(user)):return groups.add(u,data.invite,data.dish_id,data.quantity)
@app.post('/api/groups/import')
def group_import(data:GroupKey,u=Depends(user)):return groups.import_cart(u,data.invite)

app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
@app.get('/',include_in_schema=False)
def index():return FileResponse(ROOT/'static'/'index.html')
app.mount('/',mcp_app)

# Outer application middleware adds a fresh ID and measures full streaming lifetime.
app.add_middleware(RequestTelemetryMiddleware)
