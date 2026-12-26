"""Real Chromium UI acceptance checks.
Install playwright + Chromium, or set CHROMIUM_PATH to an existing binary.
Start app with ORDER_STEP_SECONDS=3 for quick tracking, but allow time for cancel.
"""
from playwright.sync_api import sync_playwright,expect
import os,time,json
from pathlib import Path
BASE=os.getenv('BASE_URL','http://127.0.0.1:8000')
OUT=Path(os.getenv('UI_OUTPUT','/tmp/twiggy-ui'));OUT.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
    kwargs={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
    if os.getenv('CHROMIUM_PATH'):kwargs['executable_path']=os.environ['CHROMIUM_PATH']
    browser=p.chromium.launch(**kwargs)
    ctx=browser.new_context(viewport={'width':1440,'height':900})
    page=ctx.new_page(); errors=[];checks=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    def check(name,condition):
        assert condition,name
        checks.append(name);print('PASS',name,flush=True)
    def send(text):
        page.locator('#input').fill(text);page.locator('#send').click()
        page.locator('#send').wait_for(state='visible')
        expect(page.locator("#send")).to_be_enabled(timeout=60000)
    def auth_token():return page.evaluate("() => sessionStorage.getItem('twiggy_token')")
    def api(method,path,body=None):
        res=page.request.fetch(BASE+'/api'+path,method=method,headers={'Authorization':'Bearer '+auth_token()},data=body)
        assert res.ok,(path,res.status,res.text())
        return res.json()
    page.goto(BASE)
    page.locator('#account').wait_for(state='visible')
    email=f'ui-{time.time_ns()}@example.test'
    page.locator('#email').fill(email);page.locator('#password').fill('ui-test-password')
    page.locator('#allergens').fill('peanuts');page.locator('#budget').fill('1500')
    page.locator('#accountSubmit').click();page.locator('#account').wait_for(state='hidden')
    page.locator('#logoutBtn').wait_for(state='visible')
    check('signup and profile',api('GET','/profile')['allergens']==['peanut'])
    old=auth_token()
    page.locator('#logoutBtn').click();page.locator('#account').wait_for(state='visible')
    res=page.request.get(BASE+'/api/profile',headers={'Authorization':'Bearer '+old})
    check('logout revokes bearer',res.status==401)
    page.locator('#loginMode').click();page.locator('#email').fill(email);page.locator('#password').fill('ui-test-password')
    page.locator('#accountSubmit').click();page.locator('#account').wait_for(state='hidden')
    page.locator('#logoutBtn').wait_for(state='visible')
    check('login persisted profile',api('GET','/profile')['budget']==1500)
    page.screenshot(path=str(OUT/'desktop-initial.png'))
    send('something spicy vegetarian that arrives in 60 minutes')
    page.locator('#quickActions').wait_for(state='visible')
    check('preview and no premature order',page.locator('#cartCount').inner_text()=='1' and not api('GET','/orders'))
    check('visible tool trace',page.locator('.tool.done').count()>0)
    send('make it two');page.locator('#quickActions').wait_for(state='visible')
    check('multi-turn quantity',page.locator('#cartCount').inner_text()=='2')
    send('swap for something less spicy');page.locator('#quickActions').wait_for(state='visible')
    check('swap less spicy',api('GET','/cart')['items'][0]['dish']['spice_level']<=2)
    page.screenshot(path=str(OUT/'desktop-preview.png'))
    page.locator('#quickActions button').first.click()
    page.locator('#orderPanel').wait_for(state='visible',timeout=30000)
    expect(page.locator("#send")).to_be_enabled(timeout=60000)
    check('confirmed order and cart reset','TG-' in page.locator('#orderId').inner_text() and page.locator('#cartCount').inner_text()=='0')
    check('tracking events visible',page.locator('#orderStages .stage.active').count()==1)
    # Group invite on host, guest in separate context; no need for external account.
    page.locator('#groupBtn').click();page.locator('#createGroup').click();page.locator('#groupBrowse').wait_for(state='visible')
    key=page.locator('#groupKey').input_value()
    check('group invite generated',len(key)>20)
    guestctx=browser.new_context(viewport={'width':390,'height':844})
    guest=guestctx.new_page();guest.on('pageerror',lambda e:errors.append(str(e)))
    guest.goto(BASE+'/#group='+key);guest.locator('#demoBtn').click();guest.locator('#account').wait_for(state='hidden')
    guest.locator('#groupBtn').click();guest.locator('#groupBrowse').wait_for(state='visible')
    guest.locator("#groupDishes option").first.wait_for(state="attached")
    guest.locator('#groupAdd').click();expect(guest.locator("#groupContent")).to_contain_text("(you)",timeout=30000)
    check('guest cannot import',guest.locator('#groupImport').is_hidden())
    page.locator('#joinGroup').click();expect(page.locator("#groupContent")).to_contain_text("×",timeout=30000)
    page.locator('#groupImport').click()
    page.locator('#groupDialog').wait_for(state='hidden')
    page.locator('#quickActions').wait_for(state='visible')
    check('host imports and previews, not places',int(page.locator('#cartCount').inner_text())>0 and len(api('GET','/orders'))==1)
    page.set_viewport_size({'width':390,'height':844})
    page.screenshot(path=str(OUT/'mobile-preview.png'),full_page=True)
    check('mobile no horizontal overflow',page.evaluate('() => document.documentElement.scrollWidth<=window.innerWidth+1'))
    page.locator('#profileBtn').click();page.locator('#account').wait_for(state='visible')
    check('mobile profile modal visible',page.locator('#accountSubmit').is_visible())
    page.locator('#closeModal').click()
    check('voice controls available',page.locator('#micBtn').is_visible() and page.locator('#voiceBtn').is_visible())
    check('no browser JS runtime errors',not errors)
    browser.close()
    summary={'browser':'Chromium','checks':len(checks),'passed':checks,'runtime_errors':errors,'viewport_desktop':[1440,900],'viewport_mobile':[390,844],'voice_note':'Controls checked; actual microphone permissions/recognition/audio output not exercised.'}
    (OUT/'ui-results.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))
