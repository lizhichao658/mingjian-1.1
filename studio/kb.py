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
def search(query,allrows=False):
 with sqlite3.connect((ROOT/'resources'/'knowledge.db').as_uri()+'?mode=ro',uri=True) as db:
  rows=db.execute("select id,status,title,body,tags,url,version,vector from cards where status!='待复核' or ?",(int(allrows),)).fetchall()
 v=embed(['为这个句子生成表示以用于检索相关文章：'+query])[0]
 scores=[]
 for i,status,title,body,tags,url,ver,b in rows:
  hits=sum(w in query for w in tags.split())
  score=float(np.frombuffer(b,dtype=np.float32)@v)+min(hits,3)*.08
  scores.append((score,i,status,title,body,url,ver))
 return sorted(scores,reverse=True)[:5]

