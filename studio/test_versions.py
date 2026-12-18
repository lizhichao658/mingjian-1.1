import unittest
from unittest.mock import Mock
from version_history import versions,filename,dayof
from origins import assessment
from test_origins import fixture

class VersionChecks(unittest.TestCase):
    def query(self,d):
        rows=[dict(timestamp='2020-05-03T05:02:01Z',sha1='a'*40),
              dict(timestamp='2012-05-03T12:00:00Z',sha1='b'*40),
              dict(timestamp='2020-05-03T01:00:00Z',sha1='a'*40),
              dict(timestamp='2020-02-30T00:00:00Z',sha1='a'*40)]
        read=Mock(return_value={'continue':{},'query':{'pages':{'1':dict(ns=6,title='File:Sample.jpg',imageinfo=rows)}}})
        log=versions(d,'https://commons.wikimedia.org/wiki/File:Sample.jpg?foo=private',read)
        req=read.call_args.args[0]
        self.assertIsNone(req.data)
        self.assertNotIn('private',req.full_url)
        self.assertNotIn('a'*40,req.full_url)
        self.assertTrue(log['truncated'])
        self.assertEqual(len(log['rows']),3)
        d['photo']['web']=[log,log]
        return assessment(d)

    def test_old_file(self):
        d=fixture()
        d['text']='实拍于2024-03-01'
        r=self.query(d)
        self.assertIn('2020-05-03',r['facts'][0][1])
        self.assertEqual(len(r['timeline']),4)
        self.assertEqual(r['timeline'][1]['utc'],'01:00:00')
        self.assertIn('更早',r['headline'])

    def test_disputed_and_boundary(self):
        for text in ['是否拍摄于2024/03/01？','并非摄于2024年3月1日','摄于2020年5月4日','摄于2020年2月30日']:
            d=fixture()
            d['text']=text
            self.assertNotIn('更早',self.query(d)['headline'])

    def test_unrelated(self):
        d=fixture()
        d['photo']['info']['sha1']='c'*40
        self.assertNotIn('更早',self.query(d)['headline'])
        self.assertIsNone(dayof('not a date'))

    def test_input(self):
        self.assertEqual(filename('File:A B.jpg'),'A_B.jpg')
        for name in ['https://example.org/wiki/File:Foo.jpg','A.jpg|File:B.jpg','../x.png','https://commons.wikimedia.org/wiki/File:a%7Cb.jpg','']:
            with self.assertRaises(ValueError):filename(name)
