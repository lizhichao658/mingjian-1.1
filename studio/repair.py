"""Local, conservative marketing drafts. Never invent a replacement amount or claim."""
import re
from difflib import SequenceMatcher
from investigation import ranking_claim

def propose(base):
    lines=[]
    edits=[]
    source=base['raw'].strip()
    terms=[r['matchedText'] for r in base['rules'] if r['matchedText']]
    for part in re.split(r'(?<=[。！？；])|\n+',source):
        line=part.strip()
        if not line:continue
        reason=''
        draft=line
        if base.get('image') and line.endswith(('？','?')) and line in base['text']:
            reason='排除提问文字'
            draft=''
        elif ranking_claim(line):
            draft=''
            reason='移出排名表述，待核实榜单、时间与范围'
        elif any(term in line for term in terms):
            draft=''
            reason='暂移出命中措辞规则的整句，请检查是否需保留其他条件'
        elif re.search(r'券后|到手',line):
            draft=re.sub(r'(?:券后|到手)(?:价|仅需|仅)?[约为：:￥¥\s]*\d+(?:\.\d+)?\s*元','',line).strip(' ，,、。')
            if re.search(r'券后|到手',draft):draft=''
            reason='移出未经核对的成交价格，保留可识别的标价或条件'
        if not draft and re.search(r'限购|不可|不得|不含|不适用|仅限|条件|除外|满\s*\d|有效期|活动时间',line):
            draft=line
            reason='同句混有适用限制，保留原句，请手动调整'
        if reason:edits.append(dict(original=line,replacement=draft,reason=reason))
        if draft:lines.append(draft)
    return dict(draft='\n'.join(lines),edits=edits)

def changes(old,new):
    a=old.strip().splitlines()
    b=new.strip().splitlines()
    return [dict(before='\n'.join(a[i:j]),after='\n'.join(b[k:l]))
            for tag,i,j,k,l in SequenceMatcher(None,a,b).get_opcodes() if tag!='equal']

def scope(diff,base,current):
    diff['changes']=changes(base['raw'],current['raw'])
    skipped=[]
    if base.get('image') and not current.get('image'):
        skipped.append('仅复检文字，原海报、图文一致性和图片来源未复检。')
        diff['removed']=[v for v in diff['removed'] if v!='图文核对']
    if base.get('route',{}).get('rules') and not any(t['name']=='言合规则' and t['ok'] for t in current['trace']):
        skipped.append('本轮未完成措辞规则检查，不可判定相关问题已消除。')
        terms={r['matchedText'] for r in base['rules']}
        diff['removed']=[x for x in diff['removed'] if x not in terms]
    diff['scope']=skipped
