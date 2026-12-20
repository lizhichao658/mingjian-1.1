from unittest import TestCase
from unittest.mock import patch
from engine import run
from geography import check
import report

class Geography(TestCase):
    def test_real_dialog(self):
        with patch('engine.local.ask',side_effect=AssertionError),patch('engine.search') as lookup:
            a=run(dict(kind='分析',text='山东是燕赵大地',mode='综合研判'),[])
            b=run(dict(kind='补证',text='燕赵大地是哪里？',mode='综合研判'),[a])
            lookup.assert_not_called()
        self.assertIn('不准确',a['answer'])
        self.assertIn('齐鲁大地',a['answer'])
        self.assertEqual(a['investigation']['claims'][0]['status'],'有差异')
        self.assertEqual(b['kind'],'追问')
        self.assertIn('河北',b['answer'])
        self.assertEqual([c['id'] for c in b['cards']],['地理·河北'])
        doc,_=report.markup([a,b])
        self.assertIn('wenwu.hebei.gov.cn',doc)
        self.assertIn('sdxc.gov.cn',doc)

    def test_variations(self):
        for q in ['河北省又称“燕赵大地”。','齐鲁大地是山东吗？','请问，燕赵大地指的是哪个省？','山东省被称为什么大地？']:
            self.assertFalse(check(q)['mismatch'])
        self.assertTrue(check('齐鲁大地指的是河北')['mismatch'])
        for q in ['山东不是燕赵大地','古代燕赵大地是否包括山东北部？','他说山东是燕赵大地，这是错误的。']:
            self.assertIsNone(check(q))

    def test_no_unrelated_results(self):
        d=run(dict(kind='分析',text='北京是某虚构国的首都',mode='综合研判'),[])
        self.assertIn('尚未核实',d['answer'])
        self.assertFalse(d['cards'])
