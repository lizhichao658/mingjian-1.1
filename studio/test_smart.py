from unittest import TestCase
from unittest.mock import patch
import engine

class SmartTests(TestCase):
    def data(self,**kwargs):
        return dict(dict(kind='分析',text='雨天是不下雨的',mode='综合研判',cloud=True,smart=True),**kwargs)

    def test_short(self):
        old=engine.run(self.data(text='私人旧记录',smart=False,cloud=False),[])
        with patch('council.call',return_value=dict(status='语义矛盾',reason='模拟解释')) as call:
            item=engine.run(self.data(),[old])
            self.assertEqual(call.call_count,1)
            self.assertEqual(call.call_args.args[0],'快核')
            self.assertNotIn('私人旧记录',str(call.call_args))
            self.assertIn('模拟解释',item['answer'])
            self.assertIn('雨天',item['fact']['title'])

    def test_limits(self):
        with patch('council.call') as call:
            for options in [dict(cloud=False),dict(image='x'),dict(reference='x'),dict(kind='追问'),dict(revision=0),dict(kind='补证')]:
                with self.assertRaises(ValueError):engine.run(self.data(**options),[])
            engine.run(self.data(smart=False,cloud=False),[])
            call.assert_not_called()

    def test_complex(self):
        with patch('council.analyze') as full,patch('council.call') as call:
            engine.run(self.data(text='去年销量第一。因此所有人都会喜欢。'),[])
            full.assert_called_once()
            call.assert_not_called()

    def test_offline(self):
        with patch('council.call',side_effect=TimeoutError) as call,patch('engine.local.ask',return_value='本地模拟') as local:
            item=engine.run(self.data(text='月亮是方的吗'),[])
            self.assertEqual(item['offlineOpinion'],'本地模拟')
            self.assertFalse(item.get('models'))
            local.assert_called_once()
            call.assert_called_once()

class ReviewResponses(TestCase):
    def test_wrappers_keep_strict_checks(self):
        import json
        from council import decode_response
        from triage import parse_rows
        def parse(content):
            return decode_response(dict(choices=[dict(message=dict(content=content))]),True)
        row=dict(id='Q1',quote='三个样本',decision='不确定',assessment='证据不足',question='样本如何选择？')
        claims=[dict(id='Q1',quote='三个样本')]
        for value in (row,[row],dict(reviews=[row])):
            raw=json.dumps(value,ensure_ascii=False)
            for content in (raw,chr(96)*3+'json\n'+raw+'\n'+chr(96)*3):
                self.assertIn('Q1',parse_rows(parse(content),claims,'复核'))
        for value in ([row,row],dict(row,quote='篡改'),dict(row,id='Q2'),dict(row,decision='随意')):
            self.assertFalse(parse_rows(parse(json.dumps(value)),claims,'复核'))
        for bad in ('{}','{"reviews":{}}','not-json'):
            with self.assertRaises(ValueError):parse(bad)

    def test_safe_diagnostics(self):
        from council import failure_reason,decode_response,ResponseProblem
        from urllib.error import HTTPError
        self.assertEqual(failure_reason(HTTPError('secret',401,'secret',{},None)),'HTTP 401')
        self.assertNotIn('secret',failure_reason(ValueError('secret')))
        with self.assertRaisesRegex(ResponseProblem,'截断'):
            decode_response(dict(choices=[dict(finish_reason='length')]),True)
