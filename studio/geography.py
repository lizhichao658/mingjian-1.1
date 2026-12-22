"""Narrow, source-backed modern regional names. Do not infer historical borders."""
import re

NAMES={
    '燕赵大地':('河北','河北省文物局','https://wenwu.hebei.gov.cn/system/2023/09/25/030253121.shtml'),
    '齐鲁大地':('山东','山东宣传网','https://www.sdxc.gov.cn/whql/ys/202507/t20250701_16150475.htm'),
}
PROVINCES='河北 山东 山西 陕西 河南 湖南 湖北 四川 福建 广东 广西 吉林 辽宁 黑龙江 安徽 江西 江苏 浙江 云南 贵州 甘肃 青海 海南 台湾 西藏 新疆 宁夏 内蒙古 北京 天津 上海 重庆'.split()
ALIAS='(?:'+'|'.join(NAMES)+')'
PLACE='(?:'+'|'.join(PROVINCES)+')省?'

def clean(text):
    return re.sub(r'[\s“”‘’「」"]','',text).rstrip('。！？?!')

def is_question(text):
    s=text.strip()
    if not re.fullmatch(r'[^，。；：？！?！\n]{1,48}[?？。]?',s):return False
    return bool(re.search(r'(?:是哪里|在哪里|指哪里|在哪儿|是哪个省份?|什么地方|是什么意思|对吗|真的吗|是吗)[?？。]?$',s)
                or (s.endswith(('?','？')) and re.search('哪|为什么|如何|什么|怎么|谁|吗|是否|能否',s)))

def check(text):
    s=re.sub('^请问[，,]?','',clean(text))
    m=re.fullmatch(f'({PLACE})(?:是|是不是|被称为|又称|又叫|也叫|俗称|就是|叫)({ALIAS})(?:吗|对吗)?',s)
    reverse=re.fullmatch(f'({ALIAS})(?:是|指|指的是|说的是|是不是)({PLACE})(?:吗|对吗)?',s)
    where=re.fullmatch(f'({ALIAS})(?:(?:是|指|指的是|说的是|在|位于)?(?:哪里|哪儿|哪个省份?|哪一省|什么地方|哪|哪个地方))?',s)
    what=re.fullmatch(f'({PLACE})(?:被称为|叫|又称|是|俗称)(?:什么|哪个)大地',s)
    if m:place,name=m.groups()
    elif reverse:name,place=reverse.groups()
    elif where:name,place=where[1],''
    elif what:
        place=what[1]
        name=next((n for n in NAMES if NAMES[n][0]==place.removesuffix('省')),None)
        if not name:return None
    else:return None
    place=place.removesuffix('省')
    expected=NAMES[name][0]
    mismatch=bool(place and place!=expected)
    names=[name]+[n for n in NAMES if n!=name and NAMES[n][0]==place]
    cards=[]
    for n in names:
        province,source,url=NAMES[n]
        cards.append(dict(id='地理·'+province,status='地方文化资料',title=source+' · '+n,
            body=f'按现代地域惯称，“{n}”通常指{province}。',url=url))
    title=f'“{name}”通常指{expected}'
    if mismatch:title+='，不是'+place
    answer='。'.join(f'“{n}”通常指{NAMES[n][0]}' for n in names)+'。'
    if mismatch:answer=f'按现代地域惯称，这个说法不准确。'+answer
    answer+='这里说的是地域别称，古代诸侯国疆域与今天的省界并不完全重合。'
    return dict(title=title,answer=answer,mismatch=mismatch,cards=cards)
