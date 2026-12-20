function arrangeResult(node,d,n){
 const title=node.querySelector(':scope > h3')
 if(!title)return
 const photo=node.querySelector('.photoSummary')
 const map=node.querySelector('.investLaunch')
 const matrix=node.querySelector('.matrix')
 const fields=d.photo?.fields||[]
 const mismatch=fields.find(f=>!f.same)
 const claims=d.investigation?.claims||[]
 const conflict=claims.some(c=>c.links?.some(e=>e.state==='冲突'))
 const focus=claims.find(c=>mismatch&&c.quote.includes(mismatch.text))||claims.find(c=>c.status==='范围不足')||claims.find(c=>c.status==='待补充')||claims[0]
 const header=document.createElement('div')
 header.className='resultLead'
 const issue=conflict||mismatch||matrix||d.flags?.length||d.rules?.length
 header.dataset.tone=conflict||mismatch?'difference':issue?'check':'review'
 const status=d.fact?d.fact.status||(d.fact.mismatch?'称谓有误':'有资料支持'):conflict?'来源有分歧':mismatch?'图文有差异':matrix?(d.coverage.every(r=>r.state==='待核实')?'口径待核实':'依据待补全'):issue?'需要核对':'核验摘要'
 const meta=document.createElement('div')
 meta.className='resultMeta'
 meta.innerHTML='<span>'+status+'</span>第 '+(n+1)+' 轮　/　'+esc(d.kind)
 if(mismatch&&!matrix)title.textContent=mismatch.name+'不一致，文字为 '+mismatch.text+'，图中识别为 '+mismatch.ocr
 else if(!matrix&&!d.flags?.length&&!d.rules?.length&&d.photo?.joint)title.textContent='请结合图片来源和技术线索判断'
 else if(matrix&&d.coverage.every(r=>r.seen)&&d.kind==='补证'&&d.coverage.some(r=>r.state==='范围不足'))title.textContent='补充材料仍未覆盖排名主张的全部范围'
 header.append(meta,title)
 if(focus?.quote){
  const quote=document.createElement('div')
  quote.className='claimQuote'
  quote.textContent='核对原文　“'+focus.quote+'”'
  header.append(quote)
 }
 if(map){
  const label=map.querySelector('strong')
  const action=map.querySelector('button')
  map.replaceChildren(label)
  if(claims.length)button(map,'核验清单',()=>openPlan(n)).className='planOpen'
  const origin=d.origin??n
  if(d.mode==='营销自检'&&items[origin]?.kind==='分析')button(map,'文案整改',()=>openRepair(origin)).className='planOpen'
  map.append(action)
  header.append(map)
 }
 node.prepend(header)
 const agents=node.querySelector('.agents')
 if(agents)header.after(agents)
 if(photo){
  if(matrix||d.rules?.length||d.flags?.length){
   const end=node.querySelector('.draft,.follow,.note')
   node.insertBefore(photo,end)
  }else (agents||header).after(photo)
 }
 if(matrix){
  for(const [i,r] of d.coverage.entries()){
   const row=matrix.children[i+1]
   row.dataset.state=r.state
   if(!r.seen)continue
   const cell=row.querySelector('span')
   const previous=cell.querySelector('small')
   cell.replaceChildren()
   if(previous)cell.append(previous)
   const values=r.seen.split('、')
   values.forEach((value,j)=>{
    if(j)cell.append('、')
    for(let k=n;k>d.origin;k--){
     if(!value||items[k].kind!=='补证')continue
     const box=items[k].boxes?.findIndex(([word])=>word.replace(/\s/g,'').includes(value.replace(/\s/g,'')))
     if(box>=0){
      const target=button(cell,value+' ↗',()=>inspect(k,n,box))
      target.title='定位第 '+(k+1)+' 轮图片中的识别文字'
      return
     }
    }
    cell.append(value)
   })
  }
  const next=matrix.nextElementSibling
  const section=document.createElement('div')
  section.className='resultSection'
  section.innerHTML='<strong>证据覆盖范围</strong>'
  button(section,'核对原始材料 ↗',()=>inspect(d.origin??n,n))
  matrix.before(section)
  if(next?.classList.contains('next'))next.insertAdjacentHTML('afterbegin',d.coverage.every(r=>r.state==='待核实')?'<b>核对建议</b>':'<b>还需补充</b>')
 }
 const first=node.querySelector('.point')
 if(first){
  const label=document.createElement('div')
  label.className='resultSection'
  label.innerHTML='<strong>逐项核对</strong>'
  first.before(label)
 }
 const follow=node.querySelector('.follow')
 if(follow&&photo&&!d.photo?.pair&&matrix)photo.before(follow)
}

