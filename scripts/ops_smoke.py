"""Exercise operational endpoints on real HTTP. Isolated mode never uses the configured LLM."""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import sys
import tempfile
import time

import httpx

ROOT = Path(__file__).resolve().parents[1]

def check(base, key, *, exercise_chat=False):
    with httpx.Client(base_url=base, trust_env=False, timeout=20) as c:
        r = c.get("/ready")
        assert r.status_code == 200
        assert r.json() == {"status":"ready","version":(ROOT/"VERSION").read_text().strip()}
        health = c.get("/health")
        for response in (r, health):
            assert re.fullmatch("[0-9a-f]{32}", response.headers.get("X-Request-ID", ""))
        assert r.headers["X-Request-ID"] != health.headers["X-Request-ID"]
        assert c.get("/ops/metrics").status_code == 401
        assert c.get("/ops/metrics", headers={"X-Ops-Key":"invalid"}).status_code == 401
        token = None
        if exercise_chat:
            token = c.post("/api/eval/token", json={"diet":"veg","city":"Bengaluru","allergens":["peanut"],"budget":500}).json()["token"]
            headers = {"Authorization":"Bearer "+token}
            a = c.post("/api/chat",json={"message":"something nice"},headers=headers)
            assert a.status_code == 200 and '"type": "done"' in a.text
            b = c.post("/api/chat",json={"message":"another request"},headers=headers)
            assert b.status_code == 429 and b.headers.get("Retry-After")
        m = c.get("/ops/metrics", headers={"X-Ops-Key":key})
        assert m.status_code == 200 and m.headers["Cache-Control"] == "no-store"
        v = m.json()
        assert v["scope"] == "process" and "agent_modes" in v and "reported_agent_totals" in v
        assert any(row["group"] == "health" for row in v["requests"])
        assert key not in m.text and (token is None or token not in m.text)
        assert "something nice" not in m.text
        if exercise_chat:
            assert v["events"]["chat_rate_limit"] == 1
            assert v["agent_modes"]["deterministic"] == 1
        print(json.dumps({"ready":True,"authorization":True,"request_id":True,"metrics_privacy":True,"chat_load_shed":exercise_chat,"version":r.json()["version"]}))

def isolated():
    with tempfile.TemporaryDirectory(prefix="twiggy-ops-") as temp:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0)); port=sock.getsockname()[1]
        base=f"http://127.0.0.1:{port}";key=secrets.token_urlsafe(40)
        env={**os.environ,"TWIGGY_DB":str(Path(temp)/"ops.sqlite3"),"PORT":str(port),
             "MCP_INTERNAL_URL":base+"/mcp","OPS_METRICS_KEY":key,"ENABLE_EVAL_TOKEN":"true",
             "CHAT_REQUESTS_PER_MINUTE":"1","CHAT_MAX_IN_FLIGHT":"2"}
        env.pop("LLM_API_KEY",None)
        with open(Path(temp)/"server.log","w") as log:
            proc=subprocess.Popen([sys.executable,"-m","uvicorn","twiggy.main:app","--host","127.0.0.1","--port",str(port),"--no-access-log"],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
            try:
                for _ in range(100):
                    if proc.poll() is not None:break
                    try:
                        if httpx.get(base+"/health",timeout=.5,trust_env=False).status_code==200:break
                    except httpx.HTTPError:pass
                    time.sleep(.1)
                else:raise RuntimeError("Isolated server failed to start")
                if proc.poll() is not None:raise RuntimeError("Isolated server exited")
                check(base,key,exercise_chat=True)
            finally:
                proc.terminate()
                try:proc.wait(timeout=5)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base",help="Optional already deployed HTTPS service; read-only checks")
    args=parser.parse_args()
    if args.base:
        from urllib.parse import urlsplit
        parsed=urlsplit(args.base)
        if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path not in ("","/"):
            parser.error("Supply an HTTPS origin")
        key=os.getenv("OPS_METRICS_KEY","")
        if len(key)<32:parser.error("Set OPS_METRICS_KEY privately")
        check(args.base.rstrip("/"),key)
    else:isolated()
