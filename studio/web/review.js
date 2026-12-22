function processLog(d){
 if(!d.trace?.length)return ''
 return '<details class="trace"><summary>处理记录 · '+d.trace.length+' 个步骤</summary>'+d.trace.map(t=>'<div><span>'+esc(t.name)+'</span>'+(t.ok?(t.ms<1000?t.ms+' ms':(t.ms/1000).toFixed(2)+' s'):'未完成')+'</div>').join('')+'</details>'
}
function review(d,n){
 let node=document.createElement('div')
 node.className='reply'
 if(!d.coverage){
  node.innerHTML=esc(d.answer).replace(/\*\*([^*]+)\*\*/g,'<strong>$1</strong>')
 }else{
  node.classList.add('review')
  let rows=d.coverage, issues=d.flags.slice(rows.length)
  let headline=rows.length?(d.kind==='补证'?'已更新证据范围，排名仍需核实':'排名主张缺少可核对的依据'):d.flags.length||d.rules.length?'发现需要核对的内容':d.semantic?'发现需要复查的语义线索':d.models?.复核?'材料核验结果':d.photo?.joint?'文字规则检查':'这段说法尚未核实'
  const quick=d.models?.快核
  if(quick)headline='模型初判 · '+quick.status
  node.innerHTML='<h3>'+esc(d.fact?.title||headline)+'</h3>'
  if(d.fact&&!d.fact.mismatch)node.insertAdjacentHTML('beforeend','<div>'+esc(d.fact.answer)+'</div>')
  if(d.daily&&d.answer!==d.fact?.answer&&(d.models?.追问||d.trace?.some(t=>t.name==='本地问答'&&t.ok))){
   const opinion=document.createElement('div')
   opinion.textContent='日常问答 · 模型参考回答（未联网核实）　'+d.answer
   node.append(opinion)
  }
  if(quick&&d.fact||d.offlineOpinion){
   const note=document.createElement('div')
   note.textContent=(quick?(d.fact?'模型初判 · '+quick.status+'。':'')+quick.reason:'本地千问参考意见 · '+d.offlineOpinion)+'（模型意见仅供参考）'
   node.append(note)
  }
  if(rows.length){
   let matrix=document.createElement('div');matrix.className='matrix'
   matrix.innerHTML='<div><small>原文主张</small><small>材料提及</small><small>当前状态</small></div>'
   for(let r of rows){
    let change=r.previous!==undefined&&r.previous!==r.seen
    matrix.insertAdjacentHTML('beforeend','<div><strong>'+esc(r.target)+'</strong><span>'+(change?'<small>'+esc(r.previous||'未提供')+' → </small>':'')+esc(r.seen||'未提取到')+'</span><em>'+esc(r.state)+'</em></div>')
   }
   node.append(matrix)
   node.insertAdjacentHTML('beforeend','<div class="next">'+rows.map(r=>esc(r.tip)).join(' ')+'</div>')
  }
  if(!quick&&!d.fact&&!d.flags.length&&!d.rules.length)node.insertAdjacentHTML('beforeend',d.photo?.joint?'<div>没有额外的文字规则提示。请结合图片与时间线索核对。</div>':'<div class="localUnverified">没有命中本地规则，不能据此确认事实。可用联网溯源查找出处。</div>')
  for(let line of issues){
   let [title,...detail]=line.split('｜')
   let div=document.createElement('div');div.className='point'
   div.innerHTML='<strong>'+esc(title)+'</strong><span>'+esc(detail.join('｜')).replace(/还差 [\d.]+ 元/g,'<mark>$&</mark>')+'</span>'
   node.append(div)
  }
  const groups=new Map()
  for(const r of d.rules){
   const key=r.categoryName+' · '+r.suggestion
   if(!groups.has(key))groups.set(key,[])
   groups.get(key).push(r)
  }
  for(const group of groups.values()){
   const div=document.createElement('div'),r=group[0]
   div.className='point riskGroup'
   div.innerHTML='<strong>'+esc(r.categoryName||'措辞建议')+'</strong><div><div class="riskWords"></div>'+esc(r.suggestion)+'</div>'
   const words=div.querySelector('.riskWords')
   for(const row of group){
    const idx=d.investigation?.claims.findIndex(c=>c.quote.includes(row.matchedText))
    if(idx>=0)button(words,row.matchedText+' ↗',()=>openMap(n,idx,row.entryId))
    else{
     const term=document.createElement('span')
     term.textContent=row.matchedText
     words.append(term)
    }
   }
   node.append(div)
  }
  if(d.kind==='补证')node.insertAdjacentHTML('beforeend','<small>仅提取材料中的字面信息，来源及真实性仍需确认。</small>')
 }
 if(d.fact)node.insertAdjacentHTML('beforeend','<div class="recordRefs">'+d.fact.cards.map(c=>!c.url?'<span>'+esc(c.title)+'</span>':'<a href="'+esc(c.url)+'" target="_blank" rel="noopener noreferrer">'+esc(c.title)+' ↗</a>').join('　')+'</div>')
 if(d.recordAnswer){
  const ref=document.createElement('div')
  ref.className='recordRefs'
  ref.textContent='依据本次会话的已保存记录'
  for(const a of d.anchors||[])button(ref,'定位'+a.name+' ↗',()=>openPhoto(items[a.round],'文字',a.index))
  if(Number.isInteger(d.scopeRound))button(ref,'查看第 '+(d.scopeRound+1)+' 轮证据 ↗',()=>openMap(d.scopeRound))
  for(const [turn,pos,id] of d.sourceLinks||[])button(ref,'检索 '+(pos+1)+' 引文 '+id+' ↗',()=>{
   const box=document.querySelectorAll('#feed>.reply')[turn]?.querySelector('.sourceBox')
   if(!box||!items[turn]?.lookups?.[pos])return
   drawLookup(box,items[turn],turn,pos)
   sourceSide(items[turn],turn,items[turn].lookups[pos])
   const target=box.querySelector('[data-ref="'+id+'"]')
   if(target){target.open=true;target.scrollIntoView({block:'center'});target.querySelector('summary').focus()}
  })
  if(Number.isInteger(d.factRound))button(ref,'回看原回答 ↗',()=>document.querySelectorAll('#feed>.reply')[d.factRound]?.scrollIntoView({block:'start'}))
  node.append(ref)
 }
 if(d.carried?.length){
  const ref=document.createElement('div')
  ref.className='recordRefs'
  for(const a of d.carried)button(ref,'复查原图 · '+a.name,()=>openPhoto(items[a.round],'文字',a.index))
  node.append(ref)
 }
 intelligence(node,d,n)
 if(d.notes.length)node.insertAdjacentHTML('beforeend','<div class="note">'+esc(d.notes.join(' '))+'</div>')
 return node
}
function sources(side,n,d){
 let bar=document.createElement('div');bar.className='sources'
 let start=d.origin??n
 for(let k=start;k<=n;k++){
  if(items[k].kind==='追问'&&k!==n)continue
  let b=button(bar,k===start?'原始材料':items[k].kind+' · '+(k+1),()=>inspect(k,n))
  b.dataset.index=k
 }
 if(bar.children.length>1)side.append(bar)
 return bar
}

