import unittest
from engine import coverage

class Scope(unittest.TestCase):
    def check_scope(self,proof):
        return [r['state'] for r in coverage('连续三年全国销量第一',proof)]

    def test_scope(self):
        self.assertEqual(self.check_scope(''),['待补充','待补充'])
        self.assertEqual(self.check_scope('浙江省2025 年'),['范围不足','范围不足'])
        self.assertEqual(self.check_scope('浙江省，不代表全国，连续三年'),['范围不足','待补充'])
        self.assertEqual(self.check_scope('全国2021年2023年2024年'),['待核实','范围不足'])
        self.assertEqual(self.check_scope('全国2022年2023年2024年'),['待核实','待核实'])
        self.assertEqual(coverage('全国配送',''),[])

if __name__=='__main__': unittest.main()
