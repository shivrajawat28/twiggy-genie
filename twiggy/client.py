import os,httpx
from contextlib import asynccontextmanager
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
@asynccontextmanager
async def session(token):
    url=os.getenv('MCP_INTERNAL_URL','http://127.0.0.1:'+os.getenv('PORT','8000')+'/mcp')
    async with httpx.AsyncClient(headers={'Authorization':'Bearer '+token},timeout=20,trust_env=False) as client:
        async with streamable_http_client(url,http_client=client) as (read,write,_):
            async with ClientSession(read,write) as s:
                await s.initialize()
                yield s
def decode(res):
    if res.isError:
        raise RuntimeError(' '.join(getattr(c,'text','') for c in res.content)[:500])
    out=res.structuredContent
    if out is None:
        import json
        out=json.loads(res.content[0].text)
    if isinstance(out,dict) and set(out)=={'result'}: return out['result']
    return out
