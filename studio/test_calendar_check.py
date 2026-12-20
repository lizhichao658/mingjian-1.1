from datetime import datetime
from unittest import TestCase
from unittest.mock import patch
import calendar_check,engine

class Calendar(TestCase):
    def test_boundaries(self):
        for ref,text,expected in [
            ('2026-12-20','明天是12.21','日期相符'),
            ('2026-12-20','明天不是12.21','日期不符'),
            ('2026-12-20','明天是周一','日期相符'),
            ('2026-12-31','明天是2027-01-01','日期相符'),
            ('2026-12-31','明天是2026年1月1日','日期不符'),
            ('2024-03-01','昨天是2月29号','日期相符'),
            ('2025-02-28','明天是2.29','日期无效'),
            ('2026-12-20','请问，明天星期几？','日期解答')]:
            now=datetime.fromisoformat(ref+'T12:06:12+08:00')
            d=calendar_check.check(text,now)
            self.assertEqual(d['status'],expected,text)
            self.assertIn('UTC+08:00',d['answer'])
        for s in ['明天是12.21元','明天是12.21，店里开业','他说昨天是12.20','明天发布公告']:
            self.assertIsNone(calendar_check.check(s))

    def test_smart_and_follow_up(self):
        with patch('engine.smart_analysis') as smart,patch('engine.analyze') as analyze,patch('engine.search') as search:
            a=engine.run(dict(text='明天是12.21',mode='综合研判',kind='分析',cloud=True,smart=True),[])
            b=engine.run(dict(text='后天几号？',mode='综合研判',kind='追问',cloud=True),[a])
            for d in (a,b):
                self.assertTrue(d['fact']['calendar'])
                self.assertFalse(d['cloud'])
                self.assertIn('本机时间',d['answer'])
            smart.assert_not_called()
            analyze.assert_not_called()
            search.assert_not_called()
