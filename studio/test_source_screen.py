import csv,unittest
from unittest.mock import patch
from source_screen import refine
from pathlib import Path
from source_screen import decide,detect
from PIL import Image

class SelectiveScreen(unittest.TestCase):
    def test_abstain(self):
        for a,b in [('unknown','unknown'),('unknown','flux'),('flux','unknown'),('google','flux')]:
            self.assertFalse(decide(a,b)['matched'])
        self.assertTrue(decide('flux','flux')['matched'])

    def test_missing_features(self):
        self.assertFalse(decide('unavailable','unavailable')['matched'])
        self.assertEqual(detect(Image.new('RGB',(256,128)),[])['passes'],[None,None])

    @patch('source_screen.compressed',return_value='flux')
    def test_conditional(self,predict):
        for pair in [('flux','flux'),('unknown','unknown'),('flux','unknown'),('unavailable','flux')]:
            refine(None,*pair)
        predict.assert_not_called()
        out=refine(None,'unknown','flux')
        predict.assert_called_once_with(None,65)
        self.assertEqual(out['level'],'compression')
        self.assertFalse(out['matched'])
        self.assertEqual(out['passes'],[False,True,True])
        self.assertEqual(refine(None,'unknown','google')['level'],'unknown')

    @patch('source_screen.compressed',side_effect=RuntimeError)
    def test_partial_failure(self,predict):
        out=refine(None,'unknown','flux')
        self.assertEqual(out['passes'],[False,True,None])
        self.assertFalse(out['matched'])

    def test_saved_predictions(self):
        def rows(filename):
            with Path(__file__).with_name(filename+'.csv').open() as f:return list(csv.DictReader(f))
        samples=rows('openfake60')+rows('openfake_holdout60')+rows('openfake_blind60')
        predictions=rows('source120')+rows('source_blind60')
        self.assertEqual(len({x['sha256'] for x in samples}),180)
        self.assertEqual(len(predictions),180)
        for sample,r in zip(samples,predictions):
            self.assertEqual((sample['index'],sample['label']),(r['index'],r['label']))
            self.assertEqual(decide(r['raw'],r['jpeg75'])['matched'],r['stable']=='True')

if __name__=='__main__':unittest.main()
