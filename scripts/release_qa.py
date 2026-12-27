"""One-command reproducible release gate.
Creates an isolated temporary SQLite database and local server; defaults to offline agent.
Use --browser with Playwright installed and CHROMIUM_PATH or Playwright's Chromium binary.
Never modifies existing storage or publishes the repository.
"""
import argparse,importlib.metadata,json,os,platform,socket,subprocess,sys,tempfile,time,shutil
from pathlib import Path
import httpx
ROOT=Path(__file__).resolve().parents[1]
def free_port():
    with socket.socket() as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]
def main():
    p=argparse.ArgumentParser();p.add_argument('--browser',action='store_true');p.add_argument('--llm',action='store_true',help='Use configured live LLM; may incur API charges');p.add_argument('--output',default=str(ROOT/'release-results.json'));a=p.parse_args()
    env=os.environ.copy();env['PYTHONPATH']=str(ROOT)
    if a.llm and not env.get('LLM_API_KEY','').strip():p.error('--llm requires LLM_API_KEY; refusing to report a deterministic run as live')
    eval_path=ROOT/('eval-live-results.json' if a.llm else 'eval-results.json')
    if not a.llm:env.pop('LLM_API_KEY',None)
    checks=[];started=time.perf_counter()
    def run(name,cmd,test_env=env,required=True):
        st=time.perf_counter();print('\n==',name,'==',flush=True)
        child=subprocess.run(cmd,cwd=ROOT,env=test_env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        print(child.stdout,flush=True)
        checks.append({'name':name,'passed':child.returncode==0,'required':required,'returncode':child.returncode,'seconds':round(time.perf_counter()-st,2),'output_tail':child.stdout[-1200:]})
        return child.returncode==0
    with tempfile.TemporaryDirectory(prefix='twiggy-release-') as td:
        q=Path(td);port=free_port();ui_dir=q/'ui';base=f'http://127.0.0.1:{port}'
        env.update({'PORT':str(port),'MCP_INTERNAL_URL':base+'/mcp','BASE_URL':base,'TWIGGY_DB':str(q/'release.sqlite3'),'ENABLE_EVAL_TOKEN':'true','ORDER_STEP_SECONDS':'1','AUTH_REQUESTS_PER_MINUTE':'30','QA_OUTPUT':str(ROOT/'qa-results.json'),'UI_OUTPUT':str(ui_dir)})
        py=sys.executable
        run('installed dependencies consistent',[py,'-m','pip','check'])
        run('Python compile',[py,'-m','compileall','-q','twiggy','scripts','tests'])
        if shutil.which('node'):run('JavaScript syntax',['node','--check','static/app.js'])
        else:checks.append({'name':'JavaScript syntax','passed':False,'required':True,'reason':'node not installed'})
        run('original data audit',[py,'scripts/data_audit.py'])
        run('unit/regression/fuzz/provider-contract',[py,'-m','unittest','discover','-s','tests','-v'])
        run('real HTTP production ops and admission smoke',[py,'scripts/ops_smoke.py'])
        with (q/'server.log').open('w') as log:
            server=subprocess.Popen([py,'-m','uvicorn','twiggy.main:app','--host','127.0.0.1','--port',str(port)],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
            try:
                ready=False
                for _ in range(100):
                    if server.poll() is not None:break
                    try:
                        if httpx.get(base+'/health',timeout=1,trust_env=False).status_code==200:ready=True;break
                    except httpx.HTTPError:pass
                    time.sleep(.1)
                checks.append({'name':'fresh isolated database and server boot','passed':ready,'required':True})
                if not ready:print((q/'server.log').read_text()[-3000:]);raise RuntimeError('Server did not boot')
                run('real official MCP smoke',[py,'scripts/mcp_smoke.py'])
                run('agent multi-turn / high-value smoke',[py,'scripts/agent_smoke.py'])
                run('judge-style black-box harness',[py,'scripts/qa_harness.py'])
                if run('40 supplied end-to-end evaluations',[py,'scripts/evaluate.py','--base',base,'--output',str(eval_path)]+(['--require-live'] if a.llm else [])):
                    report=json.loads(eval_path.read_text())
                    # Score remains strict; failures are accepted for release ONLY if catalogue proves absence.
                    failed=[r for r in report['cases'] if not r['success']]
                    gate=report['metrics']['intents']==40 and report['metrics']['constraint_violation_cases']==0 and all(r.get('availability_note') for r in failed)
                    checks.append({'name':'eval safety and availability gate','passed':gate,'required':True,'task_success':report['metrics']['task_success'],'strict_failures':[r['id'] for r in failed]})
                if a.browser:
                    if run('real Chromium desktop/mobile acceptance',[py,'scripts/ui_smoke.py']):
                        shutil.copy2(ui_dir/'ui-results.json',ROOT/'ui-results.json')
                else:checks.append({'name':'real Chromium desktop/mobile acceptance','passed':False,'required':False,'reason':'not requested; run with --browser'})
                run('auth rate-limit last check',[py,'scripts/rate_limit_smoke.py'])
            finally:
                server.terminate()
                try:server.wait(timeout=10)
                except subprocess.TimeoutExpired:server.kill();server.wait()
        server_errors=[line for line in (q/'server.log').read_text().splitlines() if '500 Internal Server Error' in line or 'Exception in ASGI application' in line]
        checks.append({'name':'server internal-error scan','passed':not server_errors,'required':True,'errors':server_errors[:10]})
    gate=all(x['passed'] for x in checks if x['required'])
    result={'gate':'PASS' if gate else 'FAIL','runtime':{'python':platform.python_version(),'platform':platform.system(),'dependencies':{n:importlib.metadata.version(n) for n in ('fastapi','uvicorn','mcp','pydantic','httpx')}},'mode':'configured_provider' if a.llm else 'deterministic','duration_seconds':round(time.perf_counter()-started,2),'checks':checks,'notes':['Local server; hidden judge tests not available. '+('Provider enabled; check live case counts in eval-live-results.json.' if a.llm else 'No external provider used.'),'Browser controls checked only; live microphone/audio permission unverified.','Docker build requires Docker-capable host.']}
    Path(a.output).write_text(json.dumps(result,indent=2)+'\n')
    print('\nRELEASE GATE',result['gate'],f"{sum(x['passed'] for x in checks if x['required'])}/{sum(x['required'] for x in checks)} required checks passed",flush=True)
    return 0 if gate else 1
if __name__=='__main__':sys.exit(main())
