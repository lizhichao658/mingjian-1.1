"""Solar-system facts limited to explicit present-day comparisons."""
import re
PLANETS='水星 金星 地球 火星 木星 土星 天王星 海王星'.split()
SIZE='木星 土星 天王星 海王星 地球 金星 火星 水星'.split()
URL='https://science.nasa.gov/solar-system/planets/'
def entries():
    for n,name in enumerate(PLANETS,1):
        yield name,name+' 太阳系 行星',('NASA · '+name,f'{name}是太阳系行星，按距太阳由近到远排第{n}，按直径从大到小排第{SIZE.index(name)+1}。',URL)
    yield '冥王星','冥王星 矮行星',('NASA · 冥王星','按现行分类，冥王星属于矮行星，不计入太阳系八大行星。',URL)
    yield '太阳','太阳 恒星',('NASA · 太阳','太阳是一颗恒星。','https://science.nasa.gov/sun/facts/')
    yield '月球','月球 月亮 天然卫星',('NASA · 月球','月球是地球的天然卫星，绕地球公转。','https://science.nasa.gov/moon/facts/')
    yield '行星公转','太阳 地球 围绕 公转 太阳系',('NASA · 行星轨道','在太阳系通常的公转描述中，八大行星都绕太阳运行。',URL)
    yield '行星数量','太阳系 八大行星 大行星',('NASA · 太阳系行星','太阳系有八颗行星。由近及远依次是'+'、'.join(PLANETS)+'。',URL)

SOURCES={k:v for k,_,v in entries()}
TYPES={**dict.fromkeys(PLANETS,'行星'),'月球':'天然卫星','冥王星':'矮行星','太阳':'恒星'}
NAMES='(?:'+'|'.join(TYPES)+')'
def check(s,result):
    s=s.replace('月亮','月球')
    def answer(subject,title,wrong=False):
        return result('天文常识',SOURCES[subject],title,'核对天体类别与比较范围。',wrong)
    body='('+'|'.join(PLANETS)+')'
    move='(?:是)?(不?)(?:绕着?|围绕着?|围着)'
    tail='(?:公转|旋转|转动|运行|转)(?:的)?'
    forward=re.fullmatch(body+move+'太阳'+tail,s)
    reverse=re.fullmatch('太阳'+move+body+tail,s)
    if forward or reverse:
        name=forward[1] if forward else reverse[2]
        return answer('行星公转',name+'绕太阳公转',bool(forward[2]) if forward else not reverse[1])
    orbit=re.fullmatch('月球(是|不是|是不是|是否是)地球的?(?:天然)?卫星',s)
    if orbit:
        return answer('月球','月球是地球的天然卫星',orbit[1]=='不是')
    m=re.fullmatch('('+NAMES+')(是|属于|不是|不属于|是不是|是否是)(?:一颗|一个)?(恒星|行星|矮行星|天然卫星|卫星|什么天体)',s)
    if m:
        name,op,kind=m.groups()
        if kind=='卫星':kind='天然卫星'
        return answer(name,name+'属于'+TYPES[name],kind!='什么天体' and ((kind!=TYPES[name])!=op.startswith('不')))
    m=re.fullmatch('太阳系(?:中|里)?(?:一共|共有|有|一共有|总共|总共有)?([0-9]{1,2}|[一二三四五六七八九十]|几|多少)颗?(?:大)?行星',s)
    if m:
        return answer('行星数量','太阳系有八颗行星',m[1] not in ('8','八','几','多少'))
    for attr,name in [('最大','木星'),('最小','水星'),('离太阳最近','水星'),('离太阳最远','海王星')]:
        pred='(?:太阳系(?:中|里)?)?'+attr+'的?(?:大)?行星'
        left=re.fullmatch('('+NAMES+')是'+pred,s)
        right=re.fullmatch(pred+'是('+NAMES+'|哪颗|什么|哪一个|哪一颗)',s)
        if left or right:
            if '太阳系' not in s and attr in ('最大','最小'):return
            target=(left or right)[1]
            return answer(name,'太阳系中'+attr+'的行星是'+name,target in TYPES and target!=name)
