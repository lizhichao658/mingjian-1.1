"""Deterministic routing and evidence links. No implicit paid calls."""
import re
from scene import extract
from datetime import datetime, timezone
from hashlib import sha256

RANK=r'销量|排名|第[一1]|冠军|领先'
SALE=r'券后|到手价|标价|折扣|优惠券|满\s*\d+|原价|售价'
EVENT=r'据报道|网传|通报|开幕|闭幕|实拍|拍摄|事故|新闻|官方发布|辟谣|现场|宣布|报道'
DATE=r'(?:19|20)\d\d年|\d{1,2}月\d{1,2}日|发布日期'
KINDS=[('排名',RANK),('价格',SALE),('事件',EVENT),('时间',DATE)]

def ranking_claim(text):
    stripped=re.sub(r'(?:不代表|并非|未获|从未获得|不保证|不承诺|未达到|不是)[^，,。；;！？\n]{0,15}(?:销量第一|排名第一|冠军|全国第一)', '',text)
    stripped=re.sub(r'(?<!销量)(?<!销售)(?<!人气)(?<!排名)冠军(?=在|曾|来|住|入住|参加|出席|推荐|代言|同款|选手|运动员)', '',stripped)
    return re.search(r'销量|排名|冠军|第一(?!次|步|天|轮|阶段|个月|季度|份|条|章|节|期|批|件|年|课|页|位顾客)',stripped)

def plan(raw,mode,kind):
    sales=bool(re.search(SALE+r'|保过|包过|提分|优惠|促销|保本|日赚|疗效|推荐|抗癌|降三高|直播带货',raw) or ranking_claim(raw))
    events=bool(re.search(EVENT,raw))
    news=mode=='新闻核验' or (mode=='综合研判' and events)
    rules=mode=='营销自检' or (mode=='综合研判' and (sales or not events))
    return dict(news=news and kind=='分析',rules=rules,
                direction='图文与交易条件' if rules and news else '事件与时间线' if news else '宣传主张与条件' if sales or mode=='营销自检' else '综合检查',
                reason=('按指定方向执行' if mode!='综合研判' else '同时发现事件与营销线索' if news and rules else
                        '发现事件或拍摄表述' if news else '发现营销或交易表述' if sales else '未发现明确事件线索，执行基础检查'))

def split_claims(base):
    chunks=[(s.strip(),None) for s in re.split(r'[。！？；\n!?;]+',base['text']) if s.strip()]
    chunks.extend((word.strip(),i) for i,(word,_) in enumerate(base.get('boxes',[])) if word.strip())
    result=[]
    for quote,box in chunks:
        for part in re.split(r'[，,](?=[^，,]{3,}(?:宣布|开幕|销量|券后|元|发生|发布|拍摄))',quote):
            if len(part)<2:continue
            kinds=[name for name,pattern in KINDS if re.search(pattern,part) and (name!='排名' or ranking_claim(part) or re.search('领先|第1(?!次|步)',part))]
            if not kinds and (box is not None or re.search('帮我|请核|核验一下|有风险吗|有问题吗',part)):continue
            if any(r['quote']==part for r in result):continue
            result.append(dict(quote=part,box=box,types=kinds or ['陈述']))
    if not result:
        result=[dict(quote=base['text'] or '图片内容',box=None,types=['图像' if base.get('image') else '陈述'])]
    return result

def build(item,history):
    n=len(history)
    start=item.get('origin',n)
    base=item if start==n else history[start]
    parts=split_claims(base)
    # OCR lines without a price or rank still need to appear in the evidence map.
    for j,(word,_) in enumerate(base.get('boxes',[])):
        if any(r['matchedText'] in word for r in item.get('rules',[])) and not any(c['box']==j for c in parts):
            parts.append(dict(quote=word,box=j,types=['措辞']))
    previous=next((r for r in reversed(history[start:]) if r.get('investigation')),None)
    prior={c['quote']:c for c in previous['investigation']['claims']} if previous else {}
    for c in parts:
        c['links']=[]
        def link(label,state,detail,index,at=None):
            c['links'].append(dict(label=label,state=state,detail=detail,round=index,box=at))
        if '排名' in c['types']:
            for f in item.get('coverage',[]):
                if f['target'] not in c['quote'] and not (f['target']=='连续三年' and '连续3年' in c['quote']):continue
                if not f['seen']:
                    link(f['label'],f['state'],'未取得对应材料。'+f['tip'],start,c['box'])
                else:
                    for i,doc in enumerate(history+[item]):
                        if i<=start or doc['kind']!='补证':continue
                        hits=[v for v in f['seen'].split('、') if v in re.sub(r'\s','',doc['raw'])]
                        if not hits:continue
                        at=next((j for j,(word,_) in enumerate(doc.get('boxes',[])) if hits[0] in re.sub(r'\s','',word)),None)
                        link(f['label'],f['state'],'材料提到“'+'、'.join(hits)+'”。'+f['tip'],i,at)

        for f in item.get('flags',[]):
            title,_,detail=f.partition('｜')
            if (title=='时间线' and '时间' in c['types']) or (title=='优惠条件' and '价格' in c['types']) or (title=='统计口径' and '排名' in c['types']):
                link(title,'待核对',detail,start,c['box'])
        for r in item.get('rules',[]):
            if r['matchedText'] in c['quote']:
                link(r.get('categoryName','措辞检查'),'规则提示','“'+r['matchedText']+'” · '+r['suggestion'],start,c['box'])
                c['links'][-1]['ruleId']=r.get('entryId')
        for f in base.get('photo',{}).get('fields',[]):
            if c['box']==f['index'] or (c['box'] is None and f['text'] in c['quote']):
                link(f['name'],'一致' if f['same'] else '有差异','文字 '+f['text']+' / 识别 '+f['ocr'],start,f['index'])
        scene=base.get('photo',{}).get('scene',[])
        labels=set(extract(c['quote'])) if scene and c['box'] is None else set()
        for f in scene:
            if (c['box'] is not None and c['box']==f['index']) or ((f['name'],f['text']) in labels):
                state='有差异' if f['status']=='文字差异' else '待核实' if f['status'] in ('范围待核','多项待核','缺少图证') else '一致'
                link(f['name'],state,'文字 '+f['text']+' / 图中 '+(f['ocr'] or '未识别到对应字段')+'。'+f['tip'],start,f['index'])
        if c['quote'] in prior:
            c['previous']=prior[c['quote']]['status']
        c['status']=next((s for s in ['有差异','范围不足','待补充','待核实','规则提示','待核对'] if any(f['state']==s for f in c['links'])),'待查证')
        c['challenge']=('榜单是否只覆盖部分渠道、地区或年份？' if '排名' in c['types'] else
            '单件购买、凑单和不同优惠券的条件是否相同？' if '价格' in c['types'] else
            '较早版本、原始公告或更正说明能否改变这项判断？')
        if not {'价格','排名'}.intersection(c['types']) and any(e['state']=='规则提示' for e in c['links']):
            c['challenge']='宣传对象和适用范围与原始证明一致吗？'
    parts.sort(key=lambda c: {'有差异':0,'范围不足':1,'待补充':2,'规则提示':3}.get(c['status'],4))
    return dict(claims=parts[:24],total=len(parts),created=datetime.now(timezone.utc).isoformat(timespec='seconds'),
                digest=sha256((base['raw']+base.get('photo',{}).get('info',{}).get('sha','')).encode()).hexdigest())

def recommendation(item):
    cases=item['investigation']['claims']
    if any(c['status'] in ('有差异','范围不足','待补充') for c in cases):
        return '补充证明','现有材料仍有差异或范围缺口'
    if item.get('image') and (item.get('news') or item.get('photo',{}).get('pair')):
        return '查找图片来源','优先核对历史版本和拍摄时间'
    return '联网溯源','需要独立来源核对原文'



def retrieve(claims,search_many):
    grouped={}
    for c in claims:
        if c['types'][0] in ('排名','价格','事件','时间','措辞') or any(e.get('state')=='规则提示' for e in c.get('links',[])):
            grouped.setdefault(c['quote'][:220],[]).append(c)
    for group,rows in zip(grouped.values(),search_many(list(grouped)),strict=True):
        for c in group:
            c['guides']=[dict(id=i,title=t,body=b,url=u,status=s) for _,i,s,t,b,u,_ in rows[:2]]
