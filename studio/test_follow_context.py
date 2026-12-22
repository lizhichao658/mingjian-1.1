from unittest import TestCase
from unittest.mock import patch
from engine import run
from follow_context import intent

class FollowContext(TestCase):
    def send(self,text,history,kind='追问'):
        with patch('engine.local.ask',side_effect=AssertionError('unexpected model')) as ask:
            item=run(dict(text=text,kind=kind,mode='综合研判'),history)
            ask.assert_not_called()
            history.append(item)
            return item

    def test_facts(self):
        h=[]
        self.send('山东是燕赵大地',h,'分析')
        dispute=self.send('我不同意',h,'补证')
        self.assertEqual(dispute['kind'],'追问')
        self.assertIn('河北',dispute['answer'])
        self.send('鲸是鱼类吗？',h)
        why=self.send('为什么这么判断？',h)
        self.assertIn('哺乳动物',why['answer'])
        self.assertEqual(why['factRound'],2)
        self.assertNotIn('河北',why['answer'])
        self.assertIsNone(intent('为什么明天要下雨？'))

    def test_update(self):
        h=[]
        self.send('连续三年全国销量第一',h,'分析')
        self.send('浙江省单店销售额',h,'补证')
        follow=self.send('补证后有什么变化？',h)
        self.assertIn('→',follow['answer'])
        self.assertIn('范围不足',follow['answer'])
        self.assertEqual(follow['scopeRound'],1)

    def test_conflict(self):
        h=[]
        a=self.send('展馆于周一开馆',h,'分析')
        a['lookups']=[dict(query=q,rows=[dict(quote=quote,host='example.org',state=state)])
                      for q,quote,state in [('开馆','周一营业','支持'),('其他','无关材料','支持'),('开馆','周一闭馆','冲突')]]
        follow=self.send('刚才两条来源哪里矛盾？',h)
        self.assertEqual(follow['sourceLinks'],[[0,0,1],[0,2,1]])
        self.assertNotIn('无关材料',follow['answer'])
        self.assertIn('周一闭馆',follow['answer'])
        self.send('另一项核查',h,'分析')
        self.assertNotIn('周一闭馆',self.send('来源哪里矛盾？',h)['answer'])
