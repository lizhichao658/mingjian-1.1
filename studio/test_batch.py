from unittest import TestCase
from unittest.mock import patch
from engine import run
from triage import candidates,parse_rows

QUOTES=['面试考试培训保过','这款食品抗癌','三款手机都能用，全系列都能用']
TEXT='。'.join(QUOTES)+'。'
SOURCES=[dict(quote=q,signal=s,gap=g) for q,s,g in zip(QUOTES,
    ['隐含承诺','因果跳跃','样本外推'],['缺少考试结果的依据','缺少产品与功效之间的证据','未覆盖其他型号'])]

def simulate(role,prompt,data,images):
    if role=='拆解':return dict(SOURCES[0],findings=SOURCES)
    pieces=data['片段列表']
    if role=='质疑':
        assert '拆解列表' not in data and '待复核意见' not in data
        return dict(reviews=[dict(c,objection='现有材料不足以消除疑问',request='请补充原始记录') for c in reversed(pieces)])
    return dict(reviews=[dict(c,assessment='需要进一步查验'+c['id'],question='有相关原件吗？',decision='需要核查',
        refs=[x['id'] for x in data['类比资料'][c['id']]]) for c in reversed(pieces)])

class Batch(TestCase):
    def analyze(self,api=simulate):
        with patch('council.call',side_effect=api) as call:
            item=run(dict(kind='分析',mode='营销自检',text=TEXT,cloud=True),[])
        self.assertEqual(call.call_count,3)
        return item

    def test_report(self):
        import report
        doc,_=report.markup([self.analyze()])
        section=doc.split('逐项复核与参考出处')[1]
        for i,quote in enumerate(QUOTES,1):
            row=section.split(f'Q{i} · ')[1].split('</div>')[0]
            self.assertIn(quote,row)
            self.assertIn(f'需要进一步查验Q{i}',row)
            self.assertIn(['ad-24','food-73','没有引用同项资料'][i-1],row)

    def test_sources(self):
        item=self.analyze()
        rows=item['reviews']
        self.assertEqual(len(rows),3)
        self.assertIn('ad-24',[c['id'] for c in rows[0]['cards']])
        self.assertIn('food-73',[c['id'] for c in rows[1]['cards']])
        self.assertFalse(rows[2]['cards'])
        for r in rows:
            self.assertIn(r['source']['id'],r['judge']['assessment'])
            a=r['signal']
            claim=item['investigation']['claims'][a['index']]
            self.assertIn(a['quote'],claim['links'][a['link']]['detail'])
            self.assertTrue(all(c['used'] for c in r['cards']))

    def test_invalid(self):
        def broken(role,*args):
            r=simulate(role,*args)
            if role=='复核':
                r['reviews'][2]['refs']=['food-73']
                r['reviews'][1]['quote']='并非原文'
            return r
        rows=self.analyze(broken)['reviews']
        self.assertEqual([r['signal']['state'] for r in rows],['意见待定','复核未完成','待核实'])
        self.assertFalse(any(c['used'] for c in rows[0]['cards']))

    def test_partial_response(self):
        import report
        def partial(role,*args):
            value=simulate(role,*args)
            if role=='质疑':
                value['reviews'].pop()
                value['reviews'].append(value['reviews'][1])
            if role=='复核':
                value['reviews'][1].pop('decision')
                value['reviews'][1]['assessment']='不应展示的无结论意见'
            return value
        item=self.analyze(partial)
        first,second,third=item['reviews']
        self.assertEqual(first['issues'],['质疑未采用，缺少该编号'])
        self.assertEqual(second['issues'],['质疑未采用，编号重复','复核未采用，缺少有效处置结论'])
        self.assertFalse(second['judge'])
        self.assertFalse(any(c.get('used') for c in second['cards']))
        self.assertEqual(third['issues'],[])
        self.assertEqual(third['signal']['state'],'待核实')
        doc,_=report.markup([item])
        for text in [doc,item['answer']]:
            self.assertIn('缺少有效处置结论',text)
            self.assertNotIn('不应展示的无结论意见',text)

    def test_targeted_proof(self):
        import report
        base=self.analyze()
        data=dict(kind='补证',text='材料说明',proofTarget='Q2',proofOrigin=0)
        with patch('council.call') as api:
            proof=run(data,[base])
            history=[base,proof]
            result=run(dict(kind='追问',text='Q2 还缺什么材料？'),history)
            self.assertIn('第2轮已关联，待核验',result['answer'])
            self.assertNotIn('Q1',result['answer'])
            self.assertIn('补证关联 · 第1轮 Q2',report.markup(history)[0])
            general=run(dict(kind='补证',text='通用材料'),history)
            answer=run(dict(kind='追问',text='补证进度'),history+[general])['answer']
            self.assertEqual(answer.count('尚未单独关联材料'),2)
            self.assertNotIn('第3轮',answer)
            with self.assertRaises(ValueError):run(dict(data,proofTarget='Q8'),history)
            with self.assertRaises(ValueError):run(data,history+[base])
            api.assert_not_called()

    def test_proof_reassessment(self):
        base=self.analyze()
        data=dict(kind='补证',text='补充说明',proofTarget='Q2',proofOrigin=0,cloud=True)
        def response(role,prompt,payload,images):
            if role=='拆解':
                self.assertEqual(payload['补证对应原句'],QUOTES[1])
                return dict(SOURCES[1],findings=[SOURCES[1],SOURCES[0]])
            result=simulate(role,prompt,payload,images)
            if role=='复核':result['reviews'][-1]['decision']='不确定'
            return result
        with patch('council.call',side_effect=response) as api:
            proof=run(data,[base])
            self.assertEqual(api.call_count,3)
        u=proof['proofUpdate']
        self.assertEqual((u['previous'],u['state'],u['matched']),('待核实','意见待定','Q1'))
        history=[base,proof]
        local=run(dict(data,cloud=False),history)
        self.assertEqual(local['proofUpdate']['state'],'意见待定')
        self.assertIn('当前意见待定',run(dict(kind='追问',text='Q2 补证进度'),history)['answer'])
        from record_answers import proof_update
        row=proof['reviews'][0]
        row['judge']['decision']='驳回'
        self.assertIn('冲突',proof_update(base,proof,[base])['reason'])
        row['signal']=None
        self.assertIn('人工核对',proof_update(base,proof,[base])['reason'])
        row['issues']=['错引']
        self.assertIn('未通过校验',proof_update(base,proof,[base])['reason'])
        row['source']['signal']='身份背书'
        self.assertIn('未唯一匹配',proof_update(base,proof,[base])['reason'])
        self.assertEqual(base['reviews'][1]['signal']['state'],'待核实')

    def test_conflicting_dismissals(self):
        def respond(role,*args):
            result=simulate(role,*args)
            for r in result.get('reviews',[]):
                if role=='质疑':
                    r.update(stance='仍有疑点' if r['id']=='Q1' else '无实质疑点',objection='核对原句范围')
                else:
                    r.update(decision='无需核查',basis=QUOTES[0] if r['id']=='Q2' else r['quote'],assessment='未见问题')
            return result
        item=self.analyze(respond)
        a,b,c=item['reviews']
        self.assertIn('冲突',a['issues'][0])
        self.assertIn('撤回依据',b['issues'][0])
        self.assertEqual([r['signal']['state'] for r in (a,b)],['意见待定']*2)
        self.assertEqual(c['signal']['state'],'意见待定')
        self.assertIn('限制条件',c['issues'][0])
        self.assertFalse(item['dismissed'])
        import report
        doc,_=report.markup([item])
        self.assertIn(c['issues'][0],doc)
        self.assertNotIn('撤回依据摘录',doc)
        self.assertIn(a['issues'][0],doc)
        from council import dismissal_conflict
        critic=dict(stance='无实质疑点',objection='材料证据不足')
        self.assertIn('冲突',dismissal_conflict(c['source'],critic,c['judge']))
        self.assertIn('未明确',dismissal_conflict(c['source'],{},c['judge']))

    def test_first_limited_claim_keeps_other_findings(self):
        limited=dict(quote='仅代表本次样品',signal='样本外推',gap='核对样本')
        def respond(role,*args):
            if role=='拆解':return dict(limited,findings=[limited,SOURCES[0]])
            return simulate(role,*args)
        with patch('council.call',side_effect=respond):
            item=run(dict(kind='分析',mode='营销自检',text='仅代表本次样品。面试考试培训保过。',cloud=True),[])
        self.assertEqual([r['source']['quote'] for r in item['reviews']],[QUOTES[0]])

    def test_critic_overlaps_vision(self):
        from threading import Event
        import council
        ready=Event()
        seen=[]
        def respond(role,prompt,data,images):
            if role=='读图':
                seen.append(ready.wait(2))
                return dict(observation='图片观察')
            if role=='质疑':ready.set()
            if role=='复核':seen.append(data['待复核意见']['读图']['observation'])
            return simulate(role,prompt,data,images)
        item=self.analyze()
        item.update(image='fixture',notes=[],models={})
        def timed(name,fn,*args):return fn(*args)
        with patch('council.call',side_effect=respond) as api:
            council.analyze(item,TEXT,'',timed,[])
        self.assertEqual(api.call_count,4)
        self.assertEqual(seen,[True,'图片观察'])

    def test_preview_is_transient(self):
        updates=[]
        def fail(*args):raise RuntimeError()
        with patch('council.call',side_effect=fail):
            item=run(dict(kind='分析',mode='营销自检',text=TEXT,cloud=True),[],
                     lambda name,state:updates.append((name,state)))
        snapshot=dict(updates)['_preview']
        self.assertIn('保过',str(snapshot))
        self.assertNotIn('_preview',item)
        self.assertLessEqual(len(snapshot['lines']),3)
        self.assertLess(updates.index(('_preview',snapshot)),next(i for i,(name,_) in enumerate(updates) if ' · 拆解' in name))

    def test_fallback(self):
        with patch('triage.search_many',side_effect=RuntimeError):
            item=self.analyze()
        self.assertTrue(all(not r['cards'] for r in item['reviews']))
        self.assertTrue(any('检索未完成' in s for s in item['notes']))

    def test_validation(self):
        bad=dict(SOURCES[0],quote='不存在的引语')
        self.assertEqual(candidates(dict(findings=[bad,None,SOURCES[0],*SOURCES]),TEXT),SOURCES)
        claim=dict(id='Q1',quote='同一句')
        row=dict(claim,objection='理由',request='资料')
        self.assertEqual(parse_rows(dict(reviews=[row,row]),[claim],'质疑'),{})

    def test_wire_format(self):
        import json,io
        roles=iter(['拆解','质疑','复核'])
        def respond(req,timeout):
            payload=json.loads(req.data)
            prompt,data=payload['messages'][1]['content'].split('\n待分析数据如下\n',1)
            role=next(roles)
            value=simulate(role,prompt,json.loads(data),[])
            if role=='拆解':value={'findings':value['findings']}
            return io.StringIO(json.dumps({'choices':[{'message':{'content':json.dumps(value)}}]}))
        with patch('council.credential',return_value='fake'),patch('council.http.build_opener') as transport:
            transport.return_value.open.side_effect=respond
            item=run(dict(kind='分析',mode='营销自检',text=TEXT,cloud=True),[])
            self.assertEqual(transport.return_value.open.call_count,3)
            self.assertEqual([r['signal']['state'] for r in item['reviews']],['待核实']*3)
