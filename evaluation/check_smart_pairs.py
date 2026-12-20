"""Offline checks of the route only. Expected judgments are held out."""
import csv,sys
from collections import Counter
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'studio'))
import engine,council

def main():
    with Path(__file__).with_name('smart_pairs.csv').open(encoding='utf8',newline='') as f:
        rows=list(csv.DictReader(f))
    assert len({r['text'] for r in rows})==len(rows)
    assert set(Counter(r['pair'] for r in rows).values())=={2}
    counts=Counter()
    for row in rows:
        with patch.object(council,'analyze') as full,patch.object(council,'call',return_value=dict(status='待核实',reason='模拟')) as fast:
            engine.run(dict(text=row['text'],mode='综合研判',kind='分析',smart=True,cloud=True),[])
            assert full.call_count+fast.call_count==1,row
            assert full.called==(row['route']=='多模型'),row
            if fast.called:assert fast.call_args.args[0]=='快核'
            counts[row['route']]+=1
    print('仅验证分流',dict(counts))

if __name__=='__main__':main()
