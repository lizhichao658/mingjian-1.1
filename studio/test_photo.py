import unittest,io,base64
import numpy as np
from PIL import Image
from photo import compare,read,preview,duplicates,semantics,scan

class PhotoTest(unittest.TestCase):
    def setUp(self):
        self.pixels=np.random.default_rng(42).integers(0,256,(400,640,3),dtype=np.uint8)
        self.img=Image.fromarray(self.pixels)

    def test_equal_and_recompressed(self):
        self.assertFalse(compare(self.img,self.img)['regions'])
        for quality in (65,85,95):
            buf=io.BytesIO()
            self.img.save(buf,'JPEG',quality=quality)
            self.assertFalse(compare(self.img,Image.open(buf))['regions'])

    def test_local_change(self):
        edited=self.pixels.copy()
        edited[110:160,200:300]=255
        result=compare(Image.fromarray(edited),self.img)
        self.assertEqual(len(result['regions']),1)
        x,y,w,h=result['regions'][0]
        self.assertTrue(x<250/640<x+w and y<135/400<y+h)
        self.assertFalse(compare(self.img,self.img.crop((0,0,200,200)))['regions'])

    def test_copy(self):
        self.assertFalse(duplicates(self.img))
        self.pixels[128:192,128:192]=self.pixels[:64,:64]
        self.assertEqual(len(duplicates(Image.fromarray(self.pixels))),2)
        self.assertFalse(duplicates(Image.new('RGB',(256,256),'white')))

    def test_shifted_copy(self):
        for x,y in [(137,83),(569,335),(0,0)]:
            edited=self.pixels.copy()
            edited[y:y+64,x:x+64]=self.pixels[203:267,321:385]
            boxes=duplicates(Image.fromarray(edited))
            self.assertEqual({(round(a*640),round(b*400)) for a,b,_,_ in boxes},{(321,203),(x,y)})
            edited[y+32,x+32,1]^=1
            self.assertFalse(duplicates(Image.fromarray(edited)))

    def test_repeat_design(self):
        tile=self.pixels[:80,:80]
        self.assertEqual(len(duplicates(Image.fromarray(np.tile(tile,(2,3,1))))),2)
        self.assertFalse(duplicates(Image.fromarray(np.tile(tile[:40],(1,4,1)))))

    def test_compressed_repeat(self):
        from repeated import locate,heatmap
        source=Image.fromarray(self.pixels[:100,:160]).resize((640,400),Image.Resampling.BICUBIC)
        self.assertFalse(locate(source))
        self.assertFalse(locate(Image.new('RGB',(500,500),'white')))
        for size in (128,160):
            img=source.copy()
            img.paste(source.crop((41,55,169,183)).resize((size,size)),(364,183))
            buf=io.BytesIO()
            img.save(buf,'JPEG',quality=85)
            img=Image.open(buf).convert('RGB')
            result=locate(img)
            self.assertTrue(result)
            (a,b,c,d),(x,y,w,h)=result['regions']
            self.assertAlmostEqual((a+c/2)*640-41,((x+w/2)*640-364)*128/size,delta=5)
            self.assertAlmostEqual((b+d/2)*400-55,((y+h/2)*400-183)*128/size,delta=5)
            self.assertEqual(heatmap(img,result).size,img.size)

    def test_context(self):
        fields=semantics('标价239.00元，券后价129元，满299元',[('标价239元 券后价169元',[]),('订单满299元',[])])
        self.assertEqual([x['same'] for x in fields],[False,True,True])
        self.assertEqual(semantics('标价30元，标价50元',[('标价90元',[])]),[])

    def test_split_price(self):
        left=('券后价',[(.1,.4),(.3,.5)])
        right=('129元',[(.31,.4),(.5,.5)])
        fields=semantics('海报的券后价是169元，两张图有何差异？',[left,right])
        self.assertFalse(fields[0]['same'])
        self.assertEqual(fields[0]['index'],1)
        self.assertFalse(semantics('券后价169元',[left,('129元',[(.31,.6),(.5,.7)])]))

    def test_metadata(self):
        buf=io.BytesIO()
        self.img.save(buf,'JPEG',exif=Image.Exif())
        img,meta=read('data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode())
        self.assertEqual(len(meta['sha']),64)
        self.assertEqual(meta['format'],'JPEG')
        self.assertFalse(read(preview(img))[1]['date'])

if __name__=='__main__':unittest.main()
