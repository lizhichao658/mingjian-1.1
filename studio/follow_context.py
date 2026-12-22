"""Ground short follow-ups in the current analysis without modifying prior evidence."""
import re
from evidence_summary import overview

INTENTS={
 'conflict':r'(?:刚才|这|那)?(?:两条|两个|这些|不同|各个)?(?:网页|来源|证据|引文|报道|材料)?(?:有何分歧|有什么分歧|哪里矛盾|哪里有矛盾|哪里冲突|有什么冲突|为什么不一致|为什么有分歧|为什么矛盾|怎么不一样|相互矛盾吗)',
 'source':r'(?:你的|这些|刚才的|原始)?(?:来源|出处|证据|依据)(?:呢|是什么|在哪儿|在哪|在哪里|有哪些|能看看吗)|(?:有|有没有)(?:什么)?(?:证据|依据|出处|来源)吗?|给我看(?:原文|依据|证据)',
 'change':r'(?:那|现在|刚才)?(?:补证后|补充后|补充材料后|加上这些材料后|补证以后|和之前比)?(?:有什么变化|结论变了吗|结果有变化吗|能证明了吗|够了吗|结论是什么|有什么不同|还需要什么材料)',
 'missing':r'(?:那|现在|目前)?还缺什么',
 'challenge':r'(?:我)?(?:不同意|不认可|有异议|觉得你错了|不信|不认同)(?:你的判断|这个结论|这个判断|你说的)?|你(?:确定吗|判断错了|错了|有把握吗)|这不对吧|真的[吗么]',
 'why':r'(?:那|所以)?(?:为什么|为啥)(?:呢|这么说|这样说|这样判断|这么判断|这么判|会这样|不对|说它不对|有问题|不能确认)?|(?:你是)?怎么判断的|(?:这个|你的)?判断有哪些局限|解释一下|哪里有问题|错在哪(?:里)?'
}

def intent(text):
    q=re.sub(r'\s+','',text).strip('，,？?！!。')
    q=re.sub('^(?:请问|请解释一下)[,，]?','',q)
    return next((k for k,p in INTENTS.items() if re.fullmatch(p,q)),None)

def respond(question,base,start,history):
    kind=intent(question)
    if not kind:return
    if kind=='missing' and base.get('coverage'):return
    indices=range(len(history)-1,start-1,-1)
    idx=next(i for i in indices if history[i]['kind']!='追问')
    item=history[idx]
    if kind!='change':
        recent=next((i for i in indices if history[i].get('fact') or history[i].get('lookups')),None)
        if recent is not None and recent>idx and kind!='conflict':
            idx,item=recent,history[recent]
    lines=[]
    links=[]
    if kind=='challenge':
        lines.append('可以重新核对。请指出有异议的原句、数字或日期，异议本身不会改变证据状态。')
    web=next((i for i in indices if history[i].get('lookups') and (i>=idx or kind in ('conflict','source'))),None)
    if kind=='conflict' and web is None:
        fields=base.get('photo',{}).get('scene',[])
        diffs=[f"{f['name']}：原文“{f['text']}”，图片识别为“{f['ocr']}”。" for f in fields if f.get('status')=='文字差异']
        if diffs:lines.extend(diffs[:3])
        else:lines.append('本次分析没有已保存的网页引文可供比较。请提供两条来源或先做联网溯源。')
    elif web is not None and kind!='change':
        turn=history[web]
        latest=turn['lookups'][-1]
        summary=overview(turn,latest)
        lines.append(f"第 {web+1} 轮检索的是“{latest['query']}”。")
        if not summary:
            lines.append('没有可核对的正文引文。搜索摘要不足以确认这句话。')
        else:
            lines.append(summary['verdict']+'。'+summary['summary'])
            for state in ('支持','冲突','判读不一','不足'):
                group=next((g for g in summary['groups'] if g['state']==state),None)
                if not group:continue
                n,j=group['refs'][-1]
                row=turn['lookups'][n-1]['rows'][j-1]
                lines.append(f"{state} · 检索 {n} [{j}] {row['host']}：“{row['quote']}”"+(row.get('reason') or ''))
                links.append([web,n-1,j])
            if kind=='conflict' and '分歧' not in summary['verdict'] and '不同判断' not in summary['verdict']:
                lines.append('现有引文没有形成明确的正反对照。缺少证据不能直接当成反证。')
            else:lines.append('请比较原始发布日期、事件时间、对象和统计范围。')
    elif kind=='change' and idx==start:
        lines.append('本次分析还没有新增补证。请用“补充证明”提交材料后再比较。')
    elif item.get('fact'):
        f=item['fact']
        lines.append(f['answer'])
        if not f.get('calendar'):
            lines.extend(c['title']+' · '+c['body'] for c in f['cards'] if c['body'] not in f['answer'])
            lines.append('核对出处：'+'、'.join(c['title'] for c in f['cards'])+'。')
    else:
        lines.append(f"第 {start+1} 轮核对的是“{base['raw'].strip()[:100]}”。")
        if idx!=start and item['kind']=='补证':
            lines.append(f"最新补证来自第 {idx+1} 轮。")
            if item.get('proofUpdate'):
                upd=item['proofUpdate']
                lines.append(f"{upd['previous']} → {upd['state']}。{upd['reason']}")
            elif not item.get('coverage'):
                lines.append('已收到材料，尚未确认其来源和真实性，不能仅凭提交动作改判。')
        for r in item.get('coverage',[]):
            prior=next((history[j] for j in range(idx-1,start-1,-1) if history[j]['kind']!='追问'),{})
            previous=next((v['state'] for v in prior.get('coverage',[]) if v['label']==r['label']),None)
            lines.append(r['label']+' · '+(previous+' → ' if previous else '')+r['state']+'。'+r['tip'])
        if item.get('coverage'):lines.append('提及相关范围不等于已经证明排名。')
        if item.get('flags'):lines.append(item['flags'][0])
        if item.get('rules'):
            rule=item['rules'][0]
            lines.append('“'+rule['matchedText']+'”需要核查。'+rule['reason']+rule['suggestion'])
        if quick:=item.get('models',{}).get('快核'):lines.append('模型初判 · '+quick['reason'])
        if review:=item.get('models',{}).get('复核'):lines.append('复核意见 · '+review.get('assessment','尚无有效结论'))
        if kind=='source' and item.get('cards'):
            lines.append('相关资料仅供查证：'+'、'.join(c['title'] for c in item['cards'][:3]))
        if not any(item.get(k) for k in ('flags','rules','coverage','models','proofUpdate')):
            lines.append('目前缺少能直接核实原说法的依据。')
        if item.get('question'):lines.append(item['question'])
    result=dict(answer='\n'.join(lines),anchors=[],sourceLinks=links,followIntent=kind)
    if item.get('investigation') and not links:result['scopeRound']=idx
    if item.get('fact') and not links:result['factRound']=idx
    return result
