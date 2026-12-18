"""Offline development regression. Labels are never passed into the studio."""
import argparse,json,re,statistics,time
from pathlib import Path
from engine import run
from kb import search_many

ROOT=Path(__file__).resolve().parents[2]
SPOKEN={
 '这个券必须凑单才能用，怎么分摊':'M21','预付了订金又交剩下的钱，怎么算':'M22',
 '这价格只有第一次下单才有吗':'M23','会展今天还会照常举办吗':'M24',
 '图片写着AI生成可信吗':'M25','网传标题和原报道不一样':'M26',
 '三家媒体都是抄同一篇算三份证据吗':'M27','只统计了一个省，可以说卖得全国最好吗':'M20',
 '这张照片几年前就出现了':'M02','证书上的公司和店铺重名':'M17',
 '机器人说的高风险就一定是假的吗':'M04','两条报道说法相反该信哪个':'M07'}
PARAPHRASES={
 '多年前看过这幅图，今天又被拿来发新闻':'M02','两家报纸报道的时间不一致':'M07',
 '算法判为高风险是怎么回事':'M04','商品详情页标注人工智能合成，怎么查':'M25',
 '几家网站转载一个通稿能互相印证吗':'M27','卖家只调查本省顾客，能写成国内第一吗':'M20',
 '尾款包含预售时给的钱吗':'M22','刚注册的用户下单便宜是什么情况':'M23',
 '招聘方说上班前要交保证金':'M34','直播间倒计时结束刷新又有库存了':'M35',
 '退学费需要满足什么培训条件':'M28','茶饮宣称可以控制血糖':'M30'}
DIRECT={'赠品价格':'markup-18','先涨后降':'markup-17','自动续费怎么取消':'trade-18','培训包过':'ad-24','同名公司':'M17','截图裁切':'M13','旧图新用':'M02','销量排名':'M01','开屏弹窗关闭':'netad-10','代言人未满十岁':'ad-38'}
NEGATIVE=['课程不承诺保过。','本产品不能代替药物治疗疾病。','请勿相信“包治百病”的说法。','不保证收益，投资可能亏损。','不代表全国销量第一。','第一步，打开包装。','今天第一次开课。','每日限购两件。','本活动不承诺提分。','不存在所谓的零风险。','标价 69 元，支持退货。','从未获得国家认证。']

def norm(s):
    return re.sub(r"""[\s，。！？、；："'（）()【】\[\]!?.,;:]""",'',s).lower()

def evaluate(rows,items):
    hits=set()
    count=0
    for g in items:
        found=False
        for j,r in enumerate(rows):
            own=norm(r['matchedText'])
            title=r['categoryName']+r['matchedText']
            hay=norm(r['matchedText']+title+r['reason']+r['suggestion']+r['lawRef']+title+r['reason'])
            for q in map(norm,g.get('quotes') or [g['quote']]):
                if q and (q in hay or (len(own)>=2 and own in q and len(own)*5>=len(q)*3)):
                    found=True
                    hits.add(j)
        count+=found
    return count,len(hits)

def retrieve(group):
    rows=search_many(list(group))
    ranks={}
    for (query,target),row in zip(group.items(),rows,strict=True):
        assert all(t[2]!='待复核' for t in row)
        ids=[t[1] for t in row]
        ranks[query]=ids.index(target)+1 if target in ids else None
    return dict(n=len(group),top=[sum(bool(v and v<=k) for v in ranks.values()) for k in (1,3,5)],rank=ranks)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--bench',type=Path,default=ROOT/'MingJian-Bench-v0.3')
    parser.add_argument('--kb',type=Path,default=ROOT/'MingJian-KB-v0.3')
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    def read(name):
        with (args.bench/name/'text.jsonl').open(encoding='utf8') as f:
            return {r['id']:r for r in map(json.loads,f)}
    gold=read('labels')
    cases=read('inputs')
    assert set(cases)==set(gold) and len(cases)==50
    def analyze(text):
        item=run(dict(kind='分析',mode='营销自检',text=text),[])
        if not all(t['ok'] for t in item['trace']):raise RuntimeError(item['notes'])
        return item
    details=[]
    times=[]
    for key,data in cases.items():
        start=time.perf_counter()
        item=analyze(data['text'])
        times.append(time.perf_counter()-start)
        rows=item['rules']
        gs=[g for g in gold[key]['expected'] if g['type']=='finding']
        matched,correct=evaluate(rows,gs)
        details.append(dict(id=key,expected=len(gs),matched=matched,correct=correct,output=len(rows),
                            detected=bool(matched),alert=bool(rows or item['flags']),quotes=[r['matchedText'] for r in rows]))
    totals={k:sum(d[k] for d in details) for k in ['expected','matched','correct','output','detected','alert']}
    totals.update(negative_alerts=sum(not d['expected'] and d['alert'] for d in details),
                  positives=sum(bool(d['expected']) for d in details),median_ms=round(statistics.median(times)*1000))
    public=json.loads((args.kb/'retrieval.json').read_text(encoding='utf8'))
    retrieval=dict(direct=retrieve(DIRECT),public=retrieve({x['query']:x['expected'] for x in public}),spoken=retrieve(SPOKEN),paraphrases=retrieve(PARAPHRASES))
    negatives=[t for t in NEGATIVE if (lambda d:d['rules'] or d['flags'])(analyze(t))]
    report=dict(totals=totals,retrieval=retrieval,extra_false_alarms=negatives,details=details)
    args.out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(totals,{k:v['top'] for k,v in retrieval.items()},negatives)
if __name__=='__main__':main()
