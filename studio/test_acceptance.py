import unittest
from unittest.mock import patch
from council import rewrite_guard
from engine import run,coverage
from investigation import retrieve

class Acceptance(unittest.TestCase):
    def test_qualifiers(self):
        for proof in ['仅浙江省，不代表全国','全国配送','榜单未覆盖全国','非全国市场统计','全国数据缺失']:
            self.assertEqual(coverage('全国销量第一',proof)[0]['state'],'范围不足',proof)
        self.assertEqual(coverage('全国销量第一','全国排名榜单')[0]['state'],'待核实')

    def test_all_same_topic_queries(self):
        claims=[dict(types=['价格'],quote=q) for q in ('定金10元','会员价20元','定金10元')]
        def batch(q):
            self.assertEqual(q,['定金10元','会员价20元'])
            return [[(1,k,'核查方法',k,k,'','v')] for k in q]
        retrieve(claims,batch)
        for claim in claims:self.assertEqual(claim['guides'][0]['title'],claim['quote'])

    def test_unverified_price(self):
        claim='标价239元，券后价169元，满299元可用券'
        for draft in ['券后169元','实付１６９元','仅售169元','折后 169.00 元','售价188元','全国销量第一']:
            self.assertTrue(rewrite_guard(claim,draft),draft)
        self.assertFalse(rewrite_guard(claim,'标价239元，满299元可用券'))

    @patch('engine.search',side_effect=RuntimeError)
    @patch('council.call')
    def test_keep_assessment_drop_draft(self,call,search):
        call.side_effect=[dict(quote='全国销量第一',gap='未提供证明'),dict(quote='全国销量第一',objection='缺少证明',request='补充榜单'),
                          dict(assessment='优惠可达性未核实',question='有结算明细吗？',rewrite='标价239元，订单满299元可用券，券后169元')]
        item=run(dict(kind='分析',mode='营销自检',cloud=True,text='全国销量第一。标价239元，券后价169元，满299元可用券'),[])
        self.assertFalse(item['cards'])
        self.assertIn('还差 60 元',item['answer'])
        self.assertEqual(item['models']['复核']['rewrite'],'')
        self.assertNotIn('券后169元',item['answer'])
        self.assertIn('优惠可达性未核实',item['answer'])
        self.assertTrue(any('知识库' in note for note in item['notes']))
        self.assertTrue(any('停用' in note for note in item['notes']))
