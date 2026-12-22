function groupLabel(g){
 return g.state+'　'+g.refs.map(([n,i])=>'检索 '+n+' ['+i+']').join('、')
}
function assessmentText(log){
 const p=log.plan,o=log.opinion
 if(!p)return ''
 return ['原状态 · '+p.before+' → '+p.now,p.step,...(p.overview?[p.overview.verdict,p.overview.summary,...p.overview.groups.map(groupLabel),p.overview.caveat]:[]),...(o?['复核时间 '+o.at,...['critic','judge'].map((role,i)=>(i?'千问复判':'DeepSeek 质疑')+' · 引文 ['+o[role].ids.join(',')+'] '+o[role].text)]:[])].join('\n')
}
function assessmentPanel(box,d,n,pos){
 const log=d.lookups[pos],plan=log.plan,op=log.opinion
 const panel=document.createElement('div')
 panel.className='recheck'
 box.append(panel)
 if(plan){
  panel.innerHTML='<small>本次引文比对　/　原状态 · '+esc(plan.before)+'</small><strong>'+esc(plan.now)+'</strong><div>'+esc(plan.step)+'</div>'
 }
 if(plan?.overview&&(plan.overview.rounds>1||log.rows.length>1)){
  const o=plan.overview
  const block=document.createElement('details')
  block.open=o.rounds>1||o.groups.some(g=>g.refs.length>1)
  block.innerHTML='<summary>截至本次 · '+esc(o.verdict)+'</summary><p>'+esc(o.summary)+'</p>'
  for(const group of o.groups){
   const row=document.createElement('div')
   row.textContent=group.state+'　'
   for(const [round,id] of group.refs){
    button(row,'检索 '+round+' ['+id+']',()=>{
     if(!d.lookups[round-1]?.rows[id-1])return
     drawLookup(box,d,n,round-1)
     sourceSide(d,n,d.lookups[round-1])
     const target=box.querySelector('[data-ref="'+id+'"]')
     if(target){target.open=true;target.scrollIntoView({block:'nearest'});target.querySelector('summary').focus()}
    })
   }
   block.append(row)
  }
  block.insertAdjacentHTML('beforeend','<small>'+esc(o.caveat)+'</small>')
  panel.append(block)
 }
 if(op){
  for(const [key,name] of [['critic','DeepSeek · 独立质疑'],['judge','千问 · 综合复判']]){
   const section=document.createElement('div')
   section.className='opinion'
   section.innerHTML='<strong>'+name+'</strong><div>'+esc(op[key].text)+'</div>'
   for(const id of op[key].ids)button(section,'引文 '+id,()=>{
    const target=box.querySelector('[data-ref="'+id+'"]')
    if(target){target.open=true;target.scrollIntoView({block:'nearest'});target.querySelector('summary').focus()}
   })
   panel.append(section)
  }
  panel.insertAdjacentHTML('beforeend','<small>复核于 '+esc(new Date(op.at).toLocaleString('zh-CN'))+' · 模型意见仅供参考，请核对原文。</small>')
 }else if(log.rows.some(r=>r.quote)){
  button(panel,'用新引文联合复核',async()=>{
   const args={index:n,pos,version:items.length}
   const dlg=el('recheckDialog'),note=el('recheckNotice'),accept=el('recheckAccept'),close=el('recheckClose')
   const request=Symbol()
   dlg.requestId=request
   close.onclick=()=>dlg.close()
   dlg.oncancel=e=>{if(busy)e.preventDefault()}
   note.textContent='正在读取本轮材料…'
   el('sentRefs').replaceChildren()
   accept.disabled=true
   dlg.showModal()
   const paint=res=>{
    log.plan=res.plan;log.opinion=res.opinion
    drawLookup(box,d,n,pos)
    dlg.close()
   }
   try{
    const res=await api('reassess',args)
    if(!dlg.open||items[n]!==d||dlg.requestId!==request)return
    if(res.opinion){paint(res);return}
    const data=res.plan.payload
    log.plan=res.plan
    el('sentRefs').textContent=['原始主张 · '+data.原始主张,'检索条件 · '+data.检索条件,'原状态 · '+data.原状态,...data.引文.map(r=>'['+r.id+'] '+r.host+' · '+r.state+'\n'+r.quote)].join('\n\n')
    note.textContent='仅复核这次检索。DeepSeek Flash 先质疑，千问接收相同材料及质疑意见后复判。最多两次模型调用，按量计费，不再搜索或上传图片。'
    accept.disabled=!data.引文.length
    accept.onclick=async()=>{
     if(busy)return
     busy=true;accept.disabled=true;close.disabled=true
     note.textContent='正在交叉复核并检查引用编号…'
     try{
      const out=await api('reassess',{...args,confirmed:true,key:res.plan.key})
      if(out.error)throw Error(out.error)
      paint(out)
     }catch(err){note.textContent=err.message}
     finally{busy=false;close.disabled=false}
    }
   }catch(err){note.textContent=err.message}
  })
 }else if(!plan)panel.remove()
}
