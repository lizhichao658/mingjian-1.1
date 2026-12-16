import unittest
from unittest.mock import patch
from engine import run
from investigation import plan,split_claims
from report import markup

class Investigation(unittest.TestCase):
    def test_adaptive_route(self):
        p=plan('网传春茶节今日开幕，券后价169元','综合研判','分析')
        self.assertTrue(p['news'] and p['rules'])
        self.assertFalse(plan('活动开幕','营销自检','分析')['news'])
        self.assertFalse(plan('网传活动开幕','新闻核验','分析')['rules'])
        self.assertFalse(plan('网传活动开幕','新闻核验','补证')['news'])

    def test_separate_claims(self):
        self.assertEqual([c['types'][0] for c in split_claims(dict(text='本地展会今日开幕。商品销量第一；券后价39元。'))],['事件','排名','价格'])

    @patch('engine.search',return_value=[])
    def test_evidence_and_privacy(self,search):
        data=dict(text='连续三年全国销量第一。<script>alert(1)</script>',mode='营销自检',kind='分析')
        with patch('engine.analyze') as cloud:
            events=[]
            a=run(data,[],lambda name,state:events.append((name,state)))
            b=run(dict(data,kind='补证',text='2025年 浙江省'),[a])
            c=run(dict(data,kind='补证',text='补充说明'),[a,b])
            cloud.assert_not_called()
        self.assertIn(('选择核验方向','done'),events)
        self.assertEqual(b['investigation']['claims'][0]['previous'],'待补充')
        self.assertEqual(c['investigation']['claims'][0]['links'][0]['round'],1)
        html,code=markup([a,b,c])
        self.assertNotIn('<script>',html)
        self.assertEqual(code,markup([a,b,c])[1])
        self.assertNotEqual(code,markup([a])[1])
        self.assertIn('浙江省',html)

if __name__=='__main__':unittest.main()
