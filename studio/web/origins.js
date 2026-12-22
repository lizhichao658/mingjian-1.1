function jointReport(p){
 if(!p.joint)return ''
 return [p.joint.headline,...p.joint.facts.map(f=>f.join(' · ')),
  ...(p.joint.basis||[]).map(r=>r.level+' · '+r.source+' · '+r.limit),
  ...(p.joint.timeline||[]).map(r=>r.day+' · '+r.kind+' · '+r.title+' '+r.url),
  ...(p.web||[]).flatMap(log=>[log.provider+' · 查询时间 '+log.checked,...log.rows.map(r=>r.title+' '+r.url+' '+r.at+' '+(r.filePage||'')+' '+(r.verification?.label||''))]),
  p.detector?.passes?'生成特征筛查 · '+p.detector.model+' · '+p.detector.state+'。无法排除误报或漏检。':p.detector?'实验分数 '+p.detector.model+' · 原样 '+p.detector.raw+' · 重压缩 '+p.detector.jpeg+'，不计入真伪判断。':''].join('\n')
}
function renderEvidence(block,d){
 const p=d.photo
 if(p.scene?.length){
  const table=document.createElement('div')
  table.className='sceneRows'
  table.innerHTML='<div class="sceneHead"><b>核对项</b><b>输入文字</b><b>画面识别</b><b>核对结果</b></div>'
  for(const r of p.scene){
   const row=document.createElement('div')
   row.className=r.status==='文字差异'?'sceneMismatch':''
   row.innerHTML='<strong>'+esc(r.name)+'</strong><div>'+esc(r.text)+'</div><div></div><b>'+esc(r.status)+'</b>'
   const cell=row.children[2]
   if(Number.isInteger(r.index)){
    const btn=button(cell,r.ocr+' ↗',()=>openPhoto(d,'文字',r.index))
    btn.setAttribute('aria-label','定位'+r.name+' · '+r.ocr)
   }else cell.textContent=r.ocr||'未识别'
   table.append(row)
  }
  block.append(table)
  const tips=document.createElement('details')
  tips.innerHTML='<summary>怎样核对这些标注？</summary>'+[...new Set(p.scene.map(r=>r.tip))].map(s=>'<p>'+esc(s)+'</p>').join('')
  block.append(tips)
 }
 if(p.joint.basis?.length){
  const panel=document.createElement('details')
  panel.className='evidenceLimits'
  panel.innerHTML='<summary>证据类型与局限 · '+p.joint.basis.length+' 项</summary>'+p.joint.basis.map(r=>'<div><b>'+esc(r.level)+'　'+esc(r.source)+'</b><small>'+esc(r.limit)+'</small></div>').join('')
  block.append(panel)
 }
}
function jointCard(box,d){
 const p=d.photo
 if(!p.joint)return
 const block=document.createElement('div')
 block.className='joint'
 box.append(block)
 function paint(){
  block.innerHTML='<strong>'+esc(p.joint.headline)+'</strong>'
  renderEvidence(block,d)
  if(p.pair?.textureChecks?.length)button(block,'查看纹理与版本差异 ↗',()=>openPhoto(d,'纹理对照'))
  else if(p.similar)button(block,'定位近似纹理 ↗',()=>openPhoto(d,'近似区域'))
  const facts=p.joint.facts.filter(([key])=>!['图文','纹理','模型','像素'].includes(key))
  for(const [key,msg] of facts.slice(0,5))block.insertAdjacentHTML('beforeend','<div class="fact"><b>'+esc(key)+'</b>'+esc(msg)+'</div>')
  if(p.detector){
   const v=p.detector
   if(v.passes){
    const stamp=x=>x===null?'不可用':x?'出现线索':'未命中'
    const label=v.weakReview?'弱线索 · 需核对来源':v.crossReview?'建议联合复查':v.level==='binary'?'合成特征重复出现':v.level==='compression'?'仅压缩版本有线索':v.matched?'原样与压缩版本一致':v.level==='unavailable'?'未完成':'无法判断'
    const cells=v.passes.map((x,i)=>'<div><small>'+([p.info.previewOnly?'历史预览':'分析副本','JPEG 75','JPEG 65'][i])+'</small><b>'+stamp(x)+'</b></div>').join('')
    const channels=v.binaryPasses?'<div class="passGrid">'+v.binaryPasses.map((x,i)=>'<div><small>'+(i?'JPEG 75':p.info.previewOnly?'历史预览':'分析副本')+'</small><b>'+stamp(x)+'</b></div>').join('')+'</div><small>两个输出来自同一模型。历史上直接合并合成通道与原方案时，在新增验证组提示了 18/32 张生成图，也误报了 1/28 张真实图。请结合来源核对。</small>':''
    const detail=channels?'<p>来源分类</p><div class="passGrid">'+cells+'</div><p>合成特征'+(v.crossReview!==undefined?' · 仅与 PE Tiny 组合复查':v.binaryEnabled?'':' · 实验观察，不参与判读')+'</p>'+channels:'<div class="passGrid">'+cells+'</div>'
    const note=v.strategy==='conditional65'?'同一模型在不同压缩版本上比对。仅在分析副本未命中、JPEG 75 命中时追加 JPEG 65。':'历史记录使用同一模型检查两个版本。'
    block.insertAdjacentHTML('beforeend','<details class="screenCheck" '+(v.weakReview||v.crossReview||v.matched||v.level==='compression'?'open':'')+'><summary>生成特征筛查 · '+label+'</summary>'+detail+'<div>'+esc(v.state)+'</div><small>'+note+' 重复命中不是独立证据，未命中不能证明真实。</small></details>')
   }else block.insertAdjacentHTML('beforeend','<details><summary>AI 生成特征 · 实验</summary><div>'+esc(v.model)+'　'+esc(v.state)+'</div><div class="readings">原样 '+v.raw.toFixed(3)+'　JPEG 75 '+v.jpeg.toFixed(3)+'</div><small>分值越高，模型给生成类别的权重越大。按 0.5 阈值，留出测试中 27 张真实图有 17 张误报，33 张生成图有 11 张漏报。仅作观察，不参与结论。</small></details>')
  }
  if(p.peer){
   const peer=p.peer
   const label=peer.high?'两次达到实验阈值':'未达到双版本阈值'
   block.insertAdjacentHTML('beforeend','<details class="peerCheck" '+(peer.high?'open':'')+'><summary>PE Tiny 辅助筛查 · '+label+'</summary><div class="passGrid"><div><small>中心裁剪</small><b>'+peer.raw.toFixed(5)+'</b></div><div><small>JPEG 75</small><b>'+peer.jpeg.toFixed(5)+'</b></div></div><small>单模型提示要求两次输出均 ≥ 0.95。实验分数不是生成概率。模型只看中心区域，未提示不能证明真实。</small></details>')
  }
  if(p.detector?.model==='RAIW v12'&&p.peer?.model==='PE Tiny'){
   const record=screenRecord(p.detector)
   block.insertAdjacentHTML('beforeend','<details><summary>查看双模型历史回测与局限</summary><p>'+record+'</p></details>')
  }
  button(block,'查找图片来源',()=>originView(d,paint)).className='findOrigin'
  if(p.web?.length)button(block,'查看来源记录',()=>originView(d,paint,true))
  if(p.web?.length&&items.at(-1)===d)button(block,'追问依据',()=>ask('请对照拍摄时间和来源记录，说明哪些判断有依据，哪些仍需补证。'))
 }
 paint()
}
function versionList(root,p){
 const rows=p.joint?.timeline||[]
 if(!rows.length)return
 const box=document.createElement('div')
 box.className='versionList'
 box.innerHTML='<h3>图片时间线</h3><p>上传日期按 UTC 显示。上传、首发和拍摄可能发生在不同时间。</p>'
 const more=document.createElement('details')
 const other=rows.filter(r=>r.kind.startsWith('同名版本'))
 more.innerHTML='<summary>同名文件的其他版本 · '+other.length+' 条</summary>'
 for(const r of rows){
  const row=document.createElement('div')
  row.className='versionRow'
  const title=r.url?.startsWith('https://')?'<a href="'+esc(r.url)+'" target="_blank" rel="noopener noreferrer">'+esc(r.title)+' ↗</a>':esc(r.title)
  row.innerHTML='<time>'+esc(r.day)+(r.utc?'<br><small>'+esc(r.utc)+'</small>':'')+'</time><div><b>'+esc(r.kind)+'</b><br>'+title+'</div>'
  if(r.kind==='同指纹上传')row.classList.add('exactFile')
  ;(other.includes(r)?more:box).append(row)
 }
 if(other.length)box.append(more)
 if(!rows.some(r=>r.kind==='同指纹上传'))box.insertAdjacentHTML('beforeend','<p>尚无同指纹上传记录，不能据此判断旧图新用。</p>')
 root.append(box)
}
function originHistory(p,verify,prepare){
 const root=el('webMatches')
 root.replaceChildren()
 versionList(root,p)
 if(p.web?.some(l=>l.provider!=='versions'&&l.rows.length)){
  const help=document.createElement('p')
  help.textContent='可选择从候选页保存的图片，在本机核对裁剪或缩放。保存最近一次比对结果与文件指纹，不保存候选图片。文件与网页的关联需自行确认。'
  root.append(help)
 }
 for(const log of [...(p.web||[])].reverse()){
  const entry=document.createElement('div')
  entry.className='pastSearch'
  entry.innerHTML='<b>'+(log.provider==='bailian'?'百炼 · 视觉相似候选':log.provider==='versions'?'Commons · 版本追踪':log.provider==='commons'?'Wikimedia Commons':'Google Cloud Vision')+'</b>　<small>'+esc(new Date(log.checked).toLocaleString('zh-CN'))+'</small>'
  if(!log.rows.length)entry.insertAdjacentHTML('beforeend','<div>没有找到匹配。仍需核对其他渠道。</div>')
  if(log.provider==='versions'){
   const first=log.rows[0]
   entry.insertAdjacentHTML('beforeend','<p><a href="'+esc(first.url)+'" target="_blank" rel="noopener noreferrer">'+esc(first.title)+' ↗</a> · '+log.rows.length+' 个版本 · 同指纹 '+log.rows.filter(r=>r.kind==='文件指纹匹配').length+' 条'+(log.truncated?' · 仅查最近 50 条':'')+'</p>')
   const detail=document.createElement('details')
   detail.innerHTML='<summary>逐条核对 SHA-1 指纹</summary>'+log.rows.map(r=>'<p>'+esc(r.at)+' · '+esc(r.kind)+'<br><code>'+esc(r.sha1||'未公开')+'</code></p>').join('')
   entry.append(detail);root.append(entry);continue
  }
  for(const r of log.rows){
   entry.insertAdjacentHTML('beforeend','<div class="resultLink">'+esc(r.kind)+' · <a href="'+esc(r.url)+'" rel="noopener noreferrer" target="_blank">'+esc(r.title)+' ↗</a>'+(r.filePage?' · <a target="_blank" rel="noopener noreferrer" href="'+esc(r.filePage)+'">查看文件版本</a>':'')+(r.at?'<br>该文件版本日期 '+esc(r.at.slice(0,10)):'')+'</div>')
   const target=entry.lastElementChild
   if(r.filePage||log.provider==='commons')button(target,'追踪历史版本',()=>prepare(r.filePage||r.url))
   const note=document.createElement('small')
   note.textContent=r.verification?.label||''
   note.style.display='block'
   const file=document.createElement('input')
   file.type='file';file.accept='image/jpeg,image/png,image/webp'
   file.onchange=()=>verify(p.web.indexOf(log),log.rows.indexOf(r),r,file.files[0],note)
   button(target,'选择本地候选图比对',()=>file.click())
   target.append(note)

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
 const name=el('publicFilename')
 name.value=''
 function prepare(file){
  choice.value='versions';describe();name.value=file;name.focus();name.scrollIntoView({block:'center'})
 }
 choice.value='commons'
 el('visionChoice').disabled=true
 go.disabled=true
 local.textContent='比对本机历史中…'
 async function verify(log,row,r,file,note){
  if(!file||busy||items[idx]!==d)return
  if(file.size>16*1024*1024){note.textContent='请选择 16 MB 以内的图片';return}
  busy=true;go.disabled=true;el('originClose').disabled=true
  note.textContent='正在本机比对图像特征…'
  try{
   const src=await new Promise((resolve,reject)=>{
    const reader=new FileReader()
    reader.onload=()=>resolve(reader.result);reader.onerror=reject;reader.readAsDataURL(file)
   })
   const out=await api('origin',{...payload,provider:'verify',log,row,url:r.url,file:src})
   r.verification=out.verification;p.joint=out.joint
   note.textContent=r.verification.label
   paint()
  }catch{note.textContent='比对未完成，请检查文件格式和尺寸。'}
  finally{busy=false;go.disabled=false;el('originClose').disabled=false}
 }
 originHistory(p,verify,prepare)
 dlg.showModal()
 dlg.scrollTop=0
 if(past)el('webMatches').scrollIntoView({block:'nearest'})
 function describe(){
  name.hidden=choice.value!=='versions'
  el('originNotice').textContent=choice.value==='versions'?'仅向 Wikimedia Commons 发送公开文件名，查询最近 50 条上传记录。文件指纹在本机比对，不发送图片。':choice.value==='bailian'?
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
  local.textContent=(result.matches.length?'':'本机未找到匹配。')+'全量比对文件与构图指纹，局部裁剪仅补查最近 8 条图片，最多展示 4 条。'
  for(const m of result.matches){
   const row=document.createElement('div')
   row.className='matchRow'
   const thumb=new Image();thumb.src=m.image;row.append(thumb)
   const caption=document.createElement('div')
   caption.innerHTML='<strong>'+(m.exact?'文件完全一致':m.geometry?'局部对应 · '+Number(m.geometry.inliers)+' 对特征点，可能经过裁剪':'构图相似，需人工核对')+'</strong><br><small>本机保存于 '+esc(new Date(m.time).toLocaleString('zh-CN'))+'</small>'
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
  if(choice.value==='versions'&&!name.value.trim()){name.focus();status.textContent='请先填写公开文件名或文件页链接。';return}
  busy=true;go.disabled=true;choice.disabled=true;el('originClose').disabled=true
  status.textContent='正在查询匹配记录…'
  try{
   const r=await api('origin',{...payload,provider:choice.value,filename:choice.value==='versions'?name.value.trim():undefined,confirmed:true})
   if(r.error)throw Error(r.error)
   ;(p.web??=[]).push(r.result)
   p.joint=r.joint
   paint();originHistory(p,verify,prepare)
   el('originTitle').textContent=p.joint.headline
   status.textContent='已保存本次结果'
   el('webMatches').firstElementChild?.scrollIntoView({block:'nearest'})
  }catch(e){status.textContent=e.message}
  finally{busy=false;go.disabled=false;choice.disabled=false;el('originClose').disabled=false}
 }
}
el('originClose').onclick=()=>el('origins').close()
el('origins').oncancel=e=>{if(busy)e.preventDefault()}


function screenRecord(v){
 if(v.weakReview!==undefined)return '两版合成通道均命中时，PE Tiny 两次分值较低者达到 0.80 提示联合复查，达到 0.50 但未达 0.80 仅列弱线索。分值不代表生成概率。'
 if(v.crossReview!==undefined)return '合成通道两次命中且 PE Tiny 两次分值均 ≥ 0.80 时追加复查。OpenFake 历史回放中，开发组生成图提示从 21/91 到 38/91，另 60 张从 9/32 到 10/32。117 张真实图中 5 张跳过，其余 112 张未触发提示。跳过样本计入总数，另取未参与调参的同源 60 张，生成图提示从 7/31 到 12/31，27 张真实图未触发，2 张跳过。样本有限，不能据此确认真伪。'
 return v.binaryPasses?'默认方案 · OpenFake 开发组 180 张，生成图提示 21/91，真实图误报 0/89，跳过 5 张。新增验证组 60 张，生成图提示 9/32，真实图误报 0/28，跳过 0 张。短边不足 256 像素时跳过，仍计入总数。样本有限，未命中不能证明真实。':'历史筛查使用来源分类和 PE Tiny。原 180 张回测中，91 张生成图有 21 张提示，89 张真实图中未观察到误报。'
}
