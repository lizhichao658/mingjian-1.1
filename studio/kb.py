from intent import concepts
from pathlib import Path
import sqlite3,json,sys,os,re
import numpy as np
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,os.getenv('MJ_HOME','D:/MingJianAI'))
import local
def embed(texts):
 t,s=local.encoder()
 items=t.encode_batch(texts)
 a={k:np.array([getattr(i,v) for i in items],dtype=np.int64) for k,v in [('input_ids','ids'),('attention_mask','attention_mask'),('token_type_ids','type_ids')]}
 x=s.run(None,{i.name:a[i.name] for i in s.get_inputs()})[0][:,0,:].copy()
 return x/np.linalg.norm(x,axis=1,keepdims=True)
def search_many(queries,allrows=False,*,browse=False):
 if not queries:return []
 from contextlib import closing
 with closing(sqlite3.connect((ROOT/'resources'/'knowledge.db').as_uri()+'?mode=ro',uri=True)) as db:
  rows=db.execute("select id,status,title,body,tags,url,version,vector from cards where status!='待复核' or ?",(int(allrows),)).fetchall()
 if not rows:raise ValueError('empty knowledge base')
 matrix=np.stack([np.frombuffer(r[-1],dtype=np.float32) for r in rows])
 groups=[]
 for start in range(0,len(queries),6):
  batch=queries[start:start+6]
  expanded=[concepts(q) for q in batch]
  vectors=embed(['为这个句子生成表示以用于检索相关文章：'+(' '.join(words)+' ' if words else '')+q for q,words in zip(batch,expanded)])
  for query,words,similarities in zip(batch,expanded,vectors@matrix.T):
   scores=[]
   for (i,status,title,body,tags,url,ver,_),similarity in zip(rows,similarities):
    hits=sum(w in query for w in tags.split())
    if status=='常识资料' and not browse:
        if not hits:continue
        if i.startswith('常识·换算') and '换算' not in query:continue
        if i.startswith('常识·鲸类') and '鲸' not in query:continue
        if '首都' in tags and '首都' in query and tags.split()[0] not in query and query!='首都':continue
    related=sum(word in title or word in tags.split() for word in words)
    score=float(similarity)+min(hits,3)*.08+min(related,3)*.09
    scores.append((score,i,status,title,body,url,ver))
   groups.append(sorted(scores,reverse=True)[:5])
 return groups

def search(query,allrows=False,*,browse=False):
 return search_many([query],allrows,browse=browse)[0]
