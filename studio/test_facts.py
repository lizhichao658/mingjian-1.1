from unittest import TestCase
from engine import run
from facts import check

class LocalFacts(TestCase):
    def test_contrasts(self):
        for wrong, right, key in [
            ('北京是法国的首都。','法国的首都是巴黎','巴黎'),
            ('中国的首都是巴黎','北京是中国首都','北京'),
            ('鲁迅和周树人是两个人。','周树人是鲁迅','笔名'),
            ('水在任何环境下都是100℃沸腾。','标准大气压下，纯水的沸点约为100°C','94℃'),
            ('山东位于中国西北地区。','山东省位于中国东部沿海','东部沿海'),
        ]:
            for text, status in [(wrong,'事实有误'),(right,'有资料支持')]:
                with self.subTest(text=text):
                    item=run(dict(text=text,kind='分析',mode='综合研判'),[])
                    self.assertEqual(item['fact']['status'],status)
                    self.assertIn(key,item['answer'])
                    links=item['investigation']['claims'][0]['links']
                    self.assertIn(item['cards'][0]['url'],[link.get('url') for link in links])

    def test_scope(self):
        self.assertEqual(check('水的沸点是100℃')['status'],'缺少条件')
        for text in ['北京不是法国首都','山东不在西北地区','鲁迅与周树人不是两个人']:
            self.assertFalse(check(text)['mismatch'])
        for text in ['北京曾经是法国首都','山东位于中国西北地区吗？他没说。','海水的沸点是100℃','法国首都是巴黎。月球有生命。']:
            self.assertIsNone(check(text))

    def test_question(self):
        for text in ['法国首都在哪里？','鲁迅是不是周树人','水的沸点是多少？','山东位于中国哪里？']:
            self.assertEqual(check(text)['status'],'资料解答')
