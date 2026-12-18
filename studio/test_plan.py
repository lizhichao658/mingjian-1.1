import importlib.util,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch

class PlanTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        spec=importlib.util.spec_from_file_location('plan_server',Path(__file__).with_name('server.py'))
        server=importlib.util.module_from_spec(spec)
        with patch.dict(os.environ,MJ_DATA=tmp.name):
            spec.loader.exec_module(server)
        self.addCleanup(server.db.close)
        self.api=server.api
        mocked=patch.object(server,'trace')
        self.trace=mocked.start()
        self.addCleanup(mocked.stop)
        db=server.db
        data=dict(origin=0,investigation=dict(claims=[dict(quote='全国第一'),dict(quote='连续三年')]))
        db.execute('insert into rounds(chat,payload) values (?,?)',('test',json.dumps(data)))
        self.req=dict(action='lookup',chat='test',index=0,version=1,count=0,subject='青岚',claim='全国第一',query='青岚 全国第一')

    def test_duplicate_and_mismatch(self):
        self.trace.return_value=dict(query='青岚 全国第一',official=False)
        for change in [dict(query='其他'),dict(claim='其他',query='青岚 其他')]:
            with self.assertRaises(ValueError):self.api(dict(self.req,**change))
        self.assertEqual(self.api(self.req)['result']['claim'],'全国第一')
        self.assertIn('error',self.api(dict(self.req,count=1)))
        self.trace.assert_called_once()

    def test_partial_failure(self):
        self.trace.side_effect=[dict(query='青岚 全国第一'),TimeoutError]
        self.api(self.req)
        self.assertIn('error',self.api(dict(self.req,claim='连续三年',query='青岚 连续三年',count=1)))
        saved=self.api(dict(action='open',chat='test'))['items'][0]['lookups']
        self.assertEqual([log['claim'] for log in saved],['全国第一'])

    @patch('reassess.call')
    def test_confirm_and_reuse(self,model):
        self.trace.return_value=dict(query='青岚 全国第一',rows=[dict(host='example.com',quote='已核对的网页原句',state='支持')])
        self.api(self.req)
        req=dict(action='reassess',index=0,pos=0,version=1,chat='test')
        plan=self.api(req)['plan']
        with self.assertRaises(ValueError):self.api(dict(req,confirmed=True,key='wrong'))
        model.assert_not_called()
        model.return_value=dict(ids=[1],text='仅供复核')
        req.update(confirmed=True,key=plan['key'])
        self.assertEqual(self.api(req),self.api(req))
        self.assertEqual(model.call_count,2)
