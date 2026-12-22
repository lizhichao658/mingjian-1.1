from unittest import TestCase
from unittest.mock import patch
from engine import run

def ask(text,**options):
    return run(dict(text=text,kind='分析',mode='综合研判',daily=True,**options),[])

class DailyTests(TestCase):
    @patch('daily.general',return_value='示例解释')
    @patch('daily.council.call')
    def test_offline(self,cloud,general):
        self.assertIn('堪培拉',ask('澳大利亚的首都是哪里？')['answer'])
        self.assertEqual(ask('彩虹是怎么形成的？')['answer'],'示例解释')
        self.assertIn('资料不足',ask('今天最新的天气预报是什么？')['answer'])
        general.assert_called_once()
        cloud.assert_not_called()

    @patch('daily.council.call',return_value={'answer':'模拟回答'})
    def test_consent_scope(self,cloud):
        item=ask('鲸鱼是鱼类吗？',cloud=True)
        self.assertEqual(item['answer'],'模拟回答')
        self.assertIn('哺乳',item['fact']['answer'])
        self.assertEqual(set(cloud.call_args.args[2]),{'问题','公开资料'})
        ask('明天是几号？',cloud=True)
        cloud.assert_called_once()

    @patch('daily.council.call',side_effect=TimeoutError())
    def test_failure(self,cloud):
        d=ask('澳大利亚的首都是哪里？',cloud=True)
        self.assertIn('堪培拉',d['answer'])
        self.assertTrue(d['notes'])
        cloud.assert_called_once()

    @patch('daily.general')
    def test_professional_mode(self,general):
        d=run(dict(text='彩虹是怎么形成的？',kind='分析',mode='综合研判'),[])
        self.assertNotIn('daily',d)
        general.assert_not_called()

    def test_whale_follow(self):
        a=ask('鲸鱼是鱼类吗？')
        for text in ('那么鲸鱼能活多久？','那它能活多久？','它们的寿命一般有多长？'):
            d=run(dict(kind='追问',mode='综合研判',text=text,daily=True),[a])
            self.assertIn('80至90年',d['answer'])
            self.assertIn('200年',d['answer'])
            self.assertEqual(len(d['cards']),2)
        self.assertNotIn('200年',ask('蓝鲸能活多少年？')['answer'])

    @patch('daily.general',return_value='模型解释')
    def test_partial_refs_do_not_block_answer(self,model):
        a=ask('鲸鱼是鱼类吗？')
        d=run(dict(kind='追问',mode='综合研判',text='鲸鱼怎么睡觉？',daily=True),[a])
        self.assertEqual(d['answer'],'模型解释')
        self.assertIn(a['text'],model.call_args.args[0])
        self.assertIn('未联网',d['notes'][-1])

    @patch('daily.council.call',return_value={'answer':'模拟追问'})
    def test_bounded_history(self,cloud):
        history=[ask('鲸鱼是鱼类吗？')]
        for t in ['鲸鱼靠什么呼吸？','鲸鱼能活多久？']:
            history.append(run(dict(kind='追问',mode='综合研判',text=t,daily=True),history))
        run(dict(kind='追问',mode='综合研判',text='为什么？',daily=True,cloud=True),history)
        self.assertEqual(len(cloud.call_args.args[2]['最近问答']),2)
        self.assertNotIn(history[0]['text'],str(cloud.call_args.args[2]))
