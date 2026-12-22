;(()=>{
 const dlg=el('manual'),zoom=el('manualZoom'),nav=el('manualNav'),select=el('manualTopics')
 const page=el('manualPage'),steps=el('manualSteps'),back=el('manualBack'),next=el('manualNext')
 let pages,index=0
 function render(n){
  if(!pages?.[n])return
  index=n
  const d=pages[n]
  select.value=String(n)
  for(const btn of nav.querySelectorAll('button'))btn.setAttribute('aria-current',String(+btn.dataset.page===n))
  el('manualHeading').textContent=d.title
  el('manualIntro').textContent=d.sub
  el('manualHint').textContent=d.note
  el('manualImage').alt=d.title+' 操作示意图'
  el('manualImage').src='manual/'+(n+1)+'.png'
  el('manualLabels').src='manual/'+(n+1)+'.svg'
  steps.replaceChildren()
  for(const [heading,text] of d.steps){
   const li=document.createElement('li'),title=document.createElement('strong')
   title.textContent=heading;li.append(title,text);steps.append(li)
  }
  el('manualCount').textContent=d.topic+'　'+(n+1)+' / '+pages.length
  back.disabled=n===0;next.disabled=n===pages.length-1
  page.scrollTop=0
  const active=nav.querySelector('[aria-current=true]')
  if(active.offsetTop<nav.scrollTop||active.offsetTop+active.offsetHeight>nav.scrollTop+nav.clientHeight)
   nav.scrollTop=Math.max(0,active.offsetTop-55)
 }
 el('manualOpen').onclick=async()=>{
  dlg.showModal()
  if(pages)return render(index)
  el('manualHeading').textContent='正在打开本机手册…'
  try{
   const result=await fetch('manual/pages.json')
   if(!result.ok)throw Error()
   const data=await result.json()
   let group
   data.forEach((d,i)=>{
    if(d.topic!==group){
     group=d.topic
     const label=document.createElement('strong')
     label.textContent=group;nav.append(label)
    }
    const b=document.createElement('button')
    b.textContent=d.title;b.dataset.page=i;b.onclick=()=>render(i);nav.append(b)
    select.add(new Option(d.topic+' · '+d.title,i))
   })
   pages=data
   render(0)
  }catch{el('manualHeading').textContent='手册加载失败，请下载 PDF 或重新打开。'}
 }
 select.onchange=()=>render(+select.value)
 back.onclick=()=>render(index-1)
 next.onclick=()=>render(index+1)
 el('manualClose').onclick=()=>dlg.close()
 el('manualShot').onclick=()=>{
  if(!pages)return
  const large=el('manualLarge')
  large.replaceChildren(...Array.from(el('manualShot').children,img=>{
   const copy=img.cloneNode();copy.removeAttribute('id');return copy
  }))
  zoom.showModal();zoom.scrollTop=zoom.scrollLeft=0
 }
 el('manualShrink').onclick=()=>zoom.close()
 dlg.onkeydown=e=>{
  if(e.target===select)return
  if(e.key==='ArrowLeft'||e.key==='ArrowRight'){
   e.preventDefault();render(index+(e.key==='ArrowLeft'?-1:1))
  }
 }
})()
