from unittest import TestCase
from unittest.mock import patch
from engine import coverage,run
from record_answers import photo_answer
from test_risk_rules import screen

class Records(TestCase):
    def test_metrics(self):
        region,years=coverage('连续三年全国销量第一','浙江省全国包邮2022年至2024年销售额')
        self.assertEqual(region['seen'],'浙江省')
        self.assertIn('包邮',region['tip'])
        self.assertEqual(years['state'],'范围不足')
        self.assertIn('2022年至2024年',years['seen'])
        self.assertIn('区间',years['tip'])

    def test_restart(self):
        def send(text,kind,history):
            return run(dict(kind=kind,mode='营销自检',text=text),history)
        with patch('engine.search',return_value=[]),patch('engine.local.ask',return_value='模型问答') as model:
            a=send('连续三年全国销量第一','分析',[])
            b=send('浙江省单店销售额，全国包邮','补证',[a])
            r=send('这能证明全国销量第一吗？','追问',[a,b])
            lookup=send('现有材料能证明销量排名吗？','追问',[a,b])
            self.assertTrue(lookup['recordAnswer'])
            self.assertEqual(lookup['scopeRound'],1)
            model.assert_not_called()
            self.assertEqual(r['scopeRound'],1)
            self.assertIn('数量',r['answer'])
            c=send('新款帽子','分析',[a,b,r])
            q=send('这能证明全国销量第一吗？','追问',[a,b,r,c])
            self.assertEqual(q['answer'],'模型问答')

    def test_reference(self):
        base={'photo':dict(scene=[dict(name='主讲人',text='林晓',ocr='陈林',index=2,status='文字差异')])}
        self.assertIsNone(photo_answer('海报的主讲人为什么不同？',base,0))
        self.assertIn('图中识别为“陈林”',photo_answer('海报上的主讲人是谁？',base,1)['answer'])

    def test_supplemental_terms(self):
        self.assertFalse(screen('补血橙。不可声称提高儿童免疫力。不能用于扩张血管。'))
        self.assertEqual(len(screen('祛除痘痘、缩小毛孔、提高儿童免疫力')),3)
