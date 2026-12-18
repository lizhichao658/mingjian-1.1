import unittest
from repair import propose,changes,scope

class Repair(unittest.TestCase):
    def draft(self,text):
        return propose(dict(raw=text,rules=[],image='',text=text))['draft']

    def test_amounts(self):
        draft=self.draft('春茶礼盒\n连续三年全国销量第一\n标价 239 元券后价169 元\n订单满299元才可使用优惠券')
        self.assertEqual(draft,'春茶礼盒\n标价 239 元\n订单满299元才可使用优惠券')

    def test_manual(self):
        self.assertEqual(self.draft('全国销量第一'),'')
        text='全国销量第一，活动仅限杭州。'
        self.assertEqual(self.draft(text),text)

    def test_diff(self):
        self.assertEqual(changes('旧\n保留','新\n保留'),[dict(before='旧',after='新')])
        diff=dict(removed=['图文核对','第一'])
        scope(diff,dict(raw='原文',image='x',rules=[dict(matchedText='第一')],route=dict(rules=True)),dict(raw='改写',trace=[]))
        self.assertEqual(diff['removed'],[])
        self.assertEqual(len(diff['scope']),2)
