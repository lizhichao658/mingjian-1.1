"""Exact, single-statement unit comparisons. No inference about product contents."""
import re
from fractions import Fraction
from decimal import Decimal,localcontext

PREFIX='https://www.nist.gov/pml/owm/metric-si-prefixes'
UNITS='https://www.nist.gov/pml/special-publication-811/nist-guide-si-chapter-5-units-outside-si'
LIFESPAN={
    '蓝鲸':('NOAA Fisheries · 蓝鲸寿命','蓝鲸的平均寿命估计约为80至90年。','https://www.fisheries.noaa.gov/species/blue-whale'),
    '弓头鲸':('NOAA Fisheries · 弓头鲸寿命','研究提示弓头鲸可能活过200年，确切寿命仍不清楚。','https://www.fisheries.noaa.gov/species/bowhead-whale'),
}
WHALE=('NOAA Fisheries · 鲸类','鲸属于海洋哺乳动物。','https://www.fisheries.noaa.gov/whales')
BREATH=('NOAA Fisheries · 鲸类呼吸','鲸用肺呼吸空气，需要到水面换气。','https://www.fisheries.noaa.gov/feature-story/11-cool-facts-about-whales-dolphins-and-porpoises')
# Each value is a multiple of the first unit of its group.
GROUPS={
    '长度':{'毫米':1,'厘米':10,'分米':100,'米':1000,'千米':1000000},
    '质量':{'微克':1,'毫克':1000,'克':1000000,'市斤':500000000,'千克':1000000000,'吨':1000000000000},
    '容量':{'毫升':1,'升':1000,'立方米':1000000},
    '面积':{'平方厘米':1,'平方米':10000,'公顷':100000000,'平方千米':10000000000},
    '时间':{'秒':1,'分钟':60,'小时':3600,'天':86400},
}
ALIASES={'斤':'市斤','公斤':'千克','公里':'千米','公升':'升','kg':'千克','g':'克','mg':'毫克',
         'ml':'毫升','mL':'毫升','L':'升','km':'千米','m':'米','cm':'厘米','mm':'毫米',
         'm2':'平方米','m3':'立方米','cm2':'平方厘米','km2':'平方千米'}
KINDS={u:k for k,g in GROUPS.items() for u in g}
def source(unit,base,factor):
    if '市斤' in (unit,base):
        return ('福建省统计局 · 市斤换算','按中国大陆通用市制，1市斤等于500克，1千克等于2市斤。','https://tjj.fujian.gov.cn/xxgk/zdff/202410/P020241024592998124217.pdf#page=93')
    url=UNITS if unit in ('吨','公顷','立方米','分钟','小时','天') or base=='公顷' else PREFIX
    return ('NIST · '+unit+'与'+base,f'1{unit}等于{factor}{base}。',url)

def entries():
    for name,src in LIFESPAN.items():
        yield name+'寿命',name+' 鲸鱼 鲸类 寿命 活多久 活多少年',src
    yield '换算市斤','市斤 斤 公斤 克 换算',source('市斤','克',500)
    yield '鲸类','鲸鱼 鲸类 蓝鲸 座头鲸 哺乳动物',WHALE
    yield '鲸类呼吸','鲸鱼 鲸类 蓝鲸 座头鲸 鳃呼吸 肺呼吸',BREATH
    for kind,group in GROUPS.items():
        if kind=='质量':group={k:v for k,v in group.items() if k!='市斤'}
        for (small,x),(large,y) in zip(group.items(),list(group.items())[1:]):
            yield '换算'+large,kind+'换算 '+large+' '+small,source(large,small,y//x)

NUM=r'(?:[0-9]{1,18}(?:\.[0-9]{1,9})?|一|两|半)'
UNIT='(?:'+'|'.join(sorted([*KINDS,*ALIASES],key=len,reverse=True))+')'
PATTERN=re.compile(f'({NUM})({UNIT})(不等于|等于|就是|是|=|≠)({NUM})({UNIT})')
def number(n):
    return Fraction({'一':'1','两':'2','半':'1/2'}.get(n,n))

def check(s,result):
    age=re.fullmatch(r'(?:那么|那|所以|请问)?[,]?(鲸鱼|鲸类|鲸|蓝鲸|弓头鲸)(?:的)?(?:一般|通常|平均|大概|最多)?(?:能|可以|会)?(?:活(?:多久|多长时间|多少年|多少岁|几年)|寿命(?:一般|大概|通常|有|是|为)*(?:多久|多长|多少年|多少岁|多少)?)(?:呢|啊)?',s)
    if age:
        name=age[1]
        names=[name] if name in LIFESPAN else list(LIFESPAN)
        answer=('不同种类的鲸寿命差异很大。' if len(names)>1 else '')+''.join(LIFESPAN[n][1] for n in names)
        out=result('鲸类寿命',LIFESPAN[names[0]],answer,'区分平均寿命和个体寿命。')
        out.update(answer=answer,status='资料解答')
        for n in names[1:]:
            out['cards'].extend(result('鲸类寿命',LIFESPAN[n],answer,'')['cards'])
        return out
    equal=re.fullmatch(f'({NUM})(公斤|千克|克|斤)(铁|棉花|水|石头|羽毛)(比|和)({NUM})(公斤|千克|克|斤)(铁|棉花|水|石头|羽毛)(更重|更轻|重|轻|一样重)',s)
    if equal and number(equal[1])==number(equal[5]) and equal[2]==equal[6]:
        if (equal[4]=='和')!=(equal[8]=='一样重'):return
        return result('质量比较',('国际单位制 · 质量','给定相同的质量数值和单位，两者质量相等。材料不同会影响体积。','https://www.nist.gov/pml/owm/si-units-mass'),'两者质量相等','比较质量时应统一单位。',equal[4]=='比')
    s=re.sub(r'^(鲸鱼|鲸|鲸类|蓝鲸|座头鲸)(?:生活在|住在)(?:水里|海里|水中|海中),?(?:所以|因此)',r'\1',s)
    whale=re.fullmatch(r'(鲸鱼|鲸|鲸类|蓝鲸|座头鲸)(是|不是|属于|不属于)(鱼|鱼类|哺乳动物|海洋哺乳动物)',s)
    if whale:
        wrong=(whale[3] in ('鱼','鱼类'))!=whale[2].startswith('不')
        return result('动物分类',WHALE,'鲸属于哺乳动物','区分日常名称和动物分类。',wrong)
    breath=re.fullmatch(r'(鲸鱼|鲸|鲸类|蓝鲸|座头鲸)(?:是)?(不用|不靠|用|靠|通过)(肺|鳃|鱼鳃|什么)呼吸(?:的)?',s)
    if breath:
        wrong=(breath[3] in ('鳃','鱼鳃'))!=breath[2].startswith('不')
        return result('呼吸方式',BREATH,'鲸用肺呼吸', '核对呼吸器官。',wrong)
    m=PATTERN.fullmatch(s)
    if not m:return
    a,u,op,b,v=m.groups()
    u,v=ALIASES.get(u,u),ALIASES.get(v,v)
    kind=KINDS[u]
    if kind!=KINDS[v]:
        if {kind,KINDS[v]}=={'容量','质量'}:
            title='容量与质量之间的换算需要密度'
            return result('量纲核对',('NIST · 体积与质量单位','毫升表示体积，克表示质量。要知道物质在相应条件下的密度，才能按质量等于密度乘以体积换算。',UNITS),title,'物质和测量条件是什么？',missing=True)
        return
    group=GROUPS[kind]
    x,y=group[u],group[v]
    wrong=(number(a)*x!=number(b)*y)!=(op in ('不等于','≠'))
    big,small=(u,v) if x>=y else (v,u)
    src=source(big,small,max(x,y)//min(x,y))
    value=number(a)*x/y
    with localcontext() as ctx:
        ctx.prec=48
        decimal=Decimal(value.numerator)/Decimal(value.denominator)
        display=format(decimal,'f') if Fraction(decimal)==value else str(value)
    title=f'{a}{u}等于{display}{v}'
    fact=result(kind+'换算',src,title,'检查单位和数值是否匹配。',wrong)
    fact['answer']=('这个说法不准确。' if wrong else '')+title+'。'
    if u!=v:
        seq=[k for k in group if k!='市斤' or '市斤' in (u,v)]
        cards=[source(seq[i],seq[i-1],group[seq[i]]//group[seq[i-1]]) for i in range(seq.index(small)+1,seq.index(big)+1)]
        fact['cards']=[dict(id='换算·'+label,status='计量资料',title=label,body=body,url=url) for label,body,url in cards]
    return fact
