function openPlan(n){
 const d=items[n],dlg=el('plan'),root=el('planItems'),status=el('planStatus')
 const subject=el('planSubject'),official=el('planOfficial'),run=el('planRun'),stop=el('planStop')
 const prior=items.slice(d.origin??n,n+1).flatMap(x=>x.lookups||[])
 const seen=new Set()
 const entries=[]
 const priority={'有差异':0,'范围不足':1,'待补充':2,'待查证':3}
 d.investigation.claims.forEach((c,index)=>{
  const claim=c.quote.trim()
  if(!claim||seen.has(claim))return
  seen.add(claim)
  entries.push({claim,index,c,logs:prior.filter(l=>(l.claim||l.query).trim()===claim)})
 })
 entries.sort((a,b)=>Number(!!a.logs.length)-Number(!!b.logs.length)||(priority[a.c.status]??4)-(priority[b.c.status]??4))
 root.replaceChildren()
 subject.value='';official.checked=false
 const queryFor=e=>[subject.value.trim(),e.claim].filter(Boolean).join(' ')
 const chosen=()=>entries.filter(e=>e.input.checked)
 function update(){
  for(const e of entries){
   const q=queryFor(e)
   e.preview.textContent=q
   const duplicate=e.logs.some(log=>log.query===q&&!!log.official===official.checked)
   e.input.disabled=duplicate||q.length>180||q.length<2
   if(e.input.disabled)e.input.checked=false
   const last=e.logs.at(-1)
   e.info.textContent=(last?'上次 · '+last.summary+'　':'')+(duplicate?'相同条件已查，可在逐句溯源中重查':e.input.disabled?'检索文字需在 2 至 180 字之间':e.c.challenge||'')
  }
  const count=chosen().length
  run.disabled=count<1||count>3
  status.textContent=count>3?'请减少至 3 项以内':count?'最多 '+count+' 次检索、'+count+' 次模型比对。':'尚未选择，不会联网。'
  run.textContent=count?'确认联网 · '+count+' 项':'确认联网'
 }
 for(const e of entries){
  const card=document.createElement('div')
  card.innerHTML='<label><input type="checkbox"><strong>'+esc(e.c.types.join(' / '))+' · '+esc(e.c.status)+'</strong></label><div></div><small></small>'
  e.input=card.querySelector('input');e.input.onchange=update
  e.preview=card.querySelector('div');e.info=card.querySelector('small')
  e.input.setAttribute('aria-label',e.claim)
  button(card,'查看依据 ↗',()=>{dlg.close();openMap(n,e.index)})
  root.append(card)
 }
 subject.oninput=official.onchange=update
 let halt=false
 stop.onclick=()=>{halt=true;stop.disabled=true;stop.textContent='将在本项结束后停止'}
 el('planClose').onclick=()=>dlg.close()
 dlg.oncancel=ev=>{if(busy)ev.preventDefault()}
 run.onclick=async()=>{
  const queue=chosen()
  if(busy||!queue.length||queue.length>3||items[n]!==d)return
  busy=true;halt=false
  stop.hidden=false;stop.disabled=false;stop.textContent='本项结束后停止'
  run.disabled=true;el('planClose').disabled=true;el('planOptions').inert=true
  let done=0,error=''
  try{
   for(const e of queue){
    if(halt)break
    status.textContent='正在核对 '+(done+1)+' / '+queue.length+' · '+e.claim
    const res=await api('lookup',{index:n,count:d.lookups?.length||0,version:items.length,claim:e.claim,subject:subject.value.trim(),query:queryFor(e),official:official.checked})
    if(res.error)throw Error(res.error)
    ;(d.lookups??=[]).push(res.result)
    e.logs.push(res.result);e.input.checked=false
    done++;update()
   }
  }catch(err){error=err.message||'请重新打开会话确认保存状态。'}
  finally{
   busy=false;stop.hidden=true;el('planClose').disabled=false;el('planOptions').inert=false
   update()
   status.textContent='已保存 '+done+' / '+queue.length+' 项。'+(error?'已暂停。'+error:halt&&done<queue.length?'其他项目未发送。':'可查看依据或返回结果页切换检索记录。')
   if(done){
    document.querySelectorAll('#feed>.reply').forEach((node,i)=>{node.querySelector('.sourceBox')?.remove();addLookup(node,items[i],i)})
    sourceSide(d,n,d.lookups.at(-1))
   }
  }
 }
 update()
 dlg.showModal();dlg.scrollTop=0;root.scrollTop=0
}
