"""Offline test of news and PDF worker reuse. Run from the application root."""
import sys,time,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path('studio').resolve()))
from PIL import Image
import pypdfium2 as pdfium
import engine,report
from local_worker import news_worker,pdf_worker

def measure(label,fn,*args):
    start=time.perf_counter()
    out=fn(*args)
    print(label,round(time.perf_counter()-start,3),flush=True)
    return out

def test():
    img=Image.open('studio/web/tea.png').convert('RGB')
    samples=[]
    for i in range(2):
        for photo in (None,img):
            r=measure('news-image' if photo else 'news-text',engine.news,'青岚茶社宣布下周举办茶文化节。',photo)
            samples.append(hashlib.sha256(json.dumps(r).encode()).hexdigest()[:16])
    print(samples)
    assert samples[:2]==samples[2:] and samples[0]!=samples[1]
    d=engine.run(dict(kind='分析',text='青岚茶社连续三年全国销量第一。',mode='营销自检'),[])
    r=measure('lookup',engine.run,dict(kind='追问',text='现有材料能证明销量排名吗？'),[d])
    assert r.get('recordAnswer')
    previous=None
    for marker in ('ALPHA8721','BRAVO6723','CHARLIE4199'):
        pdf,code=measure('pdf',report.pdf,[dict(d,raw=marker)])
        with pdfium.PdfDocument(pdf) as doc:
            text=''.join(page.get_textpage().get_text_range() for page in doc)
        assert marker in text and (not previous or previous not in text)
        previous=marker
    print('PASS')

if __name__=='__main__':
    try:test()
    finally:
        pdf_worker.close()
        news_worker.close()
