from unittest import TestCase
from scene import fields,basis
from investigation import build
from origins import assessment

def pair(text,*words):
    return fields(text,[(s,[]) for s in words])

class SceneTest(TestCase):
    def test_roles(self):
        rows=pair('活动地点：南京，主讲人：林晓，活动名称：绿野行。','拍摄地：杭州','主持人：林晓','活动名称：绿野行')
        self.assertEqual([r['status'] for r in rows],['缺少图证','缺少图证','文字一致'])
        self.assertIsNone(rows[0]['index'])

    def test_ambiguous(self):
        for text in ['并非主讲人：陈林','活动地点是否为杭州？','主讲人不是林晓','活动地点：待定','原定地点：上海，现已改为苏州','摄于2025年5月']:
            self.assertFalse(pair(text,'主讲人：陈林','地点：杭州'),text)
        self.assertEqual(pair('嘉宾：张华、林晓','嘉宾：陈林')[0]['status'],'多项待核')
        self.assertEqual(pair('活动地点：南京','活动地点：南京图书馆')[0]['status'],'范围待核')
        self.assertEqual(pair('主讲人：林晓','主讲人：林晓','主讲人：李明')[0]['status'],'多项待核')

    def test_language(self):
        self.assertEqual(pair('这场活动在南京举行','地点：杭州')[0]['status'],'文字差异')
        self.assertEqual(pair('这张照片是在杭州拍的','拍摄地点：杭州')[0]['status'],'文字一致')
        self.assertEqual(pair('讲座由林晓主讲','主讲：林晓')[0]['status'],'署名一致')

    def test_alignment(self):
        words=[('主讲人：',[(.1,.1),(.3,.2)]),('陈林',[(.33,.1),(.38,.2)])]
        self.assertEqual(fields('主讲人：林晓',words)[0]['index'],1)
        self.assertEqual(fields('主讲人：林晓',[words[0],('陈林',[(.3,.5),(.4,.6)])])[0]['status'],'缺少图证')

    def test_link_and_limit(self):
        text='主讲人：林晓。主持人：林晓。'
        rows=pair(text,'主持人：林晓','主讲人：陈林')
        item=dict(text=text,raw=text,boxes=[],photo=dict(scene=rows,info={'date':''},fields=[],copies=[]))
        inv=build(item,[])
        self.assertEqual([len(c['links']) for c in inv['claims']],[1,1])
        joint=assessment(item)
        self.assertIn('主讲人',joint['headline'])
        self.assertEqual(joint['basis'][0]['level'],'识别线索')
        item['models']={'读图':{'observation':'未见人物'}}
        self.assertEqual(assessment(item)['headline'],joint['headline'])
