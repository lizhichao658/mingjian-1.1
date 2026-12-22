"""Aggregate verbatim evidence locally, within one turn and one exact query."""
import re
import unicodedata

def identity(text):
    # Keep digits, punctuation and negation. 1.5 and 15 must never collapse.
    return re.sub(r'\s+',' ',unicodedata.normalize('NFC',text)).strip()

def overview(item,current):
    query=current['query'].strip()
    groups={}
    rounds=0
    for n,log in enumerate([*item.get('lookups',[]),current],1):
        if log['query'].strip()!=query or log.get('claim',query).strip()!=current.get('claim',query).strip():
            continue
        rounds+=1
        for i,r in enumerate(log.get('rows') or [],1):
            state=r.get('state')
            quote=identity(r.get('quote') or '')
            if not quote or state not in ('支持','冲突','不足'):continue
            group=groups.setdefault(quote,dict(states=set(),refs=[]))
            group['states'].add(state)
            group['refs'].append([n,i])
        if log is current:break
    if not groups:return None
    counts=dict.fromkeys(['支持','冲突','不足','判读不一'],0)
    details=[]
    for g in groups.values():
        state=next(iter(g['states'])) if len(g['states'])==1 else '判读不一'
        counts[state]+=1
        details.append(dict(state=state,refs=g['refs']))
    summary=' · '.join(f'{k} {v}' for k,v in counts.items() if v)
    raw=sum(len(g['refs']) for g in details)
    summary=f'同一查询 {rounds} 次检索，{raw} 条引文，去重后 {len(groups)} 组。'+summary
    if counts['判读不一']:
        verdict='相同引文得到不同判断，请复查原文上下文'
    elif counts['支持'] and counts['冲突']:
        verdict='来源有分歧，暂缓判断'
    elif counts['支持']:
        verdict='有支持引文，仍需确认适用范围'
    elif counts['冲突']:
        verdict='有冲突引文，需核对时间和范围'
    else:
        verdict='引文不足，暂时无法确认'
    return dict(summary=summary,verdict=verdict,groups=details,rounds=rounds,
                caveat='相同摘录合并展示。不同摘录可能源于同一报道，不能据数量推定真伪。')

def describe(group):
    return group['state']+'　'+'、'.join(f'检索 {n} [{i}]' for n,i in group['refs'])
