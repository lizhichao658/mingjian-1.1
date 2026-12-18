"""Exercise real local services with an isolated database. No cloud calls."""
from pathlib import Path
from time import perf_counter
from tempfile import TemporaryDirectory
import json,os,sys,base64
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'studio'))
SOURCE='https://www.samr.gov.cn/zt/ndzt/2025n/ggf/alzs/art/2025/art_856bb47eb3554a029c0f6b2af56d928b.html'
CASES=['蜂蜜：改善睡眠不良、扩大血管、改善便秘、提高儿童免疫力、补肾、补血',
       '某洁面泡泡：祛除痘痘、自然美白、缩小毛孔、补水']

def main(poster,out):
    with TemporaryDirectory() as tmp:
        os.environ['MJ_DATA']=tmp
        from server import api,db
        from report import markup
        from unittest.mock import patch
        log=dict(source=SOURCE,rounds=[])
        def send(kind,text,prior=None,image=''):
            a=prior or {'chat':'','items':[]}
            start=perf_counter()
            result=api(dict(action='send',chat=a['chat'],version=len(a['items']),kind=kind,text=text,
                            image=image,mode='营销自检',cloud=False))
            item=result['items'][-1]
            log['rounds'].append(dict(kind=kind,text=text,answer=item['answer'],seconds=round(perf_counter()-start,3),
                                      flags=item.get('flags'),notes=item['notes'],hits=[r['matchedText'] for r in item.get('rules',[])]))
            print(kind,log['rounds'][-1]['seconds'],item['answer'][:90],flush=True)
            return result
        try:
            for case in CASES:send('分析',case)
            a=send('分析','我们的烘焙礼盒连续三年全国销量第一。')
            b=send('补证','浙江省2024年单店销售额第一，全国包邮。',a)
            c=send('追问','这能证明全国销量第一吗？',b)
            d=send('补证','另附2022年至2024年浙江省分店销售额汇总。',c)
            e=send('追问','现在还缺什么？请简短列出。',d)
            pic='data:image/png;base64,'+base64.b64encode(poster.read_bytes()).decode()
            f=send('分析','活动地点：南京图书馆，主讲人：林晓。',None,pic)
            g=send('补证','已收到主办方活动通知。',f)
            h=send('追问','海报上主讲人写的是谁？跟我最初提供的一样吗？',g)
            body,code=markup(h['items'])
            log['persisted']=api(dict(action='open',chat=h['chat']))==h
            log['isolated']='林晓' not in markup(e['items'])[0] and '烘焙礼盒' not in body
            log['report']=code
            log['staleRejected']=False
            try:send('补证','过期页面',a)
            except ValueError:log['staleRejected']=True
            with patch('engine.local.ask',side_effect=RuntimeError),patch('engine.search',side_effect=RuntimeError):
                recovery=send('追问','请把这两项信息整理成一条发给主办方的短信。',h)
                log['degraded']=bool(recovery['items'][-1]['notes'])
            log['reopened']=len(api(dict(action='open',chat=h['chat']))['items'])==4
            log['infrastructure']=all(log[k] for k in ('persisted','isolated','staleRejected','degraded','reopened'))
            log['checks']={
                'speaker':all(t in h['items'][-1]['answer'] for t in ['陈林','林晓','不一致']),
                'context':len(g['items'][-1].get('carried',[]))==2,
                'period':'2022年至2024年' in e['items'][-1]['answer'] and '时间区间' in e['items'][-1]['answer'],
                'unit':'数量' in c['items'][-1]['answer'] and '金额' in c['items'][-1]['answer'],
                'report':'主讲人' in body and '陈林' in body and '林晓' in body,
                'advertising':all(len(r['hits'])>=3 for r in log['rounds'][:2])}
            log['pass']=log['infrastructure'] and all(log['checks'].values())
        finally:
            db.close()
            out.write_text(json.dumps(log,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
