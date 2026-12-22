from unittest import TestCase
from facts import check
from kb import search
from astronomy import PLANETS

class Sky(TestCase):
    def test_types(self):
        for name in PLANETS:
            self.assertFalse(check(name+'是行星')['mismatch'])
            self.assertTrue(check(name+'是恒星')['mismatch'])
        for text in ['太阳不是行星','冥王星是矮行星','月亮是地球的天然卫星','太阳系有8颗行星','水星是离太阳最近的行星']:
            self.assertFalse(check(text)['mismatch'],text)
        for text in ['月球是恒星','地球是太阳系最大的行星','太阳系有九大行星','冥王星是行星']:
            self.assertTrue(check(text)['mismatch'],text)
        for text in ['古代认为太阳是行星','地球是行星，月球是恒星','木星是最大的行星','火星是品牌名']:
            self.assertIsNone(check(text),text)

    def test_queries(self):
        for query,answer in [('太阳系有几颗行星','八颗'),('太阳系最大的行星是哪颗','木星'),('月球是什么天体','天然卫星')]:
            result=check(query)
            self.assertEqual(result['status'],'资料解答')
            self.assertIn(answer,result['answer'])
            self.assertTrue(result['cards'][0]['url'].startswith('https://science.nasa.gov/'))
        self.assertIn('常识·冥王星',[r[1] for r in search('冥王星属于什么天体')])
