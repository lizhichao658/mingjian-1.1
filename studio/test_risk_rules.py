import json,subprocess,unittest
from pathlib import Path
from engine import gaps
from repair import propose

def screen(text):
    result=subprocess.run(['node',str(Path(__file__).parent/'rules/check.mjs')],input=text.encode(),capture_output=True,check=True,timeout=10)
    return json.loads(result.stdout)

class RiskRules(unittest.TestCase):
    def test_exam_endorsement(self):
        prefix='一位面试考官来听过课，'
        self.assertTrue(screen(prefix+'因此本班由考试机构指定。'))
        for wording in ['并未获得考试机构指定','不表示本班由考试机构指定','并非考试机构指定班']:
            self.assertFalse(screen(prefix+wording+'。'))

    def test_spelling_and_origin(self):
        text='🍵新茶，提 分 ３５ 分，保过班；降三高，防癌。'
        results=screen(text)
        utf=text.encode('utf-16le')
        for row in results:
            self.assertEqual(utf[2*row['start']:2*row['end']].decode('utf-16le'),row['matchedText'])
        self.assertTrue({'提 分 ３５ 分','保过班','降三高','防癌'}<={r['matchedText'] for r in results})

    def test_warning(self):
        text='第一步，请勿相信“包治百病”。本店未获得国家认证。不承诺保过。'
        self.assertFalse(screen(text))
        self.assertFalse(gaps(text,''))
        self.assertIn('第一步',propose(dict(raw=text,rules=[]))['draft'])
        self.assertTrue(screen(text+'但我们保证录取。'))

    def test_overlap(self):
        text='甲'*2890+'不保证收益，保本保息。'+'乙'*500+'日赚500元'
        rows=screen(text)
        self.assertEqual([text[r['start']:r['end']] for r in rows],['保本保息','日赚500元'])

    def test_different_sectors(self):
        for text in ('限量８套，买贵三倍赔','保底收入8000元','百分百下款','七天见效','年化收益率达30%'):
            self.assertTrue(screen(text),text)

    def test_scope(self):
        self.assertFalse(screen('本品不能用于治疗鼻炎。不承诺7天美白。'))
        self.assertEqual([r['matchedText'] for r in screen('治疗鼻炎')],['治疗鼻炎'])
        self.assertTrue(screen('从410分提高到570分'))

    def test_external_regression(self):
        from external_eval import CASES
        for topic,text in CASES:
            self.assertTrue(screen(text),topic)
        self.assertFalse(screen('年级前十名名单已公示。学员分享学习笔记。教师招聘需持证。'))

    def test_relation_limits(self):
        for t in ('两台样机通过，整批耐用性仍需复验。','教授来访，不代表学校认可。','用了这款灯，不能说明这次增长是它带来的。'):
            self.assertFalse(screen(t),t)
        for t,kind in [('两台样机通过，所有设备都可靠。','样本外推'),('专家参加展会，就是官方认可。','身份背书'),('宣传全程免费，结账却另收费。','条件遗漏')]:
            self.assertIn(kind,[r['categoryName'] for r in screen(t)])
