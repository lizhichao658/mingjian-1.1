"""Bounded semantic review. IDs, original spans and source URLs belong to the server."""
import concurrent.futures
from kb import search_many

CATEGORIES=('隐含承诺','因果跳跃','样本外推','身份背书','条件遗漏')
DECISIONS={'需要核查':'保留','无需核查':'驳回','不确定':'待定'}

def candidates(value,text):
    rows=value.get('findings')
    if not isinstance(rows,list):return []
    found=[]
    for row in rows[:9]:
        if not isinstance(row,dict) or row.get('signal') not in CATEGORIES+('无',):continue
        q,g=row.get('quote'),row.get('gap')
        if not isinstance(q,str) or not isinstance(g,str):continue
        q,g=q.strip(),g.strip()
        if not 2<=len(q)<=180 or q not in text or not g:continue
        if any(a['quote']==q for a in found):continue
        found.append(dict(quote=q,gap=g[:180],signal=row['signal']))
        if len(found)==3:break
    return [a for a in found if a['signal']!='无'] or found[:1]

def references(claims):
    groups=search_many([c['quote'] for c in claims])
    answer={}
    for c,group in zip(claims,groups,strict=True):
        cards=[]
        for score,key,status,title,body,url,version in group:
            if status not in ('已核对条文','监管案例') or score<.57 or not url.startswith('https://'):continue
            if any(x['type']==status for x in cards):continue
            cards.append(dict(id=key,type=status,title=title,body=body[:360],url=url,version=version))
        answer[c['id']]=cards
    return answer

def parse_rows(value,claims,role,issues=None):
    rows=value.get('reviews')
    result={}
    for c in claims:
        key=c['id']
        def reject(reason):
            if issues is not None:issues[key].append(role+'未采用，'+reason)
        if not isinstance(rows,list):
            reject('未收到有效列表')
            continue
        matches=[r for r in rows if isinstance(r,dict) and r.get('id')==key]
        if len(matches)!=1:
            reject('编号重复' if matches else '缺少该编号')
            continue
        r=matches[0]
        if r.get('quote')!=c['quote']:
            reject('引文与原句不一致')
            continue
        names=('objection','request') if role=='质疑' else ('assessment','question')
        if not all(isinstance(r.get(k),str) and r[k].strip() for k in names):
            reject('意见或补证要求缺失')
            continue
        item={k:r[k].strip()[:360] for k in names}
        if role=='质疑':
            item['quote']=c['quote']
            if r.get('stance') in ('仍有疑点','无实质疑点','无法判断'):
                item['stance']=r['stance']
        else:
            if not isinstance(r.get('decision'),str) or r['decision'] not in DECISIONS:
                reject('缺少有效处置结论')
                continue
            refs=r.get('refs',[])
            if not isinstance(refs,list) or len(refs)>2 or not all(isinstance(s,str) for s in refs):
                reject('引用列表格式错误')
                continue
            basis=r.get('basis')
            if isinstance(basis,str) and 4<=len(basis.strip())<=180 and basis.strip() in c['quote']:
                item['basis']=basis.strip()
            item.update(rewrite='',decision=DECISIONS[r['decision']],refs=refs)
        result[key]=item
    return result

def batch_review(claims,materials,item,request,timed,collect_vision):
    fragments=[dict(id=c['id'],quote=c['quote']) for c in claims]
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        task=pool.submit(request,'质疑','逐条独立检查原句。输出 JSON 数组字段 reviews，每项原样复制 id 和 quote，objection 写最强反例或局限，request 写需要的材料，各限50字。无反例需明确说明。每项 stance 只填仍有疑点、无实质疑点、无法判断。',dict(materials,片段列表=fragments,核对片段=claims[0]['quote']))
        try:cards=timed('按疑点检索法规与案例',references,claims)
        except Exception:
            cards={c['id']:[] for c in claims}
            item['notes'].append('法规与案例检索未完成，本轮仅依据给定材料复核。')
        raw=task.result() or {}
    issues={c['id']:[] for c in claims}
    if len(claims)==1 and 'reviews' not in raw and raw.get('quote')==claims[0]['quote'] and raw.get('objection') and raw.get('request'):
        critics={'Q1':raw}
    else:
        critics=parse_rows(raw,claims,'质疑',issues)
    collect_vision()
    data=dict(materials,片段列表=fragments,拆解列表=claims,独立质疑=critics,
        待复核意见={**item['models'],'质疑':critics},本地检查=item['flags'][:6],
        本轮图片角色=item['kind'] if item.get('image') else '无图',
        类比资料={k:[{f:v for f,v in a.items() if f!='url'} for a in rows] for k,rows in cards.items()})
    prompt=('逐条独立核查，结合补证、质疑及读图，不按票数判断。区分可见场景和无法判断的内容。缺凑单条件不能断言价格矛盾。'
            '输出 JSON 数组字段 reviews，每项原样复制 id 和 quote。decision 只能填需要核查、无需核查、不确定。无需核查时 basis 必须从本条 quote 逐字摘录至少四字的直接限定适用范围、否认承诺或说明条件的依据，不得仅重复待核查主张，找不到填不确定。原文推断缺依据时填需要核查，未作该推断或已说明限制填无需核查。'
            'assessment 限100字，明确指出推断缺口、质疑是否成立及类比局限。question 提一项具体补证请求。refs 数组仅列本条直接相关的类比资料 ID，无则空。案例不是本案证据，法条摘要不代表适用，不在正文写编号、链接或违法结论。')
    prompt+='严格输出一个 JSON 对象，最外层仅有 reviews 数组。即使只有一个片段也保留数组。结构示例 {"reviews":[{"id":"Q1","quote":"原句","decision":"不确定","basis":"","assessment":"判断理由","question":"待补材料","refs":[]}]}。用实际内容替换示例。'
    raw=request('复核',prompt,data) or {}
    if len(claims)==1 and raw.get('assessment') and 'reviews' not in raw:
        judges={'Q1':dict(raw,rewrite='')}
    else:
        judges=parse_rows(raw,claims,'复核',issues)
    for k,j in judges.items():
        ids=j.pop('refs',[])
        if any(i not in {c['id'] for c in cards[k]} for i in ids):
            issues[k].append('引用与本条资料不符，已移除并转为待定')
            item['notes'].append(k+' 引用编号与本条资料不符，已移除并转为待定。')
            j.update(decision='待定',assessment='引用未通过校验，请核对原文与参考资料。',question='能提供支持原文的直接证据吗？')
            ids=[]
        for card in cards[k]:card['used']=card['id'] in ids
    return critics,judges,cards,issues
