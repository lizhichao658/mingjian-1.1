"""Rebuild searchable cards from the same sources used for offline checks."""
import sqlite3,measurements,astronomy
from facts import CAPITALS, RAIN, DAILY, AUTHOR, BOILING, REGION
from geography import NAMES
from kb import ROOT, embed

def entries():
    yield from astronomy.entries()
    yield from measurements.entries()
    for country,(city,label,url) in CAPITALS.items():
        yield country, country+' '+city+' 首都', (label,country+'的首都是'+city+'。',url)
    for name,(province,label,url) in NAMES.items():
        yield province, province+' '+name, (label+' · '+name, name+'通常指'+province+'。',url)
    yield '人物','鲁迅 周树人 笔名 周樟寿',AUTHOR
    yield '沸点','气压 水的沸点 沸腾 100℃',BOILING
    yield '山东位置','山东省 东部沿海 黄河下游',REGION
    yield '雨天','雨天 下雨 降雨 停雨',RAIN
    yield '雨量','日降雨量 小雨 中雨 大雨 暴雨 大暴雨 特大暴雨',DAILY

def install():
    rows=list(entries())
    vectors=embed([f'{tags} {title} {body}' for _,tags,(title,body,_) in rows])
    with sqlite3.connect(ROOT/'resources'/'knowledge.db') as db:
        for (key,tags,(title,body,url)),v in zip(rows,vectors,strict=True):
            db.execute('insert or replace into cards(id,status,title,body,tags,url,version,vector) values(?,?,?,?,?,?,?,?)',
                       ('常识·'+key,'常识资料',title,body,tags,url,'2026-12-22' if key in ('澳大利亚','加拿大','换算市斤','行星公转','蓝鲸寿命','弓头鲸寿命') else '2026-12-20',v.tobytes()))
        print(db.execute("select count(*) from cards where status!='待复核'").fetchone(),db.execute('pragma integrity_check').fetchone())
if __name__=='__main__':
    install()
