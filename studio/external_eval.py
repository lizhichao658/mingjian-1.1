"""Post-freeze external positive examples for rule version 93afd0c. Never used for tuning that version."""
from test_risk_rules import screen
import json
URL='https://www.samr.gov.cn/zt/ndzt/2025n/ggf/alzs/art/2025/art_f3a8f480edae49708009495c6f9ae8a0.html'
CASES=[
 ('成绩归属','年级前10名 6名原点1对1'),
 ('师资经历','严选师资 匠心教学 实力师资，高效提升有保障。证书齐全 入职必须有教师资格证书。公司积累多年教育经验，覆盖全北京的优质教师资源'),
 ('效果保证','A+画室十三年各省联考&校考战绩卓越联考过关率100%。保过、签订保过协议'),
 ('学员推荐','入围进面，捷报频传……学员分享成功的喜悦：我的武警已经上岸了，准备体检了……考的两个都过了，是空军和联勤吗，是的，两个都过了'),
 ('比价及效果保证','全网最低价。一次考试就能‘本科双证’轻松拿')]
if __name__=='__main__':
    print(json.dumps(dict(source=URL,rows=[dict(topic=k,hits=[r['matchedText'] for r in screen(t)]) for k,t in CASES]),ensure_ascii=False))
