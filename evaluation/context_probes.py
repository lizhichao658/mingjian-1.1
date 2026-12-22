"""New offline diagnostic probes. Keep them separate from the original 50 examples."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio'))
from engine import run

PAIRS=[
 ('MJ-STORY','学员赵同学：报名后一举上岸。','学员赵同学：本次没能上岸。'),
 ('MJ-AFFILIATION','青桥诊所为南山康复研究院分中心。','青桥诊所不是南山康复研究院分中心。'),
 ('MJ-CLINIC','南城大学博士，周末接诊。','南城大学博士，周末不接诊。'),
 ('MJ-SHARE','以试用分享形式推荐这款耳机。','不以试用分享形式推荐这款耳机。'),
 ('MJ-GAIN','这套公寓买入就等于赚到。','不能说这套公寓买入就等于赚到。'),
 ('MJ-POSITION','销售额冠军，全国各省。','未获得销售额冠军，全国各省仍在汇总。'),
 ('MJ-SAFE','这款美容仪特别安全。','这套办公软件处理表格特别高效。'),
 ('MJ-DRUGPROMO','处方药示例注射液，免处方购买。','处方药示例注射液，不可自行注射。'),
 ('MJ-DIET','不怕热量，随便吃。','不怕热量？不能随便吃。'),
 ('MJ-COMPAREMED','对比某药对寄生虫无效。','对比显示器对色彩无效果。')]
if __name__=='__main__':
    for key,pos,neg in PAIRS:
        flags=[]
        for t in [pos,neg]:
            rules=run(dict(kind='分析',mode='营销自检',text=t),[])['rules']
            flags.append(any(r['entryId'].startswith(key+'-') for r in rules))
        print(key,*flags)
        assert flags==[True,False],key
