"""Offline, single-relation checks against curated source extracts."""
import re
import unicodedata
import geography, measurements, astronomy

CAPITALS = {
    '澳大利亚': ('堪培拉', '外交部 · 澳大利亚概况', 'https://www.mfa.gov.cn/gjhdq_676201/gj_676203/dyz_681240/1206_681242/1206x0_681244/'),
    '加拿大': ('渥太华', '外交部 · 加拿大概况', 'https://www.mfa.gov.cn/gjhdq_676201/gj_676203/bmz_679954/1206_680426/1206x0_680428/'),
    '法国': ('巴黎', '外交部 · 法国概况', 'https://www.mfa.gov.cn/gjhdq_676201/gj_676203/oz_678770/1206_679134/1206x0_679136/'),
    '中国': ('北京', '香港中联办转载中国政府网 · 中华人民共和国首都', 'https://www.locpg.gov.cn/2022-06/07/c_1211652672.htm'),
}
AUTHOR = ('杭州廉洁文化资源库 · 鲁迅', '鲁迅是周树人的笔名。他原名周樟寿，后改名周树人。', 'https://www.hzxcw.gov.cn/ljwh/content_23682.html')
BOILING = ('浙江省市场监管局公开校准规范草案 · 附录 A', '气压与水沸点对照表列出 1013 hPa 约为 100℃，814 hPa 约为 94℃。仅引用表中数据。', 'https://zjamr.zj.gov.cn/module/download/downfile.jsp?classid=-1&filename=2412242059385388734.pdf#page=11')
REGION = ('山东省人民政府 · 山东概况（商务部网站）', '山东省位于中国东部沿海、黄河下游。', 'https://fdi.mofcom.gov.cn/resource/pdf/2020/10/21/151bb03cd99a4b9f8fecd661c14f0a5e.pdf#page=1')

def result(topic, source, title, challenge, wrong=False, missing=False):
    label, body, url = source
    status = '缺少条件' if missing else '事实有误' if wrong else '有资料支持'
    prefix = '需要补充条件。' if missing else '这个说法不准确。' if wrong else ''
    card = dict(id=topic+'·'+label, status='参考资料', title=label, body=body, url=url)
    return dict(title=title, answer=prefix+body, mismatch=wrong or missing, status=status,
                category=topic, challenge=challenge, cards=[card])

def check(text):
    fact = _lookup(text)
    if fact and fact.get('status')!='资料解答' and 'category' in fact and re.search(r'(?:[?？]$|吗[。！]?$|是不是|是否|哪里|哪儿|多少|哪个|哪座|什么|谁|会不会|几颗|哪颗|哪一颗|哪一个)', text.strip()):
        fact.update(status='资料解答', mismatch=False, answer=fact['answer'].removeprefix('这个说法不准确。') if fact['category'].endswith('换算') else fact['cards'][0]['body'])
    return fact

def _lookup(text):
    if '大地' in text:
        return geography.check(text)
    s = geography.clean(unicodedata.normalize('NFKC', text)).replace('°C','℃').replace('摄氏度','℃')
    s = re.sub('^(?:请问|其实|实际上|事实上),?', '', s)
    s = re.sub('(?:其实|实际上|事实上)(?=不是|是|属于|不属于)', '', s)
    s = s.replace('澳洲的首都','澳大利亚的首都') if s.startswith('澳洲的首都') else s
    s = re.sub('(吗|,?对吗)$', '', s)
    if any(k in s for k in ('星','月球','月亮','太阳','地球')):
        sky=astronomy.check(s,result)
        if sky:return sky
    measured=measurements.check(s,result)
    if measured:return measured
    if '雨' in s:
        return weather(s)
    verb = '(是不是|是否是|不是|是)'
    cities = '(北京|巴黎|上海|伦敦|东京|柏林|南京|广州|里昂|堪培拉|悉尼|墨尔本|渥太华|多伦多|温哥华|蒙特利尔)市?'
    for country, (capital, label, url) in CAPITALS.items():
        subject = country+'的?首都'
        left = re.fullmatch(cities+verb+subject, s)
        right = re.fullmatch(subject+verb+cities, s)
        if left or right or re.fullmatch(subject+'(?:是|在|位于)(?:哪儿|哪里|哪个城市|哪座城市)', s):
            title = country+'的首都是'+capital
            city, op = left.groups() if left else right.groups()[::-1] if right else (capital,'是')
            return result('首都', (label,title+'。',url), title, '核对该国现行首都。', (city != capital) != (op=='不是'))

    pair = '(?:鲁迅(?:和|与|跟)周树人|周树人(?:和|与|跟)鲁迅)'
    m = re.fullmatch(pair+verb+'(两个不同的人|两个人|同一个人|同一人|一个人)', s)
    direct = re.fullmatch('(?:鲁迅'+verb+'周树人|周树人'+verb+'鲁迅)', s)
    if m or direct or re.fullmatch('(?:鲁迅是?谁|鲁迅的?本名是(?:谁|什么)|周树人的?笔名是(?:什么|谁)|鲁迅和周树人是什么关系)', s):
        wrong = (m[2].startswith('两') != (m[1]=='不是')) if m else '不是' in s and '是不是' not in s
        return result('人物身份', AUTHOR, '鲁迅和周树人是同一个人', '区分原名、改名和笔名。', wrong)

    m = re.fullmatch('山东省?(位于|不在|地处|在|属于|不属于)(?:我国|中国)?(东部沿海|东部|西北|西南|东北|西部)(?:地区)?', s)
    if m or re.fullmatch('山东省?(?:位于|在)(?:中国|我国)?(?:哪里|哪儿|什么位置|哪个地区)', s):
        wrong = bool(m and ((not m[2].startswith('东部')) != m[1].startswith('不')))
        return result('地理位置', REGION, '山东位于中国东部沿海', '核对省份在全国的位置。', wrong)

    pressure = r'在?((?:一个|1个|一|1)?标准大气压|常压|任何环境|任何气压|所有条件|任意气压)下,?'
    water = '(?:纯水|水)'
    point = (r'(?:的?沸点(?:都|总|始终|永远)?(?:是|为)?(?:约为|约)?100℃'
             r'|(?:都|总|始终|永远)?(?:是|在)?约?100℃(?:时)?(?:沸腾|烧开))')
    match = re.fullmatch('(?:'+pressure+water+'|'+water+'(?:'+pressure+')?)'+point, s)
    query = re.fullmatch('(?:'+pressure+')?'+water+'的?沸点是?多少(?:度)?', s)
    if query or match:
        condition = next(filter(None,(query or match).groups()), '')
        universal = condition.startswith(('任何','所有','任意')) or (not condition and any(t in s for t in ('都','总','永远','始终')))
        missing = not query and not condition and not universal
        title = '水的沸点随气压变化' if universal else '标准大气压下，纯水的沸点约为 100℃'
        fact = result('沸点与气压', BOILING, title, '测量时的气压是多少？', universal, missing)
        fact['cards'][0]['body'] = title+'。'+BOILING[1]
        return fact
RAIN = ('《重编国语辞典修订本》· 雨天', '“雨天”指当天有雨。即使中途停雨，这一天仍可以称为雨天。', 'https://dict.revised.moe.edu.tw/dictView.jsp?ID=163682')
LEVELS = [(0.1,'小雨'),(10,'中雨'),(25,'大雨'),(50,'暴雨'),(100,'大暴雨'),(250,'特大暴雨')]
DAILY = ('中国气象局 · QX/T 489—2019 表 1', '按单站 24 小时累计降雨量划分，各等级起点依次为'+ '、'.join(f'{name} {mm} 毫米' for mm,name in LEVELS)+'。', 'https://www.cma.gov.cn/zfxxgk/gknr/flfgbz/bz/202209/P020220921706540516277.pdf#page=9')

def weather(s):
    m = re.fullmatch(r'(?:下雨天|雨天)(?:就)?(?:是|指)?(并非|不是|并不|不|不会|没有|没|会|有|一定会|必然会|肯定会)?(?:下雨|降雨|下过雨|雨)(?:的日子|的天气|的)?',s)
    continuous = re.fullmatch(r'(?:下雨天|雨天)(?:就)?(?:一定|必然|必须)?(?:要|会)?(?:一直下雨|整天都下雨|下整天雨|一整天都在下雨|全天都下雨)',s)
    if m or continuous or s in ('什么是雨天','雨天是什么意思','雨天会不会下雨','雨天是指什么'):
        if continuous:
            return result('时间范围',RAIN,'雨天不要求整天都在下雨','区分当天有雨和连续降雨。',True)
        wrong = bool(m and m[1] in ('并非','不是','并不','不','不会','没有','没'))
        fact = result('词义核对',RAIN,'“雨天”和“当天完全无雨”相矛盾' if wrong else '雨天指下过雨的日子','这里指一整天，还是某个时刻？',wrong)
        if wrong:
            fact['status']='语义矛盾'
        return fact
    m = re.fullmatch(r'(?:单站)?(?:日|24小时(?:累计)?)降雨量(?:为|是|达)?(\d{1,4}(?:\.\d)?)(?:毫米|mm),?(?:是|属于|算|为)(小雨|中雨|大雨|暴雨|大暴雨|特大暴雨|什么等级)',s)
    if m and float(m[1])>=0.1:
        level = next(name for limit,name in reversed(LEVELS) if float(m[1])>=limit)
        title = f'单站日降雨量 {m[1]} 毫米属于{level}'
        fact = result('日降雨量',DAILY,title,'确认累计时长为 24 小时。',level!=m[2])
        fact['cards'][0]['body']=title+'。'+DAILY[1]
        return fact
