import unittest,io,base64
from unittest.mock import patch
from PIL import Image,PngImagePlugin
from photo import read
from peer import probe
from declarations import declarations

class SourceTests(unittest.TestCase):
    def test_png(self):
        text=PngImagePlugin.PngInfo()
        text.add_itxt('AIGC','{"AIGC":{"Label":"2","ProduceID":"secret"}}')
        stream=io.BytesIO()
        Image.new('RGB',(320,320)).save(stream,'PNG',pnginfo=text)
        im,info=read('data:image/png;base64,'+base64.b64encode(stream.getvalue()).decode())
        self.assertIn('可能生成合成',str(info['declarations']))
        self.assertNotIn('secret',str(info))

    def test_comments(self):
        im=Image.new('RGB',(320,320))
        im.format='JPEG'
        for text in ['{"AIGC":{"Label":true}}','{"AIGC":{"Label":"1","Label":"2"}}','AI artwork','{"AIGC":{"Label":"9"}}']:
            im.info['comment']=text.encode()
            self.assertEqual(declarations(im),[])
        im.info['comment']=b'{"AIGC":{"Label":3}}'
        self.assertIn('疑似',str(declarations(im)))

    def test_xmp(self):
        im=Image.new('RGB',(320,320))
        im.info['xmp']=b'<a xmlns:i="http://iptc.org/std/Iptc4xmpExt/2008-02-29/" i:DigitalSourceType="http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia"/>'
        self.assertIn('AI 生成',str(declarations(im)))
        im.info['xmp']=b'<!DOCTYPE x>'+im.info['xmp']
        self.assertFalse(declarations(im))

    @patch('peer.tiny_score',side_effect=[.99,.94,.95,.99])
    def test_peer(self,score):
        im=Image.new('RGB',(320,320))
        self.assertIsNone(probe(im.resize((100,100))))
        self.assertFalse(probe(im)['high'])
        self.assertTrue(probe(im)['high'])
