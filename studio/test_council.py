import unittest
from unittest.mock import patch
from engine import run
from council import compare

class Routing(unittest.TestCase):
    @patch('engine.search',return_value=[])
    @patch('council.call',side_effect=TimeoutError)
    def test_routes(self,call,search):
        p=dict(kind='分析',mode='营销自检',text='连续三年全国销量第一')
        a=run(p,[])
        call.assert_not_called()
        self.assertTrue(a['coverage'])
        b=run(dict(p,cloud=True),[])
        self.assertEqual(call.call_count,2)
        for task in b['trace']:
            self.assertGreaterEqual(task['startMs'],0)
            self.assertGreaterEqual(task['endMs'],task['startMs'])
            self.assertLessEqual(abs(task['endMs']-task['startMs']-task['ms']),1)
        self.assertEqual(len([t for t in b['trace'] if not t['ok']]),2)
        self.assertEqual(a['flags'],b['flags'])
        self.assertEqual(len(b['notes']),2)
        with patch('engine.local.ask',return_value='本地回答'):
            q=run(dict(p,cloud=True,kind='追问',text='依据呢？'),[b])
            self.assertEqual(q['answer'],'本地回答')
        c=run(dict(p,text='春茶礼盒',revision=0),[a])
        self.assertIn('地域范围',c['diff']['removed'])
        self.assertNotIn('diff',run(dict(p,revision=-1),[a]))

if __name__=='__main__':unittest.main()
