"""Run from project root. Synthetic responses and temporary sessions only."""
import sys,os,threading
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0,str(Path('studio').resolve()))
os.environ['MJ_PORT']='18788'
import tempfile
tmp=tempfile.TemporaryDirectory()
os.environ['MJ_DATA']=tmp.name
import server as s, council
calls=[]
def mock(role,*args):
 calls.append(role)
 if role=='快核':return dict(status='待核实',reason='模拟测试理由')
 raise ValueError()
council.call=mock
import provenance
q='星海展馆于2026年5月1日开幕'
def search(text):
 calls.append('搜索')
 return [dict(url='https://example.org/test',date='2026-05-02',content=q if calls.count('搜索')==1 else '星海展馆于2026年5月2日开幕',title='开幕报道')]
def judge(*args):
 calls.append('比对')
 return [dict(id=0,state='支持' if calls.count('搜索')==1 else '冲突',quote=args[1][0]['body'],reason='模拟引文')]
provenance.search_web=search
provenance.judge=judge
s.Handler.log_message=lambda *args:None
http=s.ThreadingHTTPServer(('127.0.0.1',s.port),s.Handler)
threading.Thread(target=http.serve_forever,daemon=True).start()
with sync_playwright() as w:
 b=w.chromium.launch(channel='msedge',headless=True)
 p=b.new_page(viewport={'width':1460,'height':950})
 p.set_default_timeout(3500)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto('http://'+s.host)

 p.set_default_timeout(24000)
 try:



  p.click('#smartToggle')
  assert not p.is_checked('#autoSource')
  p.check('#autoSource')
  p.click('#enableSmart')
  p.fill('#input',q)
  p.click('#send')
  p.wait_for_selector('#feed>.reply')
  assert p.locator('.sourceBox').count()
  assert calls==['快核','搜索','比对']
  assert '2026-05-02' in p.locator('.sourceBox').inner_text()

  p.click('#feed .online')
  p.fill('#lookupText',q)
  p.click('#lookupForm button.blue')
  p.wait_for_function("document.querySelector('.sourceBox').innerText.includes('来源有分歧')")
  assert '检索 1 [1]' in p.locator('.sourceBox').inner_text()
  assert '检索 2 [1]' in p.locator('.sourceBox').inner_text()
  p.get_by_role('button',name='检索 1 [1]',exact=True).click()
  assert p.locator('.sourceBox select').input_value()=='0'
  assert p.locator('.sourceBox details[data-ref="1"]').evaluate('e=>e.open')
  lead=p.locator('.resultLead')
  assert '来源有分歧' in lead.locator('h3').inner_text()
  lead.locator('button[data-state="冲突"]').click()
  assert p.locator('.sourceBox select').input_value()=='1'
  lead.locator('button[data-state="支持"]').click()
  assert p.locator('.sourceBox select').input_value()=='0'
  assert '来源有分歧' in lead.locator('h3').inner_text()
  p.click('#smartToggle')
  p.get_by_role('button',name='解释来源分歧').click()
  assert p.input_value('#kind')=='追问'
  before=list(calls)
  p.click('#send')
  p.wait_for_function("document.querySelectorAll('#feed>.reply').length===2")
  follow=p.locator('#feed>.reply').last
  assert '2026年5月1日' in follow.inner_text() and '2026年5月2日' in follow.inner_text()
  follow.get_by_role('button',name='检索 2 引文 1 ↗').click()
  assert p.locator('.sourceBox select').input_value()=='1'
  assert calls==before
  p.click('#theme')
  p.set_viewport_size(dict(width=390,height=840))
  assert lead.evaluate('e=>e.scrollWidth<=e.clientWidth+1')
  p.set_viewport_size(dict(width=1460,height=950))
  p.click('#feed .online')
  p.fill('#lookupText','星海展馆开幕')
  p.click('#lookupForm button.blue')
  p.wait_for_function("document.querySelector('.latestEvidence').innerText.includes('检索范围')")
  assert '来源有分歧' not in lead.locator('h3').inner_text()
  assert lead.locator('.latestEvidence').count()==1
  assert not errors,errors
  print('PASS')
 finally:
  b.close()
  http.shutdown()
  s.db.close()
