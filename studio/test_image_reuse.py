import unittest
from unittest.mock import patch
from PIL import Image
import engine,photo

class ImageReuse(unittest.TestCase):
    def test_same_chat_only(self):
        picture=photo.preview(Image.new('RGB',(300,300),'white'))
        other=photo.preview(Image.new('RGB',(300,300),'gray'))
        data=dict(image=picture,kind='分析',text='原文',mode='营销自检')
        main=dict(level='unknown',matched=False,state='无',binaryPasses=[False,False])
        with patch('engine._read_words',return_value=[]) as words,patch('engine._screen',return_value=main),patch('peer.probe',return_value=dict(raw=.1,jpeg=.2,high=False)):
            original=engine.run(data,[])
            again=engine.run(dict(data,text='培训保过',reference=other),[original])
            self.assertEqual(words.call_count,1)
            self.assertTrue(again['rules'])
            self.assertIn('pair',again['photo'])
            self.assertNotIn('pair',original['photo'])
            self.assertIsNot(again['photo']['detector'],original['photo']['detector'])
            engine.run(data,[])
            engine.run(dict(data,image=other),[original])
            engine.run(data,[dict(original,imageEpoch='old')])
            self.assertEqual(words.call_count,4)

    def test_retry_failed_model(self):
        data=dict(image=photo.preview(Image.new('RGB',(300,300),'white')),kind='分析',text='原文',mode='营销自检')
        with patch('engine._read_words',return_value=[]),patch('engine._screen',side_effect=RuntimeError) as screen,patch('peer.probe',return_value=dict(raw=.1,jpeg=.2,high=False)):
            original=engine.run(data,[])
            engine.run(data,[original])
            self.assertEqual(screen.call_count,2)
            self.assertTrue(any('鉴伪模型未就绪' in n for n in original['notes']))
