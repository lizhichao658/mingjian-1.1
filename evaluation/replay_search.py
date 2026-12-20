"""Apply only local evidence guards to preserved search excerpts. No new calls."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path('studio').resolve()))
from provenance import limit_claim

def main():
    records=[json.loads(line) for line in Path(__file__).with_name('auto-live-01.jsonl').read_text('utf8').splitlines()]
    rows=[r for r in records if 'rows' in r]
    assert len(rows)==4
    for row in rows:
        before=sum(r['state']=='冲突' for r in row['rows'])
        for r in row['rows']:limit_claim(row['query'],r)
        after=sum(r['state']=='冲突' for r in row['rows'])
        print(row['query'],'冲突引文',before,'→',after)
        assert after==0
        if row['query'].startswith('杭州'):
            assert any('9月23日' in r['reason'] and '9月25日' in r['reason'] for r in row['rows'])
    print('只回放历史引文，未评价新检索结果。')
if __name__=='__main__':main()
