let revision=null
function revise(index,draft){
 const base=items[index]
 kind.value='分析';kind.onchange();mode.value=base.mode
 revision=index
 input.value=draft??base.text
 attach(draft?'':base.image,true)
 el('revision').hidden=false
 el('revision').textContent='与第 '+(index+1)+' 轮对比 · '+(draft?'仅复检改写文字':'编辑后重新发送')+'　×'
 input.focus()
}
function resetRevision(){
 revision=null
 el('revision').hidden=true
}
function diffText(diff){
 if(!diff)return ''
 return ['对照第 '+(diff.source+1)+' 轮',...(diff.scope||[]),...['removed','kept','added'].map((k,i)=>['不再命中','仍然命中','新增提示'][i]+' · '+(diff[k].join('、')||'无'))].join('\n')
}
function intelligence(node,d,n){
 let models=d.models||{},result=models['复核'],source=models['拆解'],visual=models['读图']
 if(d.proofUpdate){
  const u=d.proofUpdate,box=document.createElement('div')
  box.className='judgment'
  box.innerHTML='<strong>原疑点 '+esc(d.proofTarget)+' · '+esc(u.previous)+' → '+esc(u.state)+'</strong><p>“'+esc(u.quote)+'”</p><p>'+esc(u.reason)+'</p><small>'+esc(u.matched?'对应本轮 '+u.matched+' · ':'')+(d.cloud?'整组材料核对，未验证材料真伪':'仅记录关联，未进行云端复核')+'</small>'
  node.append(box)
 }
 if(d.diff){
  let block=document.createElement('div')
  block.className='compare'
  block.innerHTML='<strong>复检对比 · 第 '+(d.diff.source+1)+' 轮 → 第 '+(n+1)+' 轮</strong>'+
   diffText(d.diff).split('\n').slice(1).map(line=>'<div>'+esc(line)+'</div>').join('')+
   '<small>只比较规则和检查项的变化，未命中不代表内容已证实。</small>'
  block.insertAdjacentHTML('beforeend',changeList(d.diff))
  node.prepend(block)
 }
 if(d.cloud){
  let header=document.createElement('div')
  header.className='agents'
  header.innerHTML=Object.keys(models).map(k=>'<span>'+({快核:'DeepSeek Flash · 快核',质疑:'Flash · 质疑',读图:'豆包 · 读图',拆解:'DeepSeek · 拆解',复核:'千问 · 复核',追问:'DeepSeek · 问答'})[k]+'</span>').join('')||'<span>已回退本地</span>'
  node.prepend(header)
 }
 if(d.reviews?.length){
  const box=document.createElement('div')
  box.className='judgment batchReview'
  box.innerHTML='<strong>逐项复核 · '+d.reviews.length+' 条</strong>'
  for(const row of d.reviews){
   const a=row.signal,c=row.source
   const section=document.createElement('details')
   section.open=!!a
   section.innerHTML='<summary>'+esc(c.id+'　'+c.signal+' · '+(a?.state||'已驳回'))+'</summary>'+
    '<blockquote>“'+esc(c.quote)+'”</blockquote><div>'+esc(c.gap)+'</div>'+
    (row.issues||[]).map(msg=>'<p><b>校验提示</b>　'+esc(msg)+'</p>').join('')+
    (row.critic?'<p><b>独立质疑</b>　'+esc(row.critic.objection)+'<br>建议补充 · '+esc(row.critic.request)+'</p>':'<p>独立质疑未完成</p>')+
    (row.judge?'<p><b>复核意见</b>　'+esc(row.judge.assessment)+(a?'<br>'+esc(row.judge.question):'')+'</p>':'<p>复核未完成</p>')+
    (!a&&row.judge?.basis?'<p><b>撤回依据摘录</b>　“'+esc(row.judge.basis)+'”</p>':'')+
    (row.cards.length?'<small>类比资料不能证明本条事实</small>'+cards(row.cards.map(x=>({...x,status:x.type,title:(x.used?'复核参考 · ':'检索候选 · ')+x.title}))):'<small>没有可用的匹配条文或案例</small>')
   if(a)button(section,'查看推理依据 ↗',()=>openMap(n,a.index,null,a.link))
   if(a&&d.kind==='分析'&&n===items.findLastIndex(x=>x.kind==='分析')){
    const rounds=items.flatMap((x,i)=>x.kind==='补证'&&x.origin===n&&x.proofTarget===c.id?[i+1]:[])
    const status=document.createElement('p')
    status.textContent=rounds.length?'第 '+rounds.join('、')+' 轮已关联 · 待核验':'尚未单独关联材料'
    section.append(status)
    button(section,'为 '+c.id+' 补证',()=>{
     kind.value='补证';kind.onchange();el('proofTarget').value=c.id
     el('proofTarget').onchange()
     input.focus()
    })
   }
   box.append(section)
  }
  if(visual){const p=document.createElement('p');p.textContent='独立读图 · '+visual.observation;box.append(p)}
  node.querySelector('h3').after(box)
 }else if(result||source||visual){
  let box=document.createElement('div')
  box.className='judgment'
  box.innerHTML='<strong>'+(result?'交叉复核意见':'模型观察')+'</strong>'+
   (result?'<div>'+esc(result.assessment)+'</div>':'')+
   (source?'<details><summary>原句　“'+esc(source.quote)+'”</summary>'+esc(source.gap)+'</details>':'')+
   (models.质疑?'<details open><summary>独立质疑</summary>'+esc(models.质疑.objection)+'<br>建议补充 · '+esc(models.质疑.request)+'</details>':'')+
   (visual?'<details><summary>查看独立读图结果</summary>'+esc(visual.observation)+'</details>':'')
  if(d.dismissed)box.prepend('语义线索已被复核驳回 · ')
  if(d.semantic){
   const a=d.semantic
   const line=document.createElement('div')
   line.className='point'
   line.innerHTML='<strong>'+esc(a.category)+' · '+esc(a.state)+'</strong><span>“'+esc(a.quote)+'”</span>'
   button(line,'查看推理依据 ↗',()=>openMap(n,a.index,null,a.link))
   box.prepend(line)
  }
  node.querySelector('h3').after(box)
 }
 if(d.question){
  let q=document.createElement('div');q.className='follow'
  q.innerHTML='<strong>下一步核实</strong><div>'+esc(d.question)+'</div>'
  if(n===items.length-1)button(q,'提供材料',()=>{kind.value='补证';kind.onchange();input.focus()})
  node.append(q)
 }
 if(result?.rewrite){
  let draft=document.createElement('div');draft.className='draft'
  draft.innerHTML='<strong>建议改写 · 待人工确认</strong><div>'+esc(result.rewrite)+'</div>'
  button(draft,'采用改写并复检',()=>revise(d.origin,result.rewrite))
  node.append(draft)
 }
}
function confirmCloud(){
 if(busy||loadingFile||(!input.value.trim()&&!image)){input.focus();return}
 const question=kind.value==='追问'
 el('disclosure').textContent=question?
 '本轮将把问题、图片识别文字、当前分析的原文与补证、最近两轮回答摘要、相关联网摘录、图片核对记录和知识库片段发给 DeepSeek。不会发送图片文件。':
 '本轮将把原文、图片识别文字、图文标注对照及相关补证发给 DeepSeek 和通义千问。'+(image?'本轮待核图的去元数据预览另发给豆包，参考图仅在本机比对。':'')+'发现新的语义线索、存在本地风险提示或补证且拆解成功时，会增加一次 DeepSeek Flash 质疑调用，按量计费。营销核查最多同时复核三条疑点，千问会收到模型意见、本地检查结果及匹配的公开法规和案例摘要。按实际用量计费。'
 if(kind.value==='补证')el('disclosure').textContent+='若补证被识别为追问，DeepSeek 还会收到最近两轮回答摘要、相关联网摘录、图片核对记录和知识库片段。'
 if(document.body.classList.contains('daily')&&!question)
  el('disclosure').textContent='仅将本次问题和匹配的公开常识资料发给 DeepSeek Flash，按量计费。不传历史会话，不自动搜索网页。日期换算在本机完成。'
 if(document.body.classList.contains('daily')&&question&&items[items.findLastIndex(d=>d.kind==='分析')]?.daily)
  el('disclosure').textContent='将本次追问、最近两轮问答摘要及相关资料片段发送给 DeepSeek Flash，按量计费。不自动联网搜索。'
 el('consent').showModal()
}

