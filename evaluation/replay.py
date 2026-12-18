# Replay saved structured responses only. Updated prompts are not exercised.
from run import measure,score,patch,council,Path,json,sys
def replay(row):
    def cached(role,*args):
        return row['models'][role].copy()
    with patch.object(council,'call',cached):
        return dict(row,**measure(row['text'],True))
if __name__=='__main__':
    src=json.loads(Path(sys.argv[1]).read_text(encoding='utf8'))
    rows=[replay(r) for r in src['details']]
    with Path(sys.argv[2]).open('x',encoding='utf8') as f:
        json.dump(dict(kind='离线回放，未验证新提示词',calls=0,details=rows,scores=score(rows)),f,ensure_ascii=False,indent=2)
    for r in rows:print(r['pair'],r['label'],r['state'],r['combined'])
