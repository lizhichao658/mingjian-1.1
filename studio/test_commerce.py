from unittest import TestCase
from kb import search,search_many
from extend_commerce import entries
from triage import references

class Commerce(TestCase):
    def test_article(self):
        rows=list(entries())
        for rec,hits in zip(rows,search_many([r[2] for r in rows],browse=True),strict=True):
            self.assertEqual([r[1] for r in hits],[rec[0]])
        for query,key in [('电商法第十七条','ec-17'),('《中华人民共和国食品安全法》第七十三条','food-73'),('消保法第25条','cr-25')]:
            self.assertEqual([h[1] for h in search(query,browse=True)],[key])
        self.assertEqual(search('电商法第999条',browse=True),[])

    def test_scenarios(self):
        cases={'平台删除差评':'ec-39','商家要求先刷单再编造评价':'ec-17','购买时默认勾选运费险':'ec-19',
               '预付卡充值退款':'cr-53','退一赔三':'cr-55','商家失联平台赔偿':'cr-44',
               '食品广告宣称治病':'food-73','保健食品广告可以替代药物':'food-79','网购定制商品七天无理由退货':'cr-25'}
        for key,hits in zip(cases.values(),search_many(list(cases)),strict=True):
            self.assertIn(key,[r[1] for r in hits[:3]])
            self.assertTrue(all(r[2]!='待复核' for r in hits))
        self.assertEqual(references([dict(id='Q1',quote='平台删除差评')])['Q1'][0]['id'],'ec-39')
        general=[r[1] for r in search('这款食品抗癌')]
        self.assertIn('food-73',general)
        self.assertIn('ad-17',general)
        self.assertTrue(set(general).isdisjoint({'food-75','food-78','food-79','food-80'}))
