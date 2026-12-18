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
        pair=compare(shifted,self.ref)
        self.assertFalse(pair['regions'])
        self.assertLess(pair['alignment']['overlap'],100)
        self.assertIn('heat',pair)
        shifted.paste('white',(190,110,270,190))
        pair=compare(shifted,self.ref,[('价格',[(.25,.2),(.39,.41)]),('其他',[(.5,.5),(.6,.6)])])
        self.assertEqual(pair['affected'],[0])
        self.assertEqual(len(pair['regions']),1)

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
