function workflowOutput(d,task){
 if(!task.ok)return ['此步骤未完成，未采用其输出。',...(d.notes||[])]
 const name=task.name,role=name.split(' · ')[1]
 if(d.reviews?.length){
  if(role==='拆解')return d.reviews.map(r=>r.source.id+' · '+r.source.signal+'　“'+r.source.quote+'”　'+r.source.gap)
  if(role==='质疑')return d.reviews.map(r=>r.source.id+' · '+(r.critic?r.critic.objection+'　需补充 '+r.critic.request:'未取得通过校验的质疑'))
  if(role==='复核')return d.reviews.map(r=>r.source.id+' · '+(r.signal?.state||'已驳回')+'　'+(r.judge?.assessment||'复核缺失')+'　参考 '+(r.cards.filter(x=>x.used).map(x=>x.title).join('、')||'无'))
  if(name==='按疑点检索法规与案例')return d.reviews.map(r=>r.source.id+' · '+(r.cards.map(x=>x.id+' '+x.title).join('、')||'无匹配资料'))
 }
 if(name==='核对已保存记录'&&d.recordAnswer)return [d.answer]
 const model=d.models?.[role]
 if(model){
  const labels={status:'初判',reason:'理由',quote:'原文片段',gap:'证据缺口',objection:'独立质疑',request:'补证需求',observation:'可见内容',assessment:'复核意见',question:'下一步',rewrite:'建议改写',answer:'回答'}
  return Object.entries(model).filter(([,v])=>v).map(([k,v])=>(labels[k]||k)+'　'+v)
 }
 if(name==='图中文字识别')return (d.boxes||[]).map(([word])=>word)
 if(name==='图片核验')return [d.photo?.pair?.status,...(d.photo?.fields||[]).map(f=>f.name+' · 文字 '+f.text+' / 图中 '+f.ocr),...(d.photo?.info?.declarations||[])].filter(Boolean)
 if(name==='PE Tiny 辅助筛查'&&d.photo?.peer)return ['中心裁剪 '+d.photo.peer.raw+'　JPEG 75 '+d.photo.peer.jpeg,'辅助分数不能单独判定真实或生成。']
 if(name.includes('生成特征'))return [d.photo?.detector?.state].filter(Boolean)
 if(name==='知识库检索')return (d.cards||[]).map(c=>c.title)
 if(name==='选择核验方向')return [d.route.direction,d.route.reason]
 if(name==='新闻模型')return ['模型风险分 '+(d.news.score*100).toFixed(2)+'%，需结合原始材料核对。']
 if(name==='范围与条件比对')return d.flags.filter(t=>!t.startsWith('图文核对｜'))
 if(name==='言合规则')return d.rules.map(r=>r.matchedText+' · '+r.suggestion)
 if(name==='拆解主张与关联证据')return d.investigation.claims.map(c=>c.status+'　'+c.quote)
 if(name==='按主题查找核验资料')return d.investigation.claims.flatMap(c=>(c.guides||[]).map(g=>g.title))
 if(name==='本地问答')return [d.answer]
 return []
}
function showWorkflow(n){
 const hasInput=role=>d.models?.[role]||(role==='质疑'&&d.reviews?.some(r=>r.critic))
 const d=items[n],dialog=el('workflow'),list=el('wfList'),panel=el('wfDetail')
 const timed=d.trace.every(t=>Number.isFinite(t.startMs)&&Number.isFinite(t.endMs))
 const tasks=d.trace.slice()
 if(timed)tasks.sort((a,b)=>a.startMs-b.startMs)
 const span=Math.max(1,...tasks.map(t=>t.endMs||0))
 const duration=ms=>ms<1000?ms+' ms':(ms/1000).toFixed(2)+' 秒'
 const remote=t=>/ · (拆解|复核|读图|质疑|追问)$/.test(t.name)
 const missed=tasks.filter(t=>!t.ok).length
 el('wfTitle').textContent='协作记录　/　第 '+(n+1)+' 轮'
 el('wfStats').textContent='本轮分析　'+tasks.filter(t=>!remote(t)).length+' 个本地步骤　·　'+tasks.filter(remote).length+' 次云端调用　·　'+missed+' 项未完成　'+(timed?'｜　记录跨度 '+duration(span):'｜　历史记录按完成顺序展示')
 list.replaceChildren()
 const entries=[]
 function add(title,caption,rows,t,action){
  const idx=entries.length
  const b=button(list,'',()=>select(idx))
  const failed=t&&!t.ok
  b.className='wfTask'+(failed?' wfFailed':'')
  b.innerHTML='<span>'+(failed?'!':String(idx+1).padStart(2,'0'))+'</span><strong>'+esc(title)+'</strong><small>'+esc(caption)+'</small>'
  if(timed&&t){
   const track=document.createElement('div'),bar=document.createElement('div')
   track.className='wfTrack'
   bar.style.marginLeft=100*t.startMs/span+'%'
   bar.style.width=100*(t.endMs-t.startMs)/span+'%'
   track.append(bar);b.append(track)
  }
  entries.push({b,title,caption,rows,t,action})
 }
 function select(idx){
  entries.forEach(({b},i)=>b.setAttribute('aria-pressed',String(i===idx)))
  const {title,caption,rows,t,action}=entries[idx]
  panel.innerHTML='<small>'+esc(caption)+'</small><h3>'+esc(title)+'</h3>'
  if(timed&&t){
   const overlap=tasks.filter(k=>k!==t&&Math.max(k.startMs,t.startMs)<Math.min(k.endMs,t.endMs))
   panel.insertAdjacentHTML('beforeend','<div class="wfTime">开始 +'+duration(t.startMs)+'　结束 +'+duration(t.endMs)+(overlap.length?'<br>同期执行 · '+esc(overlap.map(k=>k.name).join('、')):'')+'</div>')
  }
  for(const line of rows.length?rows:['此步骤没有单独的输出条目。']){
   const p=document.createElement('p');p.textContent=line;panel.append(p)
  }
  if(t?.ok&&t.name.endsWith(' · 复核')){
   for(const role of ['拆解','读图','质疑']){
    const source=tasks.findIndex(task=>task.ok&&task.name.endsWith(' · '+role))
    if(source>=0&&hasInput(role))button(panel,'回看'+role,()=>{
     select(source)
     entries[source].b.scrollIntoView({block:'nearest',inline:'nearest'})
     entries[source].b.focus({preventScroll:true})
    })
   }
  }
  if(action)action(panel)
  panel.scrollTop=0
 }
 for(const t of tasks){
  const role=t.name.split(' · ')[1]
  let rows=workflowOutput(d,t)
  const warnings=(d.reviews||[]).flatMap(r=>(r.issues||[])
   .filter(msg=>role==='复核'||(role==='质疑'&&msg.startsWith('质疑')))
   .map(msg=>r.source.id+' · '+msg))
  rows=[...warnings,...rows]
  if(role==='复核'&&t.ok){
   const inputs=['拆解','读图','质疑'].filter(hasInput)
   if(inputs.length)rows=['收到的模型意见　'+inputs.join('、'),...rows]
  }
  add(t.name,(remote(t)?'云端':'本地')+' · '+(t.ok?(warnings.length?'有校验提示':'完成'):'未完成')+' · '+duration(t.ms),rows,t,container=>{
   if(t.ok&&d.investigation?.claims.length)button(container,'打开证据树',()=>{dialog.close();openMap(n)})
   if(t.ok&&d.photo&&['图片核验','图中文字识别','PE Tiny 辅助筛查','本地生成特征分级筛查'].includes(t.name))button(container,'查看原图',()=>{dialog.close();openPhoto(d)})
  })
 }
 if(d.lookups?.length)list.insertAdjacentHTML('beforeend','<h4>后续取证 · 单独记录</h4>')
 for(const [i,l] of (d.lookups||[]).entries()){
  const refs=l.rows.map((r,k)=>r.quote?'['+(k+1)+'] '+r.host+' · '+r.state+'　'+r.quote:'').filter(Boolean)
  add('检索 '+(i+1)+' · '+l.query,l.opinion?'已联合复核':'已保存检索', [l.summary,assessmentText(l),...refs].filter(Boolean),null,container=>{
   button(container,'定位检索原文',()=>{
    const box=document.querySelectorAll('#feed>.reply')[n].querySelector('.sourceBox')
    drawLookup(box,d,n,i);sourceSide(d,n,l);dialog.close();box.scrollIntoView({block:'start'})
   })
  })
 }
 const focus=tasks.findIndex(t=>!t.ok)
 select(focus>=0?focus:entries.length-1)
 dialog.showModal()
 dialog.scrollTop=0
 list.scrollTop=0
 const active=list.querySelector('[aria-pressed=true]')
 if(innerWidth<=720)list.scrollLeft=active.offsetLeft-list.firstElementChild.offsetLeft
 else list.scrollTop=active.offsetTop-list.firstElementChild.offsetTop-list.clientHeight/2
}
el('wfClose').onclick=()=>el('workflow').close()
