"""Short-lived local model and PDF processes. No listening sockets or shared pages."""
import atexit,base64,json,subprocess,sys,threading
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

class Worker:
    def __init__(self,kind,idle=120):
        self.kind=kind
        self.idle=idle
        self.lock=threading.Lock()
        self.proc=self.timer=None
        atexit.register(self.close)

    def _stop(self):
        if self.timer:
            self.timer.cancel()
            self.timer=None
        p,self.proc=self.proc,None
        if not p:return
        try:
            p.stdin.close()
        except OSError:pass
        try:p.wait(timeout=3)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
        p.stdout.close()

    def close(self):
        with self.lock:self._stop()

    def _expire(self):
        with self.lock:
            if threading.current_thread() is self.timer:self._stop()

    def request(self,exe,**data):
        with self.lock:
            if self.timer:self.timer.cancel()
            if not self.proc or self.proc.poll() is not None or self.proc.args[0]!=exe:
                self._stop()
                self.proc=subprocess.Popen([exe,'-X','utf8','-u',str(Path(__file__).resolve()),self.kind],
                    cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                    creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            p=self.proc
            watchdog=threading.Timer(60,p.kill)
            watchdog.daemon=True
            watchdog.start()
            try:
                p.stdin.write(json.dumps(data).encode()+b'\n')
                p.stdin.flush()
                reply=json.loads(p.stdout.readline())
                if 'error' in reply:raise RuntimeError(reply['error'])
            except Exception:
                self._stop()
                raise
            finally:watchdog.cancel()
            self.timer=threading.Timer(self.idle,self._expire)
            self.timer.daemon=True
            self.timer.start()
            return reply

def serve(fn):
    for line in sys.stdin.buffer:
        try:
            result=fn(**json.loads(line))
            print(json.dumps(result),flush=True)
            del result,line
        except Exception as exc:
            print(json.dumps(dict(error=type(exc).__name__)),flush=True)
            break

def news_loop():
    sys.path.insert(0,str(ROOT/'src'))
    from mingjian.inference import LitePredictor
    model=LitePredictor.from_checkpoint(ROOT/'studio/resources/model.pt',
        tokenizer_path=ROOT/'studio/resources/tokenizer.json',device='cpu',image_size=128)
    def analyze(text=None,image=None):
        if text is None:return {}
        d=model.analyze(text,image_path=image,sample_id='adhoc',top_k=12)
        return dict(score=d['decision']['probability_fake'],cam=(d.get('image_evidence') or {}).get('cam'))
    serve(analyze)

def pdf_loop():
    from playwright.sync_api import sync_playwright
    from report import render
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='msedge',headless=True)
        def write(html,code):
            return dict(pdf=base64.b64encode(render(browser,html,code)).decode('ascii'))
        try:serve(write)
        finally:browser.close()

if __name__=='__main__':
    {'news':news_loop,'pdf':pdf_loop}[sys.argv[1]]()
else:
    news_worker=Worker('news')
    pdf_worker=Worker('pdf',60)
