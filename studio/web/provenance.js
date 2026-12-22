let lookupIndex=0
function startLookup(n){
 const d=items[n]
 lookupIndex=n
 el('counterQuery').checked=false
 const field=el('lookupText')
 field.value=(d.models?.拆解?.quote||d.lookups?.at(-1)?.query||d.raw.trim()).slice(0,180)
 el('lookupError').textContent=''
 el('lookupDialog').showModal()
 field.select()
}
function sourceText(d){
 return (d.lookups||[]).map(l=>['联网溯源 · '+l.at+' · '+(l.official?'政府网站':'全网'),l.query,l.summary,l.note,assessmentText(l),
 ...l.rows.map((r,i)=>[i+1,r.title,r.date,r.url,r.state,r.reason,r.quote?'正文摘录 '+r.quote:'搜索摘要 '+r.snippet].join(' | '))].join('\n')).join('\n')
}
function drawLookup(box,d,n,pos=d.lookups.length-1){
 const log=d.lookups[pos]
 const lead=box.parentElement?.querySelector('.resultLead')
 if(lead){
  lead.querySelector('.webUpdate')?.remove()
  if(log.plan){
   const line=document.createElement('div')
   line.className='webUpdate'
   line.textContent='检索 '+(pos+1)+' · '+(log.opinion?'已联合复核':log.rows.some(r=>r.quote)?'正文比对':'检索线索')+'　'+(log.plan.overview?.verdict||log.plan.now)
   lead.append(line)
  }
 }
 box.replaceChildren()
 const top=document.createElement('div')
 top.className='sourceTop'
 top.innerHTML='<strong>'+(log.automatic?'自动联网溯源':'联网溯源')+'</strong><span>'+esc(new Date(log.at).toLocaleString('zh-CN'))+'</span>'
 box.append(top)
 if(d.lookups.length>1){
  const select=document.createElement('select')
  d.lookups.forEach((l,i)=>select.add(new Option('检索 '+(i+1)+' · '+l.query.slice(0,16),i)))
  select.value=pos
  select.onchange=()=>{drawLookup(box,d,n,+select.value);sourceSide(d,n,d.lookups[+select.value])}
  top.append(select)
 }
 box.insertAdjacentHTML('beforeend','<h3>'+esc(log.summary)+'</h3><div class="subject">'+esc(log.query)+'</div><small>'+
 (log.official?'政府网站':'全网优先展示机构网站')+' · '+log.rows.filter(r=>r.quote).length+' 条正文引文 · 模型判断供复核</small>')
 if(log.note)box.insertAdjacentHTML('beforeend','<p>'+esc(log.note)+'</p>')
 assessmentPanel(box,d,n,pos)
 log.rows.forEach((r,i)=>{
  const det=document.createElement('details')
  det.dataset.ref=i+1
  det.open=i===0
  const tag=({支持:'support',冲突:'oppose'})[r.state]||'pending'
  det.innerHTML='<summary><em class="'+tag+'">'+esc(r.state)+'</em> ['+(i+1)+'] '+esc(r.title)+'</summary><small>'+esc([r.counter?'澄清检索':'原句检索',r.tag,r.host,r.date?'网页标注日期 '+r.date:'网页日期未知'].filter(Boolean).join(' · '))+'</small>'+
   (r.quote?'<blockquote>'+esc(r.quote)+'</blockquote>':'<div>搜索摘要 · '+esc(r.snippet||'暂无摘要')+'</div>')+
   '<div>'+esc(r.reason)+'</div><a target="_blank" rel="noopener noreferrer" href="'+esc(r.url)+'">查看原网页 ↗</a>'
  box.append(det)
 })
 box.insertAdjacentHTML('beforeend','<small>已逐字匹配返回正文的引文才参与比对。不同网站可能转载同一材料。</small>')
 if(pos===d.lookups.length-1&&!items.slice(n+1).some(i=>i.kind==='分析'||i.lookups?.length)&&log.rows.some(r=>r.quote)){
  button(box,'追问这些来源',()=>ask('对照“'+log.query+'”的网页摘录，哪些事实有直接依据？哪些仍需补证？请注明网站。'))
 }
}
function addLookup(node,d,n){
 node.querySelector('.sourceAdvice')?.remove()
 if(!d.lookups?.length){
  const state=d.models?.快核?.status
  if(d.kind==='分析'&&!d.fact&&!d.image&&(d.sourceHint||['待核实','可能有误','缺少条件'].includes(state)||(!d.cloud&&!d.flags?.length&&!d.rules?.length))){
   const advice=document.createElement('div')
   advice.className='sourceAdvice'
   advice.style.cssText='margin:12px 0;line-height:1.65'
   advice.textContent=d.sourceHint||'证据不足，可先核对原始发布机构和日期。'
   button(advice,'编辑检索内容 ↗',()=>startLookup(n))
   node.append(advice)
  }
  return
 }
 const box=document.createElement('div')
 box.className='sourceBox'
 const lead=node.querySelector('.resultLead')
 if(lead)lead.after(box)
 else node.prepend(box)
 drawLookup(box,d,n)
}
el('lookupCancel').onclick=()=>el('lookupDialog').close()
el('lookupDialog').oncancel=e=>{if(busy)e.preventDefault()}
el('lookupForm').onsubmit=async e=>{
 e.preventDefault()
 if(busy)return
 const n=lookupIndex,d=items[n],query=el('lookupText').value.trim()
 if(query.length<2)return
 busy=true
 const form=el('lookupForm')
 form.inert=true
 el('lookupError').textContent='正在检索网页并核对引文…'
 try{
  const result=await api('lookup',{index:n,count:d.lookups?.length||0,version:items.length,query,official:el('range').value==='gov',adaptive:el('counterQuery').checked})
  if(result.error)throw Error(result.error)
  ;(d.lookups??=[]).push(result.result)
  const replies=document.querySelectorAll('#feed>.reply')
  replies.forEach((node,i)=>{node.querySelector('.sourceBox')?.remove();addLookup(node,items[i],i)})
  sourceSide(d,n,result.result)
  el('lookupDialog').close()
  replies[n].querySelector('.sourceBox').scrollIntoView({block:'start'})
 }catch(err){el('lookupError').textContent=err.message}
 finally{busy=false;form.inert=false}
}


function sourceSide(d,n,log){
 const side=el('side')
 side.innerHTML='<h3>来源核对 · 第 '+(n+1)+' 轮</h3>'
 button(side,'返回原始材料',()=>inspect(n))
 side.insertAdjacentHTML('beforeend','<h5>本次核对的说法</h5><div class="excerpt">'+esc(log.query)+'</div><h5>网页来源 · '+log.rows.length+' 个页面</h5>')
 for(const r of log.rows){
  const row=document.createElement('div')
  row.className='siteCard'
  row.innerHTML='<strong>'+esc(r.host)+'</strong><small>'+esc(r.tag)+' · '+esc(r.state)+'</small><div>'+esc(r.reason)+'</div><a target="_blank" rel="noopener noreferrer" href="'+esc(r.url)+'">核对网页 ↗</a>'
  side.append(row)
 }
 side.insertAdjacentHTML('beforeend','<h5>网页日期来自检索服务，可能与事件日期不同。域名分类不保证内容真实。</h5>')
 side.scrollTop=0
}
