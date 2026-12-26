"""Run LAST against disposable server (consumes its authentication rate budget)."""
import os,httpx
base=os.getenv('BASE_URL','http://127.0.0.1:8000')
limit=int(os.getenv('AUTH_REQUESTS_PER_MINUTE','30'))
with httpx.Client(base_url=base,trust_env=False,timeout=30) as h:
    codes=[]
    for _ in range(limit+1):
        r=h.post('/api/auth/login',json={'email':'invalid-qa@example.test','password':'wrong'})
        codes.append(r.status_code)
        if r.status_code==429:
            assert r.headers['Retry-After']=='60'
            assert 'token' not in r.json()
            break
        assert r.status_code==401
    assert codes[-1]==429,codes
    print(f'PASS: rejected invalid login attempts and enforced HTTP 429 with Retry-After; {len(codes)} attempts in this check')
