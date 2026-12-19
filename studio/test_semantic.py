from unittest import TestCase
from unittest.mock import patch
from engine import run
TEXT='同桌换了这支笔就进了重点班，你也可以。'
def simulate(role,prompt,data,images):
    if role=='拆解':return dict(quote=TEXT,gap='没有排除其他学习因素',signal='因果跳跃')
    if role=='质疑':
        assert '待复核意见' not in data
        return dict(quote=TEXT,objection='成绩变化可能来自额外辅导',request='可比较的学习记录')
    return dict(assessment='个案无法证明效果',question='其他条件是否相同？',rewrite='',decision='保留')

class Semantic(TestCase):
    def check_signal(self,decision='保留',signal='因果跳跃',fail=False,cloud=True,clear=False):
        def respond(role,*args):
            if fail and role=='质疑':raise ValueError()
            value=simulate(role,*args)
            if role=='拆解':value['signal']=signal
            if decision=='驳回' and role=='质疑' and clear:
                value.update(stance='无实质疑点',objection='明确限定在个案')
            if role=='复核':
                value['decision']=decision
                if decision=='驳回' and clear:value.update(assessment='仅陈述个案',basis='同桌换了这支笔')
            return value
        with patch('council.call',side_effect=respond) as api,patch('engine.search',return_value=[]):
            item=run(dict(kind='分析',text=TEXT,mode='营销自检',cloud=cloud),[])
            return item,api.call_count

    def test_evidence(self):
        item,n=self.check_signal()
        self.assertEqual(n,3)
        self.assertFalse(item['rules'] or item['flags'])
        a=item['semantic']
        links=item['investigation']['claims'][a['index']]['links'][a['link']:]
        self.assertEqual(len(links),3)
        self.assertEqual(a['state'],'待核实')

    def test_dismiss(self):
        self.assertEqual(self.check_signal('驳回')[0]['semantic']['state'],'意见待定')
        item,n=self.check_signal('驳回',clear=True)
        self.assertFalse(item['dismissed'])
        self.assertEqual(item['semantic']['state'],'意见待定')

    def test_qualification(self):
        from council import dismissal_conflict
        critic=dict(stance='无实质疑点',objection='已有限定')
        for signal,basis in [('样本外推','仅代表这三款手机'),('因果跳跃','相关不代表因果'),
                ('身份背书','并非机构指定'),('隐含承诺','不承诺通过考试'),('条件遗漏','仅限首单')]:
            judge=dict(basis=basis,assessment='原句明确限定')
            source=dict(signal=signal,quote=basis)
            self.assertIsNone(dismissal_conflict(source,critic,judge))
            source['quote']+='，但人人都能用'
            self.assertTrue(dismissal_conflict(source,critic,judge))
        self.assertTrue(dismissal_conflict(dict(signal='因果跳跃',quote='仅限首单'),critic,judge))

    def test_explicit_limit_report(self):
        import report
        quote='本课程不承诺通过考试'
        def respond(role,*args):
            if role=='拆解':return dict(quote=quote,gap='核对承诺',signal='隐含承诺')
            if role=='质疑':return dict(quote=quote,stance='无实质疑点',objection='明确否认',request='核对原文')
            return dict(assessment='明确否认承诺',question='是否有其他承诺？',decision='驳回',basis='不承诺通过考试')
        with patch('council.call',side_effect=respond):
            item=run(dict(kind='分析',text=quote,mode='营销自检',cloud=True),[])
        self.assertTrue(item['dismissed'])
        self.assertIn('撤回依据摘录　“不承诺通过考试”',report.markup([item])[0])

    def test_missing(self):
        self.assertEqual(self.check_signal(fail=True)[0]['semantic']['state'],'复核未完成')
        self.assertEqual(self.check_signal('待定')[0]['semantic']['state'],'意见待定')

    def test_no_charge_path(self):
        self.assertEqual(self.check_signal(cloud=False)[1],0)
        self.assertEqual(self.check_signal(signal='无')[1],2)

    def test_contract(self):
        import council,json,io
        def decode(value):
            payload=json.dumps(dict(choices=[dict(message=dict(content=json.dumps(value)))]))
            with patch('council.credential',return_value='test'),patch('council.http.build_opener') as transport:
                transport.return_value.open.return_value=io.StringIO(payload)
                return council.call('拆解','signal',{'原文':TEXT})
        sample=dict(quote=TEXT,gap='待核对',signal='因果跳跃')
        self.assertEqual(decode(sample),sample)
        self.assertNotIn('signal',decode(dict(sample,signal='伪造类别')))
        with self.assertRaises(ValueError):
            decode(dict(sample,quote='虚构的原文'))

    def test_scope_limits(self):
        from council import limited_scope
        self.assertTrue(limited_scope('样本外推','这次仅测试两款，其他型号尚未验证。'))
        self.assertFalse(limited_scope('样本外推','其他型号尚未验证，但一定都能用。'))
        self.assertFalse(limited_scope('样本外推','仅供参考，但全系列通用。'))
        from investigation import ranking_claim
        self.assertFalse(ranking_claim('冠军曾到店参加活动'))
        self.assertTrue(ranking_claim('销量冠军在此展示'))
