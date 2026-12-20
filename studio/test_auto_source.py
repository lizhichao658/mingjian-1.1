from unittest import TestCase
from unittest.mock import patch
from auto_source import enrich

class Automatic(TestCase):
    query='星海展馆于2026年5月1日开幕'
    request=dict(smart=True,cloud=True,autoSource=True)
    def item(self,**kw):
        return dict(dict(kind='分析',text=self.query,models={'快核':{'status':'待核实'}}),**kw)

    def test_consent(self):
        with patch('auto_source.trace') as search:
            for key in self.request:
                enrich({**self.request,key:False},self.item(),[])
            for changes in [dict(kind='追问'),dict(image='x'),dict(fact={'title':'已核对'}),
                            dict(text='昨天星海展馆开幕'),dict(text='联系电话 130 1234 5678'),
                            dict(models={'快核':{'status':'符合常识'}}),dict(models={})]:
                enrich(self.request,self.item(**changes),[])
            enrich(self.request,self.item(),[dict(lookups=[dict(query=self.query)])])
            search.assert_not_called()

    def test_date_and_quote(self):
        for body,quote,state in [
            ('星海展馆已于本周开幕迎客','星海展馆已于本周开幕迎客','不足'),
            ('星海展馆于2026-05-01开幕','星海展馆于2026-05-01开幕','支持'),
            ('星海展馆计划于2026年5月1日开幕','星海展馆计划于2026年5月1日开幕','不足'),
            ('星海展馆其他公告',self.query,'线索')]:
            row=dict(url='https://example.org/news',date='2026-05-01',content=body)
            with patch('provenance.search_web',return_value=[row]) as web,patch('provenance.judge',return_value=[dict(id=0,quote=quote,state='支持',reason='模拟')]) as judge:
                item=self.item()
                enrich(self.request,item,[])
                web.assert_called_once_with(self.query)
                judge.assert_called_once()
                self.assertEqual(item['lookups'][0]['rows'][0]['state'],state)
                self.assertTrue(item['lookups'][0]['automatic'])

    def test_failure(self):
        with patch('auto_source.trace',side_effect=TimeoutError) as search:
            item=self.item(answer='原始意见')
            enrich(self.request,item,[])
            self.assertEqual(item['answer'],'原始意见')
            self.assertIn('未完成',item['sourceHint'])
            search.assert_called_once()
