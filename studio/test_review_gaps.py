import unittest,json,sqlite3
from unittest.mock import patch
from facts import check
from origins import historical,reverse
from photo import preview,read
from source_screen import cross_review
from PIL import Image
import numpy as np

class ReviewGaps(unittest.TestCase):
    def test_relations(self):
        for s in ['木星其实是恒星','太阳围着地球转','澳大利亚的首都是悉尼','加拿大首都是多伦多','鲸鱼生活在水里所以是鱼类','一公斤铁比一公斤棉花重','半斤等于500克']:
            self.assertTrue(check(s)['mismatch'],s)
        for s in ['地球围绕太阳运行','太阳不绕火星公转','渥太华是加拿大的首都','一斤等于500克','一公斤铁和一公斤棉花一样重','木星其实不是恒星']:
            self.assertFalse(check(s)['mismatch'],s)
        for s in ['他说木星其实是恒星','太阳看起来围着地球转','一斤铁比两斤棉花重','古代一斤等于500克']:
            self.assertIsNone(check(s),s)

    def test_weak(self):
        for value,flags,expected in [(.49,[True,True],False),(.50,[True,True],True),(.79,[True,False],False),(.8,[True,True],False)]:
            d=dict(matched=False,binaryPasses=flags,state='')
            cross_review(d,dict(high=False,raw=.9,jpeg=value))
            self.assertEqual(d['weakReview'],expected)
            self.assertFalse(d['matched'])

    def test_crop_history(self):
        rng=np.random.default_rng(9)
        def picture():
            return Image.fromarray(rng.integers(0,255,(540,720),dtype=np.uint8)).convert('RGB')
        def item(img):
            data=preview(img)
            return dict(image=data,photo=dict(info=read(data)[1]))
        db=sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('create table rounds(seq integer primary key,created text,payload text)')
        img=picture()
        for i,p in enumerate([img,picture()]):
            db.execute('insert into rounds values(?,?,?)',(i,'2026-01-01',json.dumps(item(p))))
        hits=historical(db,item(img.crop((70,80,600,490))),2)
        self.assertEqual([r['seq'] for r in hits],[0])
        self.assertIn('geometry',hits[0])

    @patch.dict('os.environ',{'GOOGLE_CLOUD_VISION_API_KEY':'TEST'})
    @patch('origins.read')
    def test_direct_candidates(self,fetch):
        hit=dict(url='https://example.org/img.jpg')
        fetch.return_value=dict(responses=[dict(webDetection=dict(fullMatchingImages=[hit],
            visuallySimilarImages=[hit,dict(url='javascript:bad')],partialMatchingImages=[dict(url='https://example.com/img')]))])
        rows=reverse(dict(image='data:,abc'),'vision')['rows']
        self.assertEqual([r['kind'] for r in rows],['整图候选文件','局部候选文件'])
