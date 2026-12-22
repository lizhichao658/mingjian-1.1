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
def article_key(text):
 text=re.sub(r'[《》\s]','',text).removeprefix('中华人民共和国')
 match=re.fullmatch(r'(.+?)第([0-9一二三四五六七八九十]{1,3})条',text)
 if not match:return None
 name,n=match.groups()
 name={'消保法':'消费者权益保护法','电商法':'电子商务法','消法':'消费者权益保护法'}.get(name,name)
 if n.isdigit():return name,int(n)
 if not re.fullmatch('[一二三四五六七八九]?十[一二三四五六七八九]?|[一二三四五六七八九]',n):return None
 digits='零一二三四五六七八九'
 if '十' not in n:return name,digits.index(n)
 tens,ones=n.split('十')
 return name,10*digits.index(tens or '一')+digits.index(ones or '零')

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
   wanted=article_key(query) if browse else None
   for (i,status,title,body,tags,url,ver,_),similarity in zip(rows,similarities):
    if wanted and (status!="已核对条文" or article_key(title)!=wanted):continue
    hits=sum(w in query for w in tags.split())
    if not browse and i.startswith('rum25-') and not hits:continue
    if not browse and i in ('food-75','food-78','food-79') and not re.search('保健|蓝帽|代替药物|替代药物|适宜人群|功效成分',query):continue
    if not browse and i=='food-80' and not re.search('特医|特殊医学',query):continue
    if status=='常识资料' and not browse:
        if not hits:continue
        if title.startswith('NASA · ') and not (tags.split()[0] in query or ('月球' in tags and '月亮' in query)):continue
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
