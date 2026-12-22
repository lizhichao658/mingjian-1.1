"""Answer narrow record lookups from saved evidence, preserving sources and turn boundaries."""
import re
import follow_context
from scene import LABELS,extract

def differences(photo):
    for f in photo.get('fields',[]):
        if not f['same']:yield f
    for f in photo.get('scene',[]):
        if f['status']=='文字差异':yield f

def carried(base,prior,proof):
    rows=[]
    for f in differences(base.get('photo',{})):
        label=f['name']
        detail=f'第 {prior+1} 轮{label}，输入“{f["text"]}”，图中识别“{f["ocr"]}”。'
        mentioned=list(dict.fromkeys(v for k,v in extract(proof) if k==label))
        if mentioned:detail+='补证提及“'+'、'.join(mentioned[:3])+'”，需核对来源及版本。'
        else:detail+='原始差异仍需核对。'
        rows.append(dict(name=label,detail=detail,index=f['index'],round=prior))
    return rows

def photo_answer(question,base,start):
    if not re.search('谁|什么|哪|多少|一样|相同|一致|对得上|有差|区别|不同|比对|核对',question):return
    if not re.search('图|海报|照片|画面|识别|原文|最初|一致|相同|一样|对得上',question):return
    if re.search('为什么|原因|如何|怎么|改写|整理|生成|建议|翻译|通知|哪个对|真假|真伪|真实吗|补证|最新|后来|第二张|第[0-9一二三四五六七八九十]+轮',question):return
    photo=base.get('photo',{})
    answers=[]
    refs=[]
    for f in photo.get('scene',[])+photo.get('fields',[]):
        name=f['name']
        if not re.search(LABELS.get(name,name),question):continue
        if name=='活动地点' and '拍摄地点' in question and '活动地点' not in question:continue
        seen=f['ocr']
        line='第 '+str(start+1)+' 轮'+name+'，'
        line+=('图中识别为“'+seen+'”' if seen else '图中未识别到对应信息')+'，你输入的是“'+f['text']+'”。'
        status=f.get('status') or ('文字一致' if f.get('same') else '文字差异')
        line+=dict(文字差异='两处文字不一致。',文字一致='两处文字一致。',署名一致='两处署名一致。',多项待核='有多项记录，请逐项核对。',范围待核='可能存在简称或范围差异。',缺少图证='暂时无法比对。')[status]
        if f.get('tip'):line+=f['tip']
        if isinstance(f.get('index'),int):refs.append(dict(round=start,index=f['index'],name=name))
        answers.append(line)
    if answers:return dict(answer='\n'.join(answers),anchors=refs)

def proof_update(base,item,history):
    key=item['proofTarget']
    original=next(r for r in base['reviews'] if r['source']['id']==key)
    src=original['source']
    previous=original['signal']['state']
    for d in history[item['origin']+1:]:
        if d.get('proofTarget')==key and d.get('proofUpdate'):
            previous=d['proofUpdate']['state']
    matches=[r for r in item.get('reviews',[]) if all(r['source'][k]==src[k] for k in ('quote','signal'))]
    update=dict(state=previous,previous=previous,quote=src['quote'])
    if not item.get('cloud'):
        reason='本轮仅本地收件，未进行语义复核'
    elif len(matches)!=1:
        reason='未唯一匹配原句和疑点类型'
    else:
        r=matches[0]
        update['matched']=r['source']['id']
        if (r.get('judge') or {}).get('conflict'):
            reason=r['judge']['conflict']
        elif r.get('issues') or not r.get('critic') or not (r.get('judge') or {}).get('decision'):
            reason='质疑或复核未通过校验'
        elif r['judge']['decision']=='驳回' and r.get('signal'):
            reason='复核解释与撤回意见冲突，请人工核对'
        elif r['judge']['decision']=='驳回':
            reason='模型建议撤回原疑点，请人工核对后再处理'
        elif r.get('signal') and r['signal']['state'] in ('待核实','意见待定'):
            update.update(state=r['signal']['state'],need=r['critic']['request'])
            reason=r['judge']['assessment']
        else:
            reason='复核结论不完整'
    update['reason']=reason
    return update

def proof_requests(base,start,history):
    requests={}
    for row in base.get('reviews',[]):
        if not row.get('signal'):continue
        source=row['source']
        key=source['id']
        rounds=[i+1 for i,d in enumerate(history) if i>start and d['kind']=='补证'
                and d.get('origin')==start and d.get('proofTarget')==key]
        need=(row.get('critic') or {}).get('request') or (row.get('judge') or {}).get('question') or source['gap']
        updates=[history[i-1]['proofUpdate'] for i in rounds if history[i-1].get('proofUpdate')]
        for update in updates:need=update.get('need',need)
        requests[key]=dict(quote=source['quote'],need=need,rounds=rounds,latest=updates[-1] if updates else None)
    return requests

def answer(question,base,start,history,proof):
    match=re.fullmatch(r'(Q[1-9][0-9]*)?(?:还缺什么材料|补证进度|需要补什么|还需要哪些证明)[？?。]*',re.sub(r'\s','',question.upper()))
    if match and base.get('reviews'):
        target=match[1]
        lines=[]
        for key,r in proof_requests(base,start,history).items():
            if target and key!=target:continue
            status='第'+'、'.join(map(str,r['rounds']))+'轮已关联，待核验' if r['rounds'] else '尚未单独关联材料'
            if r['latest']:
                status+='。当前'+r['latest']['state']+' · '+r['latest']['reason']
            lines.append(f"{key} · “{r['quote']}” · {status}。核对要求：{r['need']}")
        if lines:
            lines.append('仅统计主动关联到原始疑点的材料。通用补证另行核对，关联不代表证明成立。')
            return dict(answer='\n'.join(lines),anchors=[])
        if target:return dict(answer='本次分析没有该编号的待核验疑点。',anchors=[])

    contextual=follow_context.respond(question,base,start,history)
    if contextual:return contextual
    direct=photo_answer(question,base,start)
    if direct:return direct
    last=next((d for d in reversed(history[start:]) if d['kind']!='追问'),None)
    if not last or not last.get('coverage'):return
    q=re.sub(r'\s','',question)
    ranking_query=re.fullmatch(r'(?:请问)?(?:现有|这些|目前的|我提供的|这份)(?:材料|证据|补证)(?:能否|是否足以|可以|能)(?:证明|支持)(?:全国)?(?:销量|销售额)排名(?:第一)?(?:吗|呢)?[？?。]*',q)
    if not (ranking_query or re.fullmatch(r'(?:这|这些|这份|现在|目前|那|那现在|材料|证据|还|补证|我|我们|请问)*(?:需要补充什么|还差什么|缺什么|缺哪些材料|缺少什么|需要哪些材料)[？?。！!，,]*(?:请)?(?:简短|简单|简要)?(?:列出|说明)?[。！!？?]*',q)
            or re.fullmatch(r'(?:这|这些|这份|现在|材料|证据|能|可以|否|足以|支持|证明|说明|覆盖|我的|已经|是否|目前|补证|了)+(?:连续[三3]年)?(?:全国)?(?:销量|销售额|排名)(?:第一|冠军|第1)?[了吗呢？?。]*',q)):
        return
    for metric in ('销量','销售额','全国'):
        if metric in q and metric not in base['raw']:return
    lines=['目前不能仅凭这些材料确认排名。']
    for r in last['coverage']:
        lines.append(r['label']+' · '+('提及'+r['seen']+'。' if r['seen'] else '')+r['tip'])
    lines.append('统计口径 · '+next((s.split('｜',1)[1] for s in last.get('flags',[]) if s.startswith('统计口径｜')),'请核对榜单发布方和统计单位。'))
    return dict(answer='\n'.join(lines),anchors=[],scopeRound=next(i for i in range(len(history)-1,start-1,-1) if history[i] is last))
