function changeList(diff){
 const rows=diff.changes||[]
 return rows.length?'<details class="changes"><summary>查看文字修改 · '+rows.length+' 处</summary>'+rows.map(c=>'<div><del>'+esc(c.before||'（新增）')+'</del><ins>'+esc(c.after||'（移除）')+'</ins></div>').join('')+'</details>':''
}
function openRepair(n){
 const base=items[n],dlg=el('repair'),field=el('repairText'),out=el('repairResult')
 const save=el('repairSave'),test=el('repairTest'),close=el('repairClose'),note=el('repairStatus')
 const context={index:n,version:items.length}
 let checked=null
 el('repairSource').textContent=base.raw.trim()
 el('repairEdits').replaceChildren()
 el('repairTitle').textContent='文案整改 · 第 '+(n+1)+' 轮'
 out.replaceChildren()
 field.value=''
 function lock(on){
  busy=on
  close.disabled=test.disabled=field.disabled=on
  save.disabled=on||checked!==field.value||!field.value.trim()
 }
 field.oninput=()=>{
  checked=null;out.replaceChildren();save.disabled=true
  note.textContent='草稿已变动，请重新复检。'
 }
 async function preview(auto){
  if(busy)return
  checked=null;lock(true)
  note.textContent='正在本地复检，不调用云端模型…'
  try{
   const res=await api('repair',auto?context:{...context,text:field.value})
   if(auto){
    field.value=res.plan.draft
    el('repairEdits').innerHTML=res.plan.edits.map(e=>'<div><strong>'+esc(e.reason)+'</strong><del>'+esc(e.original)+'</del>'+(e.replacement?'<ins>'+esc(e.replacement)+'</ins>':'')+'</div>').join('')||'未找到可自动处理的句子，可手动调整。'
   }
   if(!res.diff){note.textContent='请填写 1 至 3000 字的草稿后复检。';return}
   const diff=res.diff
   const remaining=[...res.flags,...res.rules.map(r=>r.matchedText+' · '+r.suggestion),...res.notes]
   out.innerHTML='<strong>本地复检结果</strong>'+diffText(diff).split('\n').slice(1).map(t=>'<div>'+esc(t)+'</div>').join('')+
    remaining.map(t=>'<p>'+esc(t)+'</p>').join('')+changeList(diff)
   checked=field.value
   note.textContent='预览未写入会话。保存后将新增一轮本地分析。'
  }catch(e){note.textContent=e.message}
  finally{lock(false)}
 }
 test.onclick=()=>preview(false)
 close.onclick=()=>dlg.close()
 dlg.oncancel=e=>{if(busy)e.preventDefault()}
 save.onclick=async()=>{
  if(busy||checked!==field.value||!checked)return
  lock(true)
  try{
   const pending={text:input.value,image,reference,kind:kind.value,mode:mode.value,revision,previewOnly}
   const result=await api('send',{kind:'分析',mode:base.mode,revision:n,version:items.length,text:checked})
   dlg.close();show(result)
   if(pending.text||pending.image||pending.reference){
    kind.value=pending.kind;kind.onchange();mode.value=pending.mode
    input.value=pending.text;attach(pending.image,pending.previewOnly)
    if(pending.reference)resetRef(pending.reference)
    if(pending.revision!=null){
     revision=pending.revision;el('revision').hidden=false
     el('revision').textContent='与第 '+(revision+1)+' 轮对比 · 编辑后重新发送　×'
    }
   }
   await refresh()
  }catch(e){note.textContent=e.message}
  finally{lock(false)}
 }
 dlg.showModal()
 dlg.scrollTop=0
 preview(true)
}
