import json,sqlite3,unittest
from unittest.mock import patch
from origins import image_hits,assessment,historical,reverse

def fixture():
    return dict(text='画面拍摄于2026年12月10日',image='data:image/jpeg;base64,ZmFrZQ==',
        photo=dict(info=dict(sha='same',sha1='a'*40,hash='0123456789abcdef',date=''),fields=[],copies=[]))

class Origins(unittest.TestCase):
    def test_timeline(self):
        d=fixture()
        rows=[dict(kind='视觉相似候选',title='相似',at='2001-01-01')]*5
        d['photo']['web']=[dict(rows=rows)]
        self.assertNotIn('更早',assessment(d)['headline'])
        for date in ('bad','2020-10-10','2019-05-01'):
            rows.append(dict(kind='文件指纹匹配',title='同文件',at=date))
        self.assertIn('2019-05-01',assessment(d)['facts'][0][1])

    def test_geometry(self):
        from origins import verify_candidate
        from photo import preview,read
        import numpy as np
        from PIL import Image
        rng=np.random.default_rng(42)
        def sample():return Image.fromarray(rng.integers(0,255,(520,640),dtype=np.uint8)).convert('RGB')
        img=sample()
        d=fixture()
        d['image']=preview(img)
        d['photo']['info']=read(d['image'])[1]
        check=lambda src:verify_candidate(d,src)['label']
        self.assertIn('SHA-256',check(d['image']))
        self.assertIn('局部几何',check(preview(img.crop((40,20,510,470)).resize((410,393)))))
        for other in (sample(),Image.new('RGB',(300,300))):
            self.assertIn('未找到',check(preview(other)))

    def test_date_context(self):
        d=fixture()
        d['photo']['web']=[dict(rows=[dict(title='样例',kind='同文件',at='2010-03-14T00:00:00Z')])]
        self.assertIn('更早',assessment(d)['headline'])
        for d['text'] in ['发布于2026年12月10日，拍摄日期未知','拍摄于2026年12月10日还是2010年3月14日','拍摄于2026年13月31日']:
            self.assertNotIn('更早',assessment(d)['headline'])

    def test_only_tool_results(self):
        message=dict(type='message',text='已找到 https://example.com/invented')
        tool=dict(type='image_search_call',status='completed',output='[]')
        self.assertEqual(image_hits(dict(output=[message,tool])),[])
        with self.assertRaises(ValueError):image_hits(dict(output=[message]))
        hit=dict(title='Example',url='https://thumb.wikimedia.org/wikipedia/commons/thumb/a/a9/Example.jpg/320px-Example.jpg')
        tool['output']=json.dumps([hit,hit,dict(url='javascript:bad')])
        rows=image_hits(dict(output=[message,tool]))
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['filePage'],'https://commons.wikimedia.org/wiki/File:Example.jpg')

    def test_models_do_not_decide(self):
        d=fixture()
        headline=assessment(d)['headline']
        d['photo']['detector']=dict(state='生成特征较强')
        self.assertEqual(assessment(d)['headline'],headline)
        d['photo']['fields']=[dict(name='价格',text='129',ocr='169',same=False)]
        self.assertIn('差异',assessment(d)['headline'])

    def test_history(self):
        db=sqlite3.connect(':memory:')
        db.execute('create table rounds(seq integer primary key,created text,payload text)')
        d=fixture()
        for i in range(3):db.execute("insert into rounds values(?,?,?)",(i,'2026-01-01',json.dumps(d)))
        self.assertEqual([r['seq'] for r in historical(db,d,1)],[0])
        d['photo']['info']['sha']='other'
        self.assertFalse(historical(db,d,1)[0]['exact'])
        db.close()

    @patch('origins.read')
    def test_network_boundary(self,read):
        d=fixture()
        read.return_value={'query':{'allimages':[]}}
        reverse(d,'commons')
        self.assertIsNone(read.call_args.args[0].data)
        self.assertNotIn('ZmFrZQ',read.call_args.args[0].full_url)
        read.return_value={'responses':[{'webDetection':{'pagesWithMatchingImages':[
            dict(url='https://example.com/image',partialMatchingImages=[{}]),dict(url='javascript:bad')]}}]}
        with patch.dict('os.environ',{'GOOGLE_CLOUD_VISION_API_KEY':'TEST'}):
            r=reverse(d,'vision')
            self.assertEqual([i['kind'] for i in r['rows']],['局部匹配'])
            self.assertNotIn('2026',read.call_args.args[0].data.decode())

if __name__=='__main__':unittest.main()
