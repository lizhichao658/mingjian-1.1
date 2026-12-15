import tempfile,os,base64
with tempfile.TemporaryDirectory() as tmp:
    os.environ['MJ_DATA']=tmp
    from server import api,db,ROOT
    def send(kind,text,file=None,items=[],chat='',mode='营销自检'):
        image='data:image/png;base64,'+base64.b64encode((ROOT/'web'/file).read_bytes()).decode() if file else ''
        return api(dict(action='send',chat=chat,version=len(items),kind=kind,mode=mode,text=text,image=image))
    a=send('分析','这张海报有风险吗？','tea.png')
    print(a['items'][0]['raw'])
    assert '还差 60 元' in a['items'][0]['answer']
    from engine import gaps
    assert not any('还差' in x for x in gaps('标价320元券后满299元',''))
    b=send('补证','','proof.png',**a)
    print(b['items'][-1]['answer'])
    assert '全国' in b['items'][-1]['answer'] and '逐年' in b['items'][-1]['answer']
    q=send('追问','这份材料能证明全国排名吗？',**b)
    print(q['items'][-1]['answer'][:150])
    assert api(dict(action='open',chat=q['chat']))==q
    assert len(api(dict(action='list')))==1
    api(dict(action='delete',chat=q['chat']))
    assert not api(dict(action='list'))
    d=send('分析','照片日期对得上吗？','date.png',mode='新闻核验')['items'][0]
    print(d['raw'],d['flags'])
    assert len(d['news']['cam'])==8
    db.close()
    print('PASS')
