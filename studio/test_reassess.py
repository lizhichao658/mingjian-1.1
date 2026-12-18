import unittest
from unittest.mock import patch
from reassess import prepare,deliberate

def example():
    return prepare(dict(investigation=dict(claims=[dict(quote='全国第一',status='范围不足')])),
        dict(claim='全国第一',query='青岚 全国第一',rows=[
        dict(state='支持',quote='',host='a'),
        dict(state='支持',quote='引文甲',host='b'),
        dict(state='冲突',quote='引文乙',host='c')]))

class Reassessment(unittest.TestCase):
    @patch('reassess.call')
    def test_mixed(self,call):
        plan=example()
        self.assertEqual(plan['before'],'范围不足')
        self.assertIn('分歧',plan['now'])
        self.assertEqual([r['id'] for r in plan['payload']['引文']],[2,3])
        call.side_effect=[dict(text='质疑',ids=[3]),dict(text='复判',ids=[2,3])]
        out=deliberate(plan)
        self.assertEqual(call.call_args.args[2]['质疑'],out['critic'])

    @patch('reassess.call')
    def test_invalid(self,call):
        for ids in ([2],[3],[1,2,3],[2,3,False],[]):
            call.side_effect=[dict(text='质疑',ids=[2]),dict(text='复判',ids=ids)]
            with self.assertRaises(ValueError):deliberate(example())

    @patch('reassess.call')
    def test_empty(self,call):
        with self.assertRaises(ValueError):deliberate(prepare({},dict(query='测试',rows=[])))
        call.assert_not_called()
