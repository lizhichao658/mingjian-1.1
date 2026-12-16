import unittest
from unittest.mock import patch
from provenance import trace,extract,category,limit_claim

class TestSources(unittest.TestCase):
    def test_dates(self):
        for quote,want in [('2024年2月3日大会将在杭州举行','不足'),('大会2月3日在杭州举行','不足'),('2024年2月3日大会在杭州举行','支持')]:
            row=dict(state='支持',quote=quote)
            limit_claim('大会于2024年2月3日举行',row)
            self.assertEqual(row['state'],want)

    @patch('provenance.judge',return_value=[])
    @patch('provenance.search_web')
    def test_counter(self,search,judge):
        body=''.join(str(i) for i in range(200))
        first=dict(url='https://a.example.org',content=body)
        search.side_effect=[[first],[dict(url='https://b.example.org',content='转载'+body)]]
        d=trace('新闻摘要',counter=True)
        self.assertEqual(len(d['rows']),1)
        self.assertIn('合并',d['note'])
        self.assertEqual(search.call_count,2)
        self.assertIn('澄清',search.call_args.args[0])
        self.assertEqual(judge.call_args.args[0],'新闻摘要')

    def test_hosts(self):
        rows=[dict(url='https://'+host,content=host) for host in ('gov.cn.example.com','www.gov.cn','big5.www.gov.cn')]
        self.assertEqual(len(extract(rows,True)),1)
        self.assertIsNone(category('javascript:123'))
        self.assertIsNone(category('https://fake.gov.cn@invalid.com'))

    @patch('provenance.judge')
    @patch('provenance.search_web')
    def test_quotes(self,search,judge):
        a='活动公告显示本次展览在周三举行。'
        b='发布方确认本次展览改在周四举行。'
        search.return_value=[dict(url='https://a.example.com',content=a),dict(url='https://b.example.com',content=b)]
        judge.return_value=[dict(id=0,state='支持',quote=a,reason='原文'),dict(id=1,state='冲突',quote=b,reason='更正')]
        self.assertIn('分歧',trace('展览在周三举行')['summary'])
        judge.return_value[0]['quote']='不存在的引文，不能作为依据。'
        self.assertNotIn('支持',[r['state'] for r in trace('展览在周三举行')['rows']])
        judge.side_effect=TimeoutError
        self.assertTrue(all(r['state']=='线索' for r in trace('测试')['rows']))
        search.return_value=[]
        self.assertEqual(trace('测试')['rows'],[])

if __name__=='__main__':unittest.main()
