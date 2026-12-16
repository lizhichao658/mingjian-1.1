function jointReport(p){
 if(!p.joint)return ''
 return [p.joint.headline,...p.joint.facts.map(f=>f.join(' · ')),
  ...(p.web||[]).flatMap(log=>[log.provider+' · 查询时间 '+log.checked,...log.rows.map(r=>r.title+' '+r.url+' '+r.at+' '+(r.filePage||''))]),
  p.detector?.passes?'生成特征双检 · '+p.detector.model+' · '+p.detector.state+'。无法排除误报或漏检。':p.detector?'实验分数 '+p.detector.model+' · 原样 '+p.detector.raw+' · 重压缩 '+p.detector.jpeg+'，不计入真伪判断。':''].join('\n')
}
function jointCard(box,d){
 const p=d.photo
 if(!p.joint)return
 const block=document.createElement('div')
 block.className='joint'
 box.append(block)
 function paint(){
  block.innerHTML='<strong>'+esc(p.joint.headline)+'</strong>'
  const facts=p.joint.facts.filter(([key])=>!['图文','纹理','模型','像素'].includes(key))
  for(const [key,msg] of facts.slice(0,5))block.insertAdjacentHTML('beforeend','<div class="fact"><b>'+esc(key)+'</b>'+esc(msg)+'</div>')
  if(p.detector){
   const v=p.detector
   if(v.passes){
    const stamp=x=>x===null?'不可用':x?'发现线索':'未命中'
    block.insertAdjacentHTML('beforeend','<details class="screenCheck" '+(v.matched?'open':'')+'><summary>生成特征双检 · '+(v.matched?'需复核':'无法判断')+'</summary><div>'+esc(v.state)+'</div><div class="readings">原样 · '+stamp(v.passes[0])+'　JPEG 75 · '+stamp(v.passes[1])+'</div><small>同一模型 RAIW v12 检查两个版本。新增测试中，29 张生成图仅提示 8 张，28 张可检测真实图未见误报，另有 3 张尺寸不足。未命中不能证明真实，命中也需核对来源。</small></details>')
   }else block.insertAdjacentHTML('beforeend','<details><summary>AI 生成特征 · 实验</summary><div>'+esc(v.model)+'　'+esc(v.state)+'</div><div class="readings">原样 '+v.raw.toFixed(3)+'　JPEG 75 '+v.jpeg.toFixed(3)+'</div><small>分值越高，模型给生成类别的权重越大。按 0.5 阈值，留出测试中 27 张真实图有 17 张误报，33 张生成图有 11 张漏报。仅作观察，不参与结论。</small></details>')
  }
  button(block,'查找图片来源',()=>originView(d,paint)).className='findOrigin'
  if(p.web?.length)button(block,'查看来源记录',()=>originView(d,paint,true))
  if(p.web?.length&&items.at(-1)===d)button(block,'追问依据',()=>ask('请对照拍摄时间和来源记录，说明哪些判断有依据，哪些仍需补证。'))
 }
 paint()
}
function originHistory(p){
 const root=el('webMatches')
 root.replaceChildren()
 for(const log of [...(p.web||[])].reverse()){
  const entry=document.createElement('div')
  entry.className='pastSearch'
  entry.innerHTML='<b>'+(log.provider==='bailian'?'百炼 · 视觉相似候选':log.provider==='commons'?'Wikimedia Commons':'Google Cloud Vision')+'</b>　<small>'+esc(new Date(log.checked).toLocaleString('zh-CN'))+'</small>'
  if(!log.rows.length)entry.insertAdjacentHTML('beforeend','<div>没有找到匹配。仍需核对其他渠道。</div>')
  for(const r of log.rows){
   entry.insertAdjacentHTML('beforeend','<div class="resultLink">'+esc(r.kind)+' · <a href="'+esc(r.url)+'" rel="noopener noreferrer" target="_blank">'+esc(r.title)+' ↗</a>'+(r.filePage?' · <a target="_blank" rel="noopener noreferrer" href="'+esc(r.filePage)+'">查看文件版本</a>':'')+(r.at?'<br>该文件版本日期 '+esc(r.at.slice(0,10)):'')+'</div>')
  }
  root.append(entry)
 }
}
async function originView(d,paint,past=false){
 const dlg=el('origins'),p=d.photo,idx=items.indexOf(d)
 const local=el('localMatches'),status=el('originStatus'),choice=el('provider'),go=el('originGo')
 const payload={index:idx,version:items.length}
 el('originThumb').src=d.image
 el('originTitle').textContent=p.joint.headline
 status.textContent=''
 choice.value='commons'
 el('visionChoice').disabled=true
 go.disabled=true
 local.textContent='比对本机历史中…'
 originHistory(p)
 dlg.showModal()
 dlg.scrollTop=0
 if(past)el('webMatches').scrollIntoView({block:'nearest'})
 function describe(){
  el('originNotice').textContent=choice.value==='bailian'?
   '向阿里云百炼发送去除元数据的待核图预览，按账户计费。只列出搜图工具返回的候选链接。视觉相似不能证明原始出处。':choice.value==='vision'?
   '向 Google Cloud Vision 发送去除元数据的待核图预览，查找包含整图或局部图片的网页。可能产生费用。':
   '仅向 Wikimedia Commons 发送 SHA-1 文件指纹。只匹配相同文件，压缩、截图后通常无法命中。文件版本日期不能证明首发或拍摄时间。'
 }
 choice.onchange=describe
 describe()
 try{
  const result=await api('origin',{...payload,provider:'history'})
  if(!dlg.open||items[idx]!==d)return
  el('visionChoice').disabled=!result.vision
  el('visionChoice').textContent=result.vision?'Google · 网页匹配':'Google · 未配置密钥'
  local.textContent=result.matches.length?'':'本机更早的会话中暂未找到匹配。'
  for(const m of result.matches){
   const row=document.createElement('div')
   row.className='matchRow'
   const thumb=new Image();thumb.src=m.image;row.append(thumb)
   const caption=document.createElement('div')
   caption.innerHTML='<strong>'+(m.exact?'文件完全一致':'构图相似，需人工核对')+'</strong><br><small>本机保存于 '+esc(new Date(m.time).toLocaleString('zh-CN'))+'</small>'
   row.append(caption)
   button(row,'设为参考图',()=>{
    if((input.value.trim()||image)&&!confirm('替换当前输入区的草稿和附件？'))return
    dlg.close()
    kind.value='分析';kind.onchange();mode.value=d.mode
    attach(d.image,true);resetRef(m.image)
    input.value='对比本机保存的两份预览，检查画面有何不同。'
    input.focus()
   })
   local.append(row)
  }
  go.disabled=false
 }catch(e){local.textContent=e.message}
 go.onclick=async()=>{
  if(go.disabled||busy)return
  busy=true;go.disabled=true;choice.disabled=true;el('originClose').disabled=true
  status.textContent='正在查询匹配记录…'
  try{
   const r=await api('origin',{...payload,provider:choice.value,confirmed:true})
   if(r.error)throw Error(r.error)
   ;(p.web??=[]).push(r.result)
   p.joint=r.joint
   paint();originHistory(p)
   el('originTitle').textContent=p.joint.headline
   status.textContent='已保存本次结果'
   el('webMatches').firstElementChild.scrollIntoView({block:'nearest'})
  }catch(e){status.textContent=e.message}
  finally{busy=false;go.disabled=false;choice.disabled=false;el('originClose').disabled=false}
 }
}
el('originClose').onclick=()=>el('origins').close()
el('origins').oncancel=e=>{if(busy)e.preventDefault()}

