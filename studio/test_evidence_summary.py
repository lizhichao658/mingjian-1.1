from unittest import TestCase
from provenance import limit_claim
from reassess import prepare
from evidence_summary import overview
import engine,report

def log(query,quote,state):
    return dict(query=query,summary='模拟',at='2026-12-20',rows=[dict(host='example.org',title='测试',url='https://example.org',quote=quote,state=state,reason='测试')])

class Evidence(TestCase):
    def test_repeated(self):
        first=log('营业额','1.5万元','支持')
        second=log('营业额','1.5万元','支持')
        other=log('另一家','15万元','冲突')
        current=log('营业额','15万元','冲突')
        item=dict(lookups=[first,second,other,current])
        summary=overview(item,current)
        self.assertEqual(summary['rounds'],3)
        self.assertEqual(summary['groups'][0]['refs'],[[1,1],[2,1]])
        self.assertIn('分歧',summary['verdict'])
        self.assertEqual(overview(item,first)['rounds'],1)
        self.assertEqual(len(prepare(item,current)['payload']['引文']),1)
        second['rows'][0]['state']='冲突'
        self.assertIn('不同判断',overview(item,second)['verdict'])

    def test_report(self):
        item=engine.run(dict(kind='分析',mode='综合研判',text='活动开始'),[])
        one=log('活动开始','活动已经开始','支持')
        two=log('活动开始','活动没有开始','冲突')
        item['lookups']=[one,two]
        two['plan']=prepare(item,two)
        html,_=report.markup([item])
        for word in ['来源有分歧','检索 1 [1]','检索 2 [1]']:
            self.assertIn(word,html)

    def test_coverage(self):
        for q,text,state in [
            ('全国销量第一','本店本月省内销量第一','不足'),
            ('全国销量第一','省内销量第一，不代表全国','不足'),
            ('连续三年销量领先','去年销量领先','不足'),
            ('去年增长5%','去年增长15%','不足'),
            ('累计销量10万件','累计销量10件','不足'),
            ('增长5%','公司本期增长5％','支持')]:
            r=dict(quote=text,state='支持')
            limit_claim(q,r)
            self.assertEqual(r['state'],state,text)
