from pathlib import Path
import os,sys,tempfile,threading
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path('studio').resolve()))
tmp=tempfile.TemporaryDirectory()
os.environ.update(MJ_DATA=tmp.name,MJ_PORT='18791')
import server as s
s.Handler.log_message=lambda *args:None
http=s.ThreadingHTTPServer(('127.0.0.1',s.port),s.Handler)
threading.Thread(target=http.serve_forever,daemon=True).start()
with sync_playwright() as w:
 b=w.chromium.launch(channel='msedge',headless=True)
 p=b.new_page(viewport=dict(width=1440,height=920),device_scale_factor=.75)
 p.set_default_timeout(5000)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto('http://'+s.host)
 p.fill('#input','保留这份草稿')
 p.click('#manualOpen')
 p.wait_for_selector('#manualNav button')
 assert p.locator('#manualNav button').count()==14
 for n in range(14):
  if n:p.click('#manualNext')
  p.eval_on_selector_all('#manualShot img','imgs=>Promise.all(imgs.map(i=>i.decode()))')
  assert p.locator('#manualTopics').input_value()==str(n)
  if n==9:
   if '--preview' in sys.argv:p.screenshot(path='../../work/guide/inapp.png')
   p.click('#manualShot')
   p.wait_for_selector('#manualLarge img')
   p.keyboard.press('Escape')
 with p.expect_download() as event:p.click('#manual a')
 assert Path(event.value.path()).read_bytes()==Path('studio/web/manual/guide.pdf').read_bytes()
 p.click('#manualClose')
 assert p.input_value('#input')=='保留这份草稿'
 p.click('#dailyView');p.click('#theme');p.click('#manualOpen')
 p.set_viewport_size(dict(width=390,height=844))
 p.select_option('#manualTopics','2')
 p.wait_for_timeout(500)
 if '--preview' in sys.argv:p.screenshot(path='../../work/guide/inphone.png')
 assert p.locator('#manualPage').evaluate('e=>e.scrollWidth<=e.clientWidth')
 p.click('#manualClose')
 assert p.input_value('#input')=='保留这份草稿'
 assert not errors,errors
 print('PASS')
 b.close()
http.shutdown();http.server_close();s.db.close();tmp.cleanup()
