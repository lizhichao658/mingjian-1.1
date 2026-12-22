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

    def test_relative_followups(self):
        for stamp,query,title in [
            ('2026-12-22','那么后天呢？','后天是2026年12月24日（星期四）'),
            ('2026-12-22','那，大后天呢','大后天是2026年12月25日（星期五）'),
            ('2026-12-30','后天？','后天是2027年1月1日（星期五）'),
            ('2024-02-27','那么后天呢？','后天是2024年2月29日（星期四）'),
            ('2025-02-27','后天呢','后天是2025年3月1日（星期六）')]:
            now=datetime.fromisoformat(stamp+'T20:49:07+08:00')
            self.assertEqual(calendar_check.check(query,now,follow=True)['title'],title)
        for text in ['那么后天呢？','那明天呢？']:
            self.assertIsNone(calendar_check.check(text))
        for text in ['那么后天的天气呢？','后天开业吗','那后天的价格呢？']:
            self.assertIsNone(calendar_check.check(text,follow=True))

    def test_daily_calendar_route(self):
        with patch('calendar_check.datetime') as clock,patch('daily.general') as model,patch('daily.council.call') as cloud:
            clock.now.return_value.astimezone.return_value=datetime.fromisoformat('2026-12-22T20:49:07+08:00')
            a=engine.run(dict(text='明天是几号？',kind='分析',mode='综合研判',daily=True),[])
            for kind in ('追问','分析'):
                b=engine.run(dict(text='那么后天呢？',kind=kind,mode='综合研判',daily=True,cloud=True),[a])
                self.assertIn('2026年12月24日（星期四）',b['answer'])
                self.assertFalse(b['cloud'])
                self.assertTrue(b['fact']['calendar'])
            model.assert_not_called()
            cloud.assert_not_called()
