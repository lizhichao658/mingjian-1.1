"""Calendar statements are evaluated at submission, never at history display."""
import re
import unicodedata
from datetime import datetime,timedelta,date

OFFSETS={'大前天':-3,'前天':-2,'昨天':-1,'昨日':-1,'今天':0,'今日':0,'明天':1,'明日':1,'后天':2,'大后天':3}
WHEN='('+'|'.join(OFFSETS)+')'
VALUE=r'(?:(?:\d{4}[年./-])?\d{1,2}[月./-]\d{1,2}[日号]?|(?:星期|周)[一二三四五六日天]|几月几[日号]|几号|星期几|周几|礼拜几|哪天|什么日期|多少号)'

def check(text,now=None,follow=False):
    s=re.sub(r'\s+','',unicodedata.normalize('NFKC',text)).rstrip('?。!')
    s=re.sub(r'^(?:(?:请问|那么|那|再问一下|再问下|还有|换成|如果是),?){1,3}','',s)
    s=re.sub(r'(?:呢|呀|啊)$','',s)
    # A bare relative day inherits only a calendar topic, not the prior target date.
    if follow and s in OFFSETS:s+='几号'
    m=re.fullmatch(WHEN+r'(是不是|是|不是|为)?('+VALUE+r')(?:吗|,?对吗)?',s)
    if not m:return
    when,verb,value=m.groups()
    now=now or datetime.now().astimezone()
    target=now.date()+timedelta(days=OFFSETS[when])
    day='星期'+'一二三四五六日'[target.weekday()]
    actual=f'{target.year}年{target.month}月{target.day}日（{day}）'
    digits=[int(n) for n in re.findall(r'\d+',value)]
    invalid=False
    if digits:
        year=digits[0] if len(digits)==3 else target.year
        try:matches=date(year,*digits[-2:])==target
        except ValueError:invalid=True;matches=False
    elif value[-1] in '一二三四五六日天' and value.startswith(('星期','周')):
        matches=value[-1].replace('天','日')==day[-1]
    else:matches=None
    wrong=invalid or (matches is not None and matches==(verb=='不是'))
    status='日期无效' if invalid else '日期不符' if wrong else '日期解答' if matches is None else '日期相符'
    offset=now.strftime('%z')
    stamp=now.strftime('%Y-%m-%d %H:%M:%S')+' UTC'+offset[:3]+':'+offset[3:]
    basis=f'按发送时的本机时间 {stamp} 计算。'
    title=when+'是'+actual
    answer=(f'{value} 不是有效日期。' if invalid else '')+title+'。'+basis
    card=dict(id='日期核对',title='本机日历计算 · 未联网',body=basis+f'相差 {OFFSETS[when]:+d} 天。',status='本机时间',url='')
    return dict(calendar=True,category='日期核对',title=title,answer=answer,status=status,
                mismatch=wrong,challenge='核对发送时的本机日期和时区。',cards=[card],asOf=now.isoformat())
