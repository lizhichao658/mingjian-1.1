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
 localSummary(header,d)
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


function verdictLine(parent,label,text){
 if(!text)return
 const line=document.createElement('div')
 line.className='verdictLine'
 line.innerHTML='<strong>'+esc(label)+'</strong><span>'+esc(text)+'</span>'
 parent.append(line)
}
function localSummary(header,d){
 const block=document.createElement('div')
 block.className='initialReasons'
 const rule=d.rules?.[0],quick=d.models?.快核,review=d.models?.复核
 if(d.fact){
  if(d.fact.mismatch)verdictLine(block,'判断依据',d.fact.cards?.[0]?.body)
 }else if(!d.photo&&!d.coverage?.length){
  const signal=d.reviews?.find(r=>r.signal)
  const why=signal?.judge?.assessment||signal?.source?.gap||review?.assessment||quick?.reason||rule?.reason||d.flags?.[0]?.split('｜').slice(1).join('｜')
  verdictLine(block,quick?'初判理由':'判断依据',why)
  verdictLine(block,review?.rewrite?'建议改写':'核对建议',review?.rewrite||signal?.judge?.question||rule?.suggestion||(!why?'先确认消息发布者、原始出处和日期。':''))
 }
 if(block.childElementCount)header.append(block)
}
function updateConclusion(lead,d,n,box){
 if(!lead)return
 lead.querySelector('.latestEvidence')?.remove()
 const last=d.lookups.at(-1),overview=last.plan?.overview
 const clean=s=>String(s||'').trim().replace(/[。？！?!]+$/,'')
 const whole=d.kind==='分析'&&!d.image&&!d.fact&&!d.rules?.length&&!d.flags?.length&&!d.coverage?.length&&!d.reviews?.length&&
  clean(last.query)===clean(d.raw)&&(!last.claim||clean(last.claim)===clean(d.raw))
 const title=lead.querySelector('h3'),badge=lead.querySelector('.resultMeta span')
 if(!title||!badge)return
 if(!lead.dataset.original){
  lead.dataset.original=title.textContent
  lead.dataset.label=badge.textContent
  lead.dataset.initialTone=lead.dataset.tone
 }
 title.textContent=lead.dataset.original
 badge.textContent=lead.dataset.label
 lead.dataset.tone=lead.dataset.initialTone
 const initial=lead.querySelector('.initialReasons')
 if(initial)initial.hidden=whole
 const prompt=lead.parentElement.querySelector('.localUnverified')
 if(prompt)prompt.hidden=true
 const panel=document.createElement('div')
 panel.className='latestEvidence'
 const groups=overview?.groups||last.rows.flatMap((r,i)=>r.quote?[{state:r.state,refs:[[d.lookups.length,i+1]]}]:[])
 const count=state=>groups.filter(g=>g.state===state).length
 const dispute=count('判读不一')||count('冲突')&&count('支持')
 const conclusion=overview?.verdict||last.plan?.now||last.summary
 if(whole){
  title.textContent=conclusion
  badge.textContent='联网核验 · 最新'
  lead.dataset.tone=dispute||count('冲突')?'difference':count('支持')?'review':'check'
 }else{
  verdictLine(panel,'检索范围',last.query)
  verdictLine(panel,'该句结果',conclusion)
 }
 if(groups.length){
  const grid=document.createElement('div')
  grid.className='evidenceGrid'
  for(const state of ['支持','冲突','不足','判读不一']){
   if(!count(state)&&state==='判读不一')continue
   const group=groups.find(g=>g.state===state)
   const ref=group?.refs.at(-1)
   const row=ref&&d.lookups[ref[0]-1]?.rows[ref[1]-1]
   const tile=document.createElement(row?'button':'div')
   tile.dataset.state=state
   const label=document.createElement('strong'),detail=document.createElement('span')
   label.textContent=state+' · '+count(state)+' 组'
   detail.textContent=row?(state==='不足'?row.reason:row.quote):'暂无对应引文'
   tile.append(label,detail)
   if(row){
    const hint=document.createElement('small')
    hint.textContent=row.host+' ↗'
    tile.append(hint)
    tile.title='查看检索 '+ref[0]+' 的引文 '+ref[1]
    tile.onclick=()=>{
     if(busy)return
     drawLookup(box,d,n,ref[0]-1)
     sourceSide(d,n,d.lookups[ref[0]-1])
     const target=box.querySelector('[data-ref="'+ref[1]+'"]')
     if(target){target.open=true;target.scrollIntoView({block:'nearest'});target.querySelector('summary').focus()}
    }
   }
   grid.append(tile)
  }
  panel.append(grid)
  const note=document.createElement('small')
  note.textContent='每类展示一条代表引文，组数不代表独立来源数。'
  panel.append(note)
 }
 verdictLine(panel,'下一步',dispute?'核对相反引文的主体、日期和统计范围，找到首发原文后再判断。':last.plan?.step||'补充完整原文或权威发布记录。')
 if(whole&&d.models?.快核){
  const prior=document.createElement('details')
  prior.innerHTML='<summary>查看联网前的模型初判</summary>'
  verdictLine(prior,'模型初判',d.models.快核.status+'。'+d.models.快核.reason)
  panel.append(prior)
 }
 if(dispute&&n===items.length-1)button(panel,'解释来源分歧',()=>ask('刚才两条来源哪里矛盾？')).className='planOpen'
 const map=lead.querySelector('.investLaunch')
 if(map)map.before(panel)
 else lead.append(panel)
}
