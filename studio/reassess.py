"""Revisit a single claim using stored, verbatim web excerpts only."""
import hashlib,json
from evidence_summary import overview
from datetime import datetime,timezone
from council import call

def prepare(item,log):
    claim=log.get('claim',log['query']).strip()
    match=next((c for c in item.get('investigation',{}).get('claims',[])
                if c['quote'].strip()==claim),None)
    before=match.get('status','待核实') if match else '未关联原始主张'
    refs=[]
    for pos,r in enumerate(log.get('rows',[]),1):
        if not r.get('quote') or r.get('state') not in ('支持','冲突','不足'):continue
        refs.append(dict(id=pos,host=r['host'],quote=r['quote'],state=r['state']))
    states={r['state'] for r in refs}
    if {'支持','冲突'}<=states:
        now='引文有分歧，暂缓判断'
        step='逐条对照来源日期、对象与统计口径，查找原始发布记录。'
    elif '冲突' in states:
        now='发现反向证据，需复核原说法'
        step='核对冲突引文是否涉及同一主体、时间和范围。'
    elif '支持' in states:
        now='获得支持引文，仍需核对适用范围'
        step='检查引文是否覆盖全部限定条件，排除转载及过期信息。'
    else:
        now='证据不足，保留原判断'
        step='补充原始材料或更明确的检索条件。'
    payload=dict(原始主张=claim,检索条件=log['query'],原状态=before,引文=refs)
    key=hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()
    return dict(before=before,now=now,step=step,overview=overview(item,log),payload=payload,key=key)

def deliberate(plan):
    data=plan['payload']
    if not data['引文']:raise ValueError()
    critic=call('引文质疑','逐句检查主体、时间及范围。返回 JSON，text 写出最关键局限，ids 为涉及的原始引文编号整数数组。不要补造事实。',data)
    validate(critic,data)
    judge=call('引文复判','根据原状态和引文，独立判断是否应调整，回应质疑。不得把单向证据视为证实，有分歧时分别说明。返回 JSON，text 说明判断变化与待补材料，ids 为依据的原始引文编号整数数组，须覆盖存在的支持和冲突双方。',dict(data,质疑=critic))
    cited=validate(judge,data)
    if ({r['state'] for r in data['引文']} & {'支持','冲突'}) - cited:raise ValueError()
    return dict(critic=critic,judge=judge,at=datetime.now(timezone.utc).isoformat(timespec='seconds'))

def validate(out,data):
    ids=out.get('ids')
    if not isinstance(out.get('text'),str) or not 1<=len(out['text'].strip())<=650:raise ValueError()
    valid={r['id']:r['state'] for r in data['引文']}
    if not isinstance(ids,list) or not ids or any(type(i)!=int or i not in valid for i in ids):raise ValueError()
    out['ids']=list(dict.fromkeys(ids))
    return {valid[i] for i in ids}
