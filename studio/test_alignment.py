import unittest
import numpy as np
from PIL import Image
from photo import compare
from origins import assessment

class Alignment(unittest.TestCase):
    def setUp(self):
        self.ref=Image.fromarray(np.random.default_rng(7).integers(0,256,(480,720,3),dtype='uint8'))

    def test_translate_with_mask(self):
        shifted=Image.new('RGB',self.ref.size,'white')
        shifted.paste(self.ref,(42,20))
        pair=compare(shifted,self.ref,textures=[[0,0,.05,.05]])
        self.assertIsNone(pair['textureChecks'][0]['percent'])
        self.assertFalse(pair['textureChecks'][0]['flagged'])
        self.assertFalse(pair['regions'])
        self.assertLess(pair['alignment']['overlap'],100)
        self.assertIn('heat',pair)
        shifted.paste('white',(190,110,270,190))
        pair=compare(shifted,self.ref,[('价格',[(.25,.2),(.39,.41)]),('其他',[(.5,.5),(.6,.6)])])
        self.assertEqual(pair['affected'],[0])
        self.assertEqual(len(pair['regions']),1)

    def test_texture_comparison(self):
        img=self.ref.copy()
        img.paste(img.crop((32,32,96,96)),(320,192))
        regions=[[x/720,y/480,64/720,64/480] for x,y in [(32,32),(320,192)]]
        pair=compare(img,self.ref,textures=regions)
        a,b=pair['textureChecks']
        self.assertFalse(a['flagged'])
        self.assertTrue(b['flagged'])
        self.assertEqual(b['usable'],4096)
        p=dict(info={'date':''},fields=[],copies=regions,pair=pair)
        item=dict(photo=p,text='拍摄于2025年4月3日')
        result=assessment(item)
        self.assertIn('纹理框',result['headline'])
        self.assertIn('B 框',dict(result['facts'])['纹理对照'])
        p['web']=[dict(provider='versions',rows=[dict(kind='文件指纹匹配',title='历史文件',at='2024-01-01')])]
        self.assertIn('优先核对拍摄日期',assessment(item)['headline'])
        self.assertIn('纹理对照',dict(assessment(item)['facts']))

    def test_texture_background(self):
        img=self.ref.copy()
        img.paste('white',(50,50,220,58))
        img.paste('white',(50,50,58,220))
        result=compare(img,self.ref,textures=[[100/720,100/480,64/720,64/480]])
        self.assertTrue(result['regions'])
        self.assertEqual(result['textureChecks'][0]['changed'],0)

    def test_unrelated(self):
        other=Image.fromarray(np.random.default_rng(13).integers(0,256,(480,720,3),dtype='uint8'))
        self.assertNotIn('heat',compare(other,self.ref))
        self.assertNotIn('alignment',compare(self.ref,self.ref.crop((100,50,320,300))))

    def test_combined(self):
        p=dict(info={'date':''},fields=[dict(name='价格',text='29',ocr='39',same=False,changedArea=True)],
               copies=[],detector=dict(model='RAIW v12',matched=False,level='unknown'),peer=dict(high=True))
        result=assessment(dict(photo=p,text='价格'))
        self.assertIn('识别框',result['headline'])
        self.assertIn('只有一个模型',dict(result['facts'])['双模型'])
