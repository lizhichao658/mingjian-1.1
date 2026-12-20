from unittest import TestCase
from facts import check
from engine import run
from measurements import GROUPS
from kb import search

class Measurements(TestCase):
    def test_all_pairs(self):
        for group in GROUPS.values():
            for u,x in group.items():
                for v,y in group.items():
                    with self.subTest(u=u,v=v):
                        self.assertFalse(check(f'{y}{u}等于{x}{v}')['mismatch'])
                        self.assertTrue(check(f'{y}{u}等于{x+1}{v}')['mismatch'])

    def test_variants(self):
        for text in ['1公斤=1000g','半升等于500mL','1公顷=10000m²','1天等于86400秒','0.1米不等于1毫米','鲸鱼是用肺呼吸的','鲸不是鱼类']:
            self.assertFalse(check(text)['mismatch'],text)
        for text in ['1吨等于100千克','鲸鱼用鳃呼吸','鲸属于鱼类','2小时=120秒','1克不等于1克']:
            self.assertTrue(check(text)['mismatch'],text)
        self.assertIn('0.5千克',check('500克等于5千克吗？')['answer'])
        self.assertEqual(check('500毫升等于500克')['status'],'缺少条件')
        for text in ['500毫升牛奶等于500克','鲸鲨用鳃呼吸','广告说1公斤等于100克','1升等于1米','每袋500克共两袋','鲸鱼是鱼类。月球是行星。']:
            self.assertIsNone(check(text),text)

    def test_sources(self):
        for text in ['1公顷等于100平方厘米','鲸鱼是用鳃呼吸的','1公斤等于100克']:
            d=run(dict(text=text,kind='分析',mode='综合研判'),[])
            self.assertTrue(d['fact']['mismatch'])
            self.assertTrue(all(c['url'].startswith('https://') for c in d['cards']))
            self.assertEqual(d['investigation']['claims'][0]['status'],'有差异')
        self.assertFalse(any(r[1].startswith('常识·换算') for r in search('昨天卖了三百克茶叶')))
