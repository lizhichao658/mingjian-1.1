from unittest import TestCase
from kb import search
from engine import run

class ContextChecks(TestCase):
    def test_analogies(self):
        for q,case in [('漓江断流游客徒步江底','05-river'),('安阳冰雹导致小麦颗粒无收','05-hail'),
                       ('霍城山洪牲畜死亡','05-flood'),('定日地震废墟男孩','01-quake'),
                       ('地铁招聘可以预留名额','01-metro'),('购买加速包优先购票','01-ticket')]:
            hit=search(q)[0]
            self.assertEqual(hit[1],'rum25-'+case)
            self.assertIn('仅供对照',hit[4])
            self.assertTrue(hit[5].startswith('https://www.cac.gov.cn/'))
        self.assertFalse(any(x[1].startswith('rum25-') for x in search('海边的山洪视频是真的吗')))

    def test_context(self):
        pairs=[
            ('SHARE','达人用试用分享方式推广新设备','发布试用分享，不推广商品。'),
            ('CLINIC','海山大学硕士，明天坐诊。','海山大学硕士，不再坐诊。'),
            ('AFFILIATION','鹿湖医院系云岚研究院分院。','鹿湖医院并非云岚研究院分院。'),
            ('DRUGPROMO','甲型示例毒素，可自行注射。','甲型示例毒素，不可自行注射。'),
            ('GAIN','入手就等于赚到。','并非入手就等于赚到。'),
            ('STORY','考生陈女士：备考后成功录取。','考生陈女士：今年未被录取。'),
            ('POSITION','市场份额领先，全平台。','市场份额数据仅限本店。'),
            ('DIET','无惧卡路里，放肆吃。','关注卡路里，合理安排饮食。'),
            ('COMPAREMED','相比某产品对皮疹无效。','对比两种包装的尺寸。')]
        for key,yes,no in pairs:
            for text,expected in [(yes,True),(no,False)]:
                with self.subTest(text=text):
                    d=run(dict(text=text,kind='分析',mode='营销自检'),[])
                    matches=[r for r in d['rules'] if r['entryId'].startswith('MJ-'+key+'-')]
                    self.assertEqual(bool(matches),expected)
                    for r in matches:
                        self.assertEqual(text[r['start']:r['end']],r['matchedText'])
                        self.assertTrue(r['needManualCheck'])
