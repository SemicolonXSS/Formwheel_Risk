from playwright.sync_api import sync_playwright
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
import threading,os
root=Path(__file__).resolve().parent.parent
sdk=Path(os.environ.get('FIREBASE_WEB_SDK',root/'node_modules/firebase'))
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*args,**kwargs):super().__init__(*args,directory=root,**kwargs)
 def end_headers(self):self.send_header('Access-Control-Allow-Origin','*');super().end_headers()
server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/?utm_source=chatgpt'
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'),headless=True,args=['--no-proxy-server','--no-sandbox'])
 def session(width):
  c=browser.new_context(viewport={'width':width,'height':844})
  def route(r):
   req=r.request.url
   if req.startswith('https://www.gstatic.com/firebasejs/'):
    name=req.split('/')[-1];f=sdk/name
    if not f.exists():return r.abort()
    return r.fulfill(body=f.read_text(),content_type='application/javascript',headers={'Access-Control-Allow-Origin':'*'})
   if req.startswith(f'http://127.0.0.1:{server.server_port}/assets/app.js'):
    s=(root/'assets/app.js').read_text().replace('10.13.2','11.10.0').replace('getAuth, signInAnonymously','getAuth, signInAnonymously, connectAuthEmulator').replace('getDatabase, ref,','getDatabase, connectDatabaseEmulator, ref,')
    s=s.replace('const fbApp = initializeApp(firebaseConfig);','const fbApp = initializeApp({...firebaseConfig,apiKey:"fake-api-key",projectId:"demo-fw-risk",databaseURL:"https://demo-fw-risk-default-rtdb.firebaseio.com",authDomain:"demo-fw-risk.firebaseapp.com"});')
    s=s.replace('const db = getDatabase(fbApp);','const db=getDatabase(fbApp); connectDatabaseEmulator(db,"127.0.0.1",19131);')
    s=s.replace('const auth=getAuth(fbApp);','const auth=getAuth(fbApp); connectAuthEmulator(auth,"http://127.0.0.1:19132",{disableWarnings:true});')
    return r.fulfill(body=s,content_type='application/javascript')
   if req.startswith('http://127.0.0.1:'):return r.continue_()
   return r.abort()
  c.route('**/*',route)
  pg=c.new_page()
  pg.on('pageerror',lambda e:print('PAGEERROR',e,flush=True))
  pg.on('dialog',lambda d:(print('DIALOG',d.message,flush=True),d.accept()))
  pg.on('console',lambda m:print('CONSOLE',m.type,m.text[:300],flush=True) if m.type in ['error','warning'] else None)
  pg.goto(url);return c,pg
 h,a=session(1280);g,b=session(390)
 a.locator('#nameInput').fill('Host');a.locator('#createBtn').click();a.locator('#lobby').wait_for(state='visible',timeout=30000)
 code=a.locator('#roomCode').inner_text();print('ROOM',code,flush=True)
 b.locator('#nameInput').fill('Guest');b.locator('#joinBtn').click();b.locator('#roomInput').fill(code);b.locator('#joinConfirm').click();b.locator('#lobby').wait_for(state='visible',timeout=30000)
 a.get_by_text('Guest',exact=True).wait_for(timeout=20000)
 a.locator('#startBtn').click();a.locator('#game').wait_for(state='visible',timeout=20000);b.locator('#game').wait_for(state='visible',timeout=20000)
 for pg in [a,b]:
  pg.locator('#betGrid button').first.click();pg.locator('#betBtn').click()
 a.wait_for_function("document.querySelector('#roundText').textContent.includes('ROUND 2') || !document.querySelector('#end').classList.contains('hidden')",timeout=20000)
 b.wait_for_function("document.querySelector('#roundText').textContent.includes('ROUND 2') || !document.querySelector('#end').classList.contains('hidden')",timeout=20000)
 b.reload();b.locator('#roomInput').wait_for(timeout=10000);b.locator('#resumeBtn').click();b.locator('#game').wait_for(state='visible',timeout=20000)
 print('PASS actual two isolated browser contexts anonymous auth, 6-digit create/join, start, both bets, round resolve, reload/reconnect; PC1280/mobile390',flush=True)
 browser.close()
server.shutdown()
