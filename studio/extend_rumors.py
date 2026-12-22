"""Historical comparisons, never a verdict on newly submitted evidence."""
import sqlite3
from contextlib import closing
from kb import ROOT,embed

SOURCES={'01':('2025-02-11','https://www.cac.gov.cn/2025-02/11/c_1740972836571433.htm'),
         '05':('2025-06-09','https://www.cac.gov.cn/2025-06/09/c_1751181564122025.htm')}
CASES="""01-ticket|春运抢票加速包|加速包 抢票 优先购票|付费加速即可优先购票的说法被辟谣。查售票平台排队规则。
01-quake|定日地震废墟男孩配图|定日 西藏地震 废墟 男孩 AI造图|生成工具制作的男孩图被关联到定日地震。查首发版本及创作说明。
01-car|新能源车入琼传言|新能源车 海南 进不了海南 过海|新能源车完全无法进入海南的说法被辟谣。区分预约限制和全面禁行。
01-metro|地铁招聘预留名额|成都地铁 地铁招聘 预定名额|成都地铁招聘可提前占名额的消息被辟谣。核对招聘公告和报名渠道。
01-scan|冒充人社部门的扫码补贴|五险一金 扫码补贴 假冒人社|冒名通知诱导扫码进入仿冒页面。反查官方申领入口。
01-patrol|异地流转的交警通知|交警大队 全城大检查 青岛 吐鲁番|多地出现借交警口吻发布的检查旧消息。查落款地区和发布时间。
05-flood|霍城山洪画面拼接|霍城 伊犁山洪 牲畜死亡 洪灾拼接|异地洪水与养殖场处理病死牲畜的镜头被拼接。逐段查地点和来源。
05-hail|安阳冰雹与小麦损失|安阳冰雹 河南安阳 小麦绝收 颗粒无收|当地冰雹片段被配上小麦全部绝收的错误结论。核对农业损失统计。
05-river|漓江枯水期旧画面|漓江断流 徒步江底 枯水期 旧图新用|往年枯水期画面被剪成假期漓江断流的消息。核对同期水文记录。
05-school|南昌中考题型传言|南昌中考 取消选择题 填空题|关于2025年南昌中考取消选择和填空题的说法被辟谣。核对考区和年份。
05-mountain|泰山登顶奖金传言|登顶泰山 泰山奖金 登山奖金|五一登顶泰山可获三万元的消息不实。查主办方公告。
05-parking|成都道路停车收费传言|成都停车 停车位全面免费 路边停车|成都六月一日起道路停车位全部免费的消息被辟谣。区分路段和时段。"""

def install(path):
    rows=[r.split('|') for r in CASES.splitlines()]
    vectors=embed([' '.join(r[1:]) for r in rows])
    with closing(sqlite3.connect(path.as_uri()+'?mode=rw',uri=True)) as db,db:
        for (key,title,tags,body),v in zip(rows,vectors,strict=True):
            version,url=SOURCES[key[:2]]
            db.execute('insert or replace into cards(id,status,title,body,tags,url,version,vector) values(?,?,?,?,?,?,?,?)',
                       ('rum25-'+key,'网信通报',title,f'2025年{int(key[:2])}月案例。'+body+' 仅供对照，不能据此判断新材料。',tags,url,version,v.tobytes()))
        if db.execute('pragma integrity_check').fetchone()!=('ok',):raise ValueError('integrity')
        print(db.execute("select count(*) from cards where status!='待复核'").fetchone())

if __name__=='__main__':install(ROOT/'resources'/'knowledge.db')
