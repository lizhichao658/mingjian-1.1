from unittest import TestCase
from unittest.mock import patch
from PIL import Image
from source_screen import inspect_versions

class NativeOutput(TestCase):
    def examine(self,a,b,enabled=True):
        with patch('source_screen.channel',side_effect=[a,b]) as evaluate:
            result=inspect_versions(Image.new('RGB',(300,300)),enabled)
            self.assertEqual(evaluate.call_count,2)
            return result

    def test_distinct(self):
        unknown=('unknown',True)
        self.assertFalse(self.examine(unknown,unknown,False)['matched'])
        r=self.examine(unknown,unknown)
        self.assertTrue(r['matched'])
        self.assertFalse(r['sourceMatched'])
        self.assertEqual(r['level'],'binary')
        self.assertEqual(r['passes'],[False,False])

    def test_unstable(self):
        self.assertFalse(self.examine(('unknown',True),('unknown',False))['matched'])
        self.assertFalse(self.examine(('unavailable',None),('unknown',True))['matched'])

    def test_existing(self):
        self.assertTrue(self.examine(('x',True),('x',True))['sourceMatched'])
        self.assertFalse(self.examine(('x',True),('y',False))['matched'])

    def test_cross_review(self):
        from source_screen import cross_review
        for flags,raw,jpeg,expected in [
            ([True,True],.8,.94,True),([True,True],.79999,.91,False),
            ([True,True],.84,.72,False),([True,False],.92,.94,False),
            ([True,True],.96,.98,False),([True,None],.94,.94,False)]:
            row=dict(matched=False,binaryPasses=flags,state='来源未判定')
            cross_review(row,dict(raw=raw,jpeg=jpeg,high=min(raw,jpeg)>=.95))
            self.assertEqual(row['crossReview'],expected)
            self.assertFalse(row['matched'])
            self.assertEqual('联合复查' in row['state'],expected)
