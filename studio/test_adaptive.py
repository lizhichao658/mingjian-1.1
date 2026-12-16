import unittest
from unittest.mock import patch
from provenance import trace
from engine import run

class Adaptive(unittest.TestCase):
    def search(self,states,adaptive=True):
        def extract(batch,official):
            return [dict(url=str(i),body='青岚茶社春茶销量公开记录第'+str(i)+'期') for i in batch]
        def judge(query,pages):
            return [dict(id=i,quote=p['body'],state=states[i],reason='原句比对') for i,p in enumerate(pages)]
        with patch('provenance.search_web',side_effect=[range(len(states)),[0]]) as search,patch('provenance.extract',extract),patch('provenance.judge',side_effect=judge) as model:
            result=trace('青岚茶社',official=True,adaptive=adaptive)
            self.assertEqual(model.call_count,1)
            self.assertTrue(all(c.args[0].endswith(' site:gov.cn') for c in search.call_args_list))
            return result,search.call_count

    def test_stop_on_disagreement(self):
        result,n=self.search(['支持','冲突'])
        self.assertEqual(n,1)
        self.assertIn('分歧',result['summary'])

    def test_bounded_and_opt_in(self):
        result,n=self.search(['支持'])
        self.assertEqual(n,2)
        self.assertEqual(len(result['rows']),1)
        self.assertEqual(self.search(['不足'],False)[1],1)

    @patch('engine.search',return_value=[])
    def test_critic(self,search):
        quote='连续三年全国销量第一'
        def answer(role,prompt,data,images):
            if role=='拆解':return dict(quote=quote,gap='范围')
            if role=='质疑':
                self.assertNotIn('待复核意见',data)
                return dict(quote=quote,objection='缺逐年榜单',request='逐年销售记录')
            self.assertIn('质疑',data['待复核意见'])
            return dict(assessment='待定',question='有榜单吗？',rewrite='')
        with patch('council.call',side_effect=answer):
            result=run(dict(kind='分析',mode='营销自检',text=quote,cloud=True),[])
            self.assertIn('缺逐年榜单',result['answer'])

