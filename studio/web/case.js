const caseDialog=el('caseDialog')
function activity(job){
 const bar=el('activity'),begin=Date.now()
 let done=false,requesting=false
 bar.hidden=false
 bar.innerHTML='<div class="grow"><img alt="" src="mark.svg"></div><div class="stageLog">正在提交本轮材料…</div>'
 const owner=chat
 const preview=document.createElement('div')
 preview.className='localPreview'
 preview.setAttribute('role','status')
 preview.hidden=true
 el('composer').before(preview)
 function present(data){
  if(!preview.hidden||!data?.lines?.length)return
  const title=document.createElement('strong')
  title.textContent=data.limited?'本地初查 · 部分检查未完成':'本地初查 · 等待云端复核'
  preview.append(title)
  for(const line of data.lines){
   const entry=document.createElement('div')
   entry.textContent=line
   preview.append(entry)
  }
  if(data.more){
   const more=document.createElement('small')
   more.textContent='另有 '+data.more+' 条提示，完成后可查看全部'
   preview.append(more)
  }
  preview.hidden=false
 }
 const log=bar.lastElementChild
 const branch=bar.firstElementChild
 let seen=''
 async function tick(){
  if(done||requesting)return
  requesting=true
  try{
   const current=await api('progress',{job})
   if(done||chat!==owner)return
   present(current._preview)
   const names=Object.entries(current).filter(([key])=>key!=='_preview')
   const finished=names.filter(([,state])=>state==='done')
   const pending=names.filter(([,state])=>state!=='done')
   const tasks=[...finished.slice(-2),...pending]
   const signature=JSON.stringify(names)
   if(signature!==seen){
    seen=signature
    branch.innerHTML=taskTree(names)
    branch.title=names.map(([name,state])=>name+' · '+({running:'进行中',done:'已完成',failed:'未完成'}[state]||state)).join('\n')
   }
   log.innerHTML=tasks.map(([name,state])=>{
    const label=state==='done'?'✓ ':state==='failed'?'未完成 · ':'进行中 · '
    return '<span class="runTask '+esc(state)+'">'+label+esc(name)+'</span>'
   }).join(' ')+' '+(pending.some(([,s])=>s==='running')?'':'整理中 · ')+finished.length+' 项完成 · '+((Date.now()-begin)/1000).toFixed(1)+' 秒'
  }catch{}finally{requesting=false}
 }
 const early=setTimeout(tick,180)
 const t=setInterval(tick,420)
 return ()=>{done=true;clearTimeout(early);clearInterval(t);bar.hidden=true;preview.remove()}
}
function mapLaunch(node,d,n){
 if(!d.investigation)return
 const panel=document.createElement('div')
 panel.className='investLaunch'
 panel.innerHTML='<div><small>研判路径　/　'+esc(d.route.direction)+'</small><strong>'+d.investigation.claims.length+' 项核验内容　·　'+d.trace.filter(t=>t.ok).length+' 项检查完成</strong></div>'
 button(panel,'查看证据树 →',()=>openMap(n)).className='blue'
 node.prepend(panel)
}
function graphLink(elm,label,n,i){
 button(elm,label,()=>{caseDialog.close();inspect(i.round,n,Number.isInteger(i.box)?i.box:'')})
}
function openMap(n,selected=0,ruleId=null,linkIndex=-1){
 const d=items[n],invest=d.investigation
 const title=el('caseTitle'),left=el('claimList'),center=el('links'),detail=el('nodeDetail')
 title.textContent='第 '+(n+1)+' 轮 · '+d.mode
 el('caseRoute').textContent=d.route.reason+'　·　'+d.route.direction
 const flow=el('caseFlow');flow.replaceChildren()
 const steps=el('caseSteps')
 steps.open=innerWidth>820
 steps.querySelector('summary').textContent='检查记录 · '+d.trace.filter(t=>t.ok).length+' / '+d.trace.length+' 项完成'
 for(const t of d.trace){
  const tag=document.createElement('span')
  tag.className=t.ok?'':'failed'
  tag.textContent=(t.ok?'✓ ':'× ')+t.name+' '+(t.ms<1000?t.ms+'ms':(t.ms/1000).toFixed(1)+'s')
  flow.append(tag)
 }
 left.replaceChildren()
 el('claimCount').textContent=invest.total>invest.claims.length?'优先展示 '+invest.claims.length+' / '+invest.total:invest.claims.length+' 项'
 function selectClaim(k){
  const c=invest.claims[k]
  for(const [i,b] of Array.from(left.children).entries())b.classList.toggle('picked',i===k)
  center.replaceChildren()
  const nodes=c.links.slice()
  for(let i=d.origin;i<=n;i++){
   for(const log of items[i].lookups||[]){
    if((log.claim||log.query).trim()!==c.quote.trim())continue
    for(const r of log.rows)nodes.push({label:r.host,state:r.state,detail:r.quote||r.snippet,reason:(log.claim&&log.claim!==log.query?'检索条件「'+log.query+'」 · ':'')+r.reason,url:r.url,round:i})
   }
  }
  if(!nodes.length)nodes.push({label:'证据缺口',state:'待查证',detail:'尚无直接对应这段原文的证明。可核对原始发布记录或补充材料。',round:d.origin,box:c.box})
  function selectEvidence(i){
   for(const [j,b] of Array.from(center.children).entries())b.classList.toggle('picked',i===j)
   requestAnimationFrame(drawTree)
   const e=nodes[i]
   detail.innerHTML='<div class="eyebrow">核对依据　/　第 '+(e.round+1)+' 轮</div><h3>'+esc(e.label)+'</h3><div class="originQuote">'+esc(c.quote)+'</div><p>'+esc(e.detail)+'</p><p>'+esc(e.reason||'')+'</p>'
   if(e.url)detail.insertAdjacentHTML('beforeend','<a href="'+esc(e.url)+'" target="_blank" rel="noreferrer">查看网页原文 ↗</a>')
   else graphLink(detail,'查看对应材料 ↗',n,e)
   detail.insertAdjacentHTML('beforeend','<div class="checkBack"><strong>反向核对</strong><div>'+esc(c.challenge)+'</div></div>')
   const ops=document.createElement('div')
   ops.className='nodeOps';detail.append(ops)
   button(ops,'逐句溯源',()=>{caseDialog.close();startLookup(n);el('lookupText').value=c.quote.slice(0,180)}).className='blue'
   button(ops,'查找反证',()=>{caseDialog.close();startLookup(n);el('lookupText').value=c.quote.slice(0,180);el('counterQuery').checked=true})
   if(!items.slice(n+1).some(t=>t.kind==='分析')){
    button(ops,'追问依据',()=>{caseDialog.close();ask('关于“'+c.quote+'”，'+c.challenge)})
    button(ops,'补充证明',()=>{caseDialog.close();kind.value='补证';kind.onchange();input.focus()})
   }
   if(c.guides?.length)detail.insertAdjacentHTML('beforeend','<h5>同主题资料 · 仅供查证</h5>'+cards(c.guides))
   detail.scrollTop=0
  }
  nodes.forEach((e,i)=>{
   const b=button(center,'',()=>selectEvidence(i))
   b.innerHTML='<small>'+esc(e.label)+'　·　'+esc(e.state)+'</small><div>'+esc(e.detail)+'</div>'
  })
  center.scrollLeft=center.scrollTop=0
  const target=k===selected&&linkIndex>=0&&linkIndex<nodes.length?linkIndex:ruleId&&k===selected?nodes.findIndex(e=>e.ruleId===ruleId):-1
  selectEvidence(Math.max(0,target))
  if(target>=0)center.scrollTop=center.children[target].offsetTop-center.children[0].offsetTop
 }
 invest.claims.forEach((c,i)=>{
  const web=items.slice(d.origin??n,n+1).flatMap(x=>x.lookups||[]).filter(l=>(l.claim||l.query).trim()===c.quote.trim())
  const states=new Set(web.flatMap(l=>l.rows.filter(r=>r.quote).map(r=>r.state)))
  const hint=states.has('冲突')?(states.has('支持')?'网页引文有分歧':'有冲突引文'):states.has('支持')?'有支持引文':'缺少直接引文'
  const b=button(left,'',()=>selectClaim(i))
  b.innerHTML='<small>'+String(i+1).padStart(2,'0')+'　'+esc(c.types.join(' / '))+'</small><div>'+esc(c.quote)+'</div><em>'+esc(c.previous&&c.previous!==c.status?c.previous+' → ':'')+esc(c.status)+'</em>'+(web.length?'<small class="webHint">'+hint+'</small>':'')
 })
 selectClaim(selected)
 el('mapHint').textContent='建议下一步 · '+d.next.join('　')
 caseDialog.showModal()
 const active=left.querySelector('.picked')
 if(active)active.scrollIntoView({block:'nearest',inline:'nearest'})
 requestAnimationFrame(drawTree)
}
el('caseClose').onclick=()=>caseDialog.close()


document.addEventListener('DOMContentLoaded',()=>{
 const dlg=el('exportDialog'),note=el('exportNote'),pdf=el('exportPDF')
 el('report').onclick=()=>{if(!busy){note.textContent='';dlg.showModal()}}
 el('exportClose').onclick=()=>dlg.close()
 pdf.onclick=async()=>{
  pdf.disabled=true;note.textContent='正在本机排版…'
  try{
   const res=await fetch('/api',{method:'POST',headers:{'X-MJ':'1'},body:JSON.stringify({action:'pdf',chat,version:items.length})})
   if(!res.ok||!res.headers.get('Content-Type').includes('application/pdf'))throw Error()
   const link=document.createElement('a')
   link.href=URL.createObjectURL(await res.blob())
   link.download=res.headers.get('Content-Disposition').split('"')[1]
   link.click();setTimeout(()=>URL.revokeObjectURL(link.href),10000)
   note.textContent='已生成 '+link.download
  }catch{note.textContent='生成失败。请重新打开会话，检查本机 Edge 和 Playwright 是否可用。'}
  finally{pdf.disabled=false}
 }
})

// Route edges through the column gutters, using live positions after scrolling.
const treeGrid=caseDialog.querySelector('.caseGrid')
const wires=document.createElementNS('http://www.w3.org/2000/svg','svg')
wires.id='wires'
wires.setAttribute('aria-hidden','true')
treeGrid.append(wires)
function drawTree(){
 if(!caseDialog.open||innerWidth<=820)return
 const frame=treeGrid.getBoundingClientRect()
 const left=el('claimList'),middle=el('links')
 const root=left.querySelector('.picked'),chosen=middle.querySelector('.picked')
 if(!root||!chosen)return
 function point(element,list,right){
  const box=element.getBoundingClientRect(),clip=list.getBoundingClientRect()
  const y=Math.max(clip.top+5,Math.min(clip.bottom-5,box.top+box.height/2))
  return [(right?box.right:box.left)-frame.left,y-frame.top]
 }
 function curve([x,y],[a,b],active){
  const mid=(x+a)/2,color=active?'#4264ed':'#afc5ed'
  return '<path d="M'+x+' '+y+' C'+mid+' '+y+' '+mid+' '+b+' '+a+' '+b+'" fill="none" stroke="'+color+'" stroke-width="'+(active?2.5:1.5)+'"/><circle cx="'+a+'" cy="'+b+'" r="4" fill="'+color+'" stroke="white"/>'
 }
 const start=point(root,left,true),clip=middle.getBoundingClientRect()
 let paths=''
 for(const b of middle.children){
  const r=b.getBoundingClientRect()
  if(r.bottom>clip.top&&r.top<clip.bottom)paths+=curve(start,point(b,middle,false),b===chosen)
 }
 const target=el('nodeDetail').getBoundingClientRect()
 wires.innerHTML=paths+curve(point(chosen,middle,true),[target.left-frame.left,target.top-frame.top+53],true)
}
for(const id of ['links','claimList'])el(id).addEventListener('scroll',()=>requestAnimationFrame(drawTree))
new ResizeObserver(drawTree).observe(treeGrid)
