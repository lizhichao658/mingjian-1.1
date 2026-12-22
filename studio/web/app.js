const $=s=>document.querySelector(s), el=id=>$('#'+id)
const paths={plus:'M12 4V20M4 12H20',arrow:'M12 20V4M5 11L12 4L19 11',book:'M12 6Q7 3 2 5V19Q7 17 12 20Q17 17 22 19V5Q17 3 12 6V20',search:'M18 10A8 8 0 1 1 2 10A8 8 0 1 1 18 10M16 16L22 22',fold:'M3 4H21V20H3ZM9 4V20',shield:'M12 2L21 6Q21 19 12 22Q3 19 3 6ZM8 12L11 15L16 9'}
document.querySelectorAll('i').forEach(i=>i.innerHTML='<svg width="19" height="19" viewBox="0 0 24 24"><path d="'+paths[i.getAttribute('i')]+'" stroke="currentColor" fill="none" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/></svg>')
const examples=[
 ['营销自检','这张海报有风险吗？','tea.png','#ff963f','M5 18L19 4H35V20L21 34Z M27 12a2 2 0 1 0 .1 0'],
 ['新闻核验','照片日期对得上吗？','date.png','#5269fb','M5 6H33V34H5ZM11 13H27M11 20H27M11 27H21'],
 ['综合研判','排名有哪些依据？','rank.png','#16bfa4','M3 6H32V30H3ZM4 26L14 16L22 24L27 19L32 25M24 13h1']]
let chat='',items=[],list=[],image='',busy=false
let input=el('input'),kind=el('kind'),mode=el('mode')
const esc=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
function button(parent,title,fn){let b=document.createElement('button');b.textContent=title;b.onclick=()=>{if(!busy)fn()};parent.append(b);return b}
async function api(action,obj={}){
 let r=await fetch('/api',{method:'POST',headers:{'X-MJ':'1'},body:JSON.stringify({chat,action,...obj})})
 let v=await r.json();if(!r.ok)throw Error(v.error);return v
}
function attach(src='',copy=false){if(src&&document.body.classList.contains('daily'))switchView(false);resetRef();previewOnly=copy;image=src;el('attach').hidden=!src;el('thumb').src=src}
const demo=async name=>load(await (await fetch(name)).blob())
examples.forEach(([m,t,f,color,path],i)=>{
 let b=button(el('grid'),'',()=>{mode.value=m;mode.onchange();input.value=t;demo(f)})
 b.innerHTML='<svg width="48" height="46" viewBox="0 0 44 44"><defs><linearGradient id="p'+i+'" x2="1" y2="1"><stop stop-color="'+color+'" stop-opacity=".45"/><stop offset="1" stop-color="'+color+'"/></linearGradient></defs><g transform="translate(3 3) rotate(-10 20 20)"><rect x="6" y="7" width="31" height="30" rx="7" fill="'+color+'" opacity=".15"/><path fill="url(#p'+i+')" fill-rule="evenodd" stroke="white" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" d="'+path+'"/></g></svg><div>'+m+'<small>'+t+'</small></div>'
})
el('remove').onclick=()=>attach()
el('upload').onclick=()=>el('file').click()
el('file').onchange=e=>{receive(e.target.files[0]);e.target.value=''}
document.ondragover=e=>e.preventDefault()
document.ondrop=e=>{e.preventDefault();receive(e.dataTransfer.files[0])}
document.onpaste=e=>{if(e.clipboardData.files.length)load(e.clipboardData.files[0])}
el('fold').onclick=()=>document.body.classList.toggle('hide')
if(innerWidth<=950)el('fold').click()
matchMedia('(max-width:950px)').addEventListener('change',e=>document.body.classList.toggle('hide',e.matches))
function historyView(){
 let r=el('recent');r.replaceChildren()
 for(let [id,t] of list){
 t=t.trim()||'图片研判'
 if(!t.includes(el('filter').value))continue
 let d=document.createElement('div');r.append(d);if(id===chat)d.className='active'
 button(d,t,async()=>show(await api('open',{chat:id})))
 button(d,'×',async()=>{if(confirm('删除本机的这条会话和附件？')){await api('delete',{chat:id});if(chat===id)show();refresh()}}).title='删除会话'
 }
}
async function refresh(){list=await api('list');historyView()}
el('filter').oninput=historyView
el('fresh').onclick=()=>{if(!busy)show()}
function cards(arr){
 return arr.map(k=>'<details><summary>'+esc(k.title)+'</summary><small>'+esc(k.id)+' · '+esc(k.status)+'</small>'+esc(k.body)+(/^https?:\/\//.test(k.url)?'<br><a target="_blank" rel="noreferrer" href="'+esc(k.url)+'">打开原始来源 ↗</a>':'')+'</details>').join('')
}
el('library').onclick=()=>$('dialog').showModal()
el('closeKB').onclick=()=>$('dialog').close()
$('form').onsubmit=async e=>{e.preventDefault();el('hits').textContent='检索中…';try{el('hits').innerHTML=cards(await api('search',{text:$('form input').value}))||'当前知识库未收录匹配条文，请核对法规名称、条号或查阅官方原文。'}catch{el('hits').textContent='暂时无法检索，请检查本机知识库和向量模型。'}}
function inspect(n,latest=n,focus='',manual=true){
 let d=items[n],side=el('side')
 side.innerHTML='<h3>证据详情 · 第 '+(n+1)+' 轮</h3>'
 let tabs=sources(side,latest,items[latest])
 for(let b of tabs.children)b.classList.toggle('selected',+b.dataset.index===n)
 if(!d.image||d.text)side.insertAdjacentHTML('beforeend','<div class="excerpt">'+esc(d.image?d.text:d.raw)+'</div>')
 if(d.image){
 let canvas=document.createElement('canvas'),im=new Image(),ctx=canvas.getContext('2d')
 side.append(canvas)
 function draw(type,index){
 if(!im.naturalWidth)return
 let w=canvas.width=im.width,h=canvas.height=im.height
 ctx.drawImage(im,0,0)
 if(type==='框')d.boxes.forEach(([word,pts],i)=>{
 ctx.beginPath();pts.forEach(([x,y])=>ctx.lineTo(x*w,y*h));ctx.closePath()
 ctx.lineWidth=w/400;ctx.strokeStyle='#345bff';ctx.stroke();ctx.fillStyle=index===i?'#ffac4466':'#5877ff22';ctx.fill()
 })
 if(type==='热'){
 let map=d.news.cam,tmp=document.createElement('canvas');tmp.width=map[0].length;tmp.height=map.length
 let t=tmp.getContext('2d')
 map.forEach((row,y)=>row.forEach((v,x)=>{t.fillStyle='hsla('+(220-220*v)+',95%,50%,'+(.1+.56*v)+')';t.fillRect(x,y,1,1)}))
 ctx.drawImage(tmp,0,0,w,h)
 }
 }
 let hit=Number.isInteger(focus)?focus:focus?d.boxes.findIndex(([word])=>word.replace(/\s/g,'').includes(focus)):-1
 im.onload=()=>draw('框',hit);im.src=d.image
 if(d.photo)button(side,'图像核验',()=>openPhoto(d))
 button(side,'预览',()=>draw());button(side,'识别框',()=>draw('框'))
 if(d.news?.cam?.length)button(side,'关注热图',()=>draw('热'))
 side.insertAdjacentHTML('beforeend','<h5>识别文本 · 点击定位并追问</h5>')
 d.boxes.forEach(([word],i)=>button(side,word,()=>{draw('框',i);ask('如何核实“'+word+'”？')}).classList.toggle('focusWord',i===hit))
 }
 side.insertAdjacentHTML('beforeend',(d.news?'<p>新闻模型风险分 '+(d.news.score*100).toFixed(2)+'%<br>热图显示分类模型关注区域，不代表篡改或真伪。</p>':'')+(d.rules||[]).map(r=>'<details><summary>规则 · '+esc(r.matchedText)+'</summary>'+esc(r.reason)+'<small>'+esc(r.lawRef)+'</small></details>').join('')+(d.cards.length?'<h5>相关资料 · 仅供查证</h5>'+cards(d.cards):'<p>未找到足够相关的本地资料。</p>'))
 side.insertAdjacentHTML('beforeend',processLog(d))
 side.scrollTop=0
 if(!manual&&d.lookups?.length)sourceSide(d,n,d.lookups.at(-1))
 if(manual&&innerWidth<=720)side.scrollIntoView()
}
function ask(t){kind.value='追问';kind.onchange();input.value=t;input.focus()}
function inspectEvidence(n,manual=true){
 const d=items[n],ref=d.anchors?.[0]
 inspect(ref?.round??d.scopeRound??n,n,ref?.index??'',manual)
}
function show(v){
 el('maskText').hidden=true;chat=v?.chat||'';items=v?.items||[];attach();input.value=''
 document.body.classList.toggle('chat',!!items.length)
 if(innerWidth<=950)document.body.classList.add('hide')
 kind.value=items.length?'追问':'分析';mode.value=items.at(-1)?.mode||'综合研判'
 kind.onchange()
 let feed=el('feed');feed.replaceChildren()
 items.forEach((d,n)=>{
 feed.insertAdjacentHTML('beforeend','<div class="bubble">'+(d.proofTarget?'关联第 '+(d.origin+1)+' 轮 '+esc(d.proofTarget)+' · 待核验<br>':'')+(d.image?'<img src="'+d.image+'">':'')+esc(d.text)+'</div><b>明鉴 AI　·　'+esc(d.mode)+' / '+d.kind+'</b>')
 if(d.trace?.length||d.fact?.calendar){
  const roles=Object.keys(d.models||{}).filter(k=>d.models[k])
  const localAnswer=d.trace.some(t=>t.name==='本地问答'&&t.ok)&&!d.notes?.some(x=>x.includes('本地问答暂不可用'))
  const usage=d.fact?.calendar?'本机日历 · 未联网':roles.length?'云端已参与 · '+roles.join('、'):[d.cloud?'云端未返回有效结果':'',localAnswer?'本地千问已参与':'本地核验 · 未使用生成式回答'].filter(Boolean).join(' · ')
  const label=document.createElement('small')
  label.textContent=usage
  label.style.cssText='font-size:12px;color:inherit;opacity:.8;margin-left:10px;font-weight:400'
  feed.lastElementChild.append(label)
 }
 if(d.trace?.length)button(feed.lastElementChild,'协作记录 ↗',()=>showWorkflow(n)).className='workflowOpen'
 const reply=review(d,n);photoCard(reply,d);mapLaunch(reply,d,n);arrangeResult(reply,d,n);addLookup(reply,d,n);feed.append(reply)
 let row=document.createElement('div');row.className='actions';feed.append(row)
 if(d.mode==='营销自检'&&d.kind==='分析'&&!reply.querySelector('.investLaunch'))button(row,'文案整改',()=>openRepair(n))
 button(row,'联网溯源',()=>startLookup(n)).className='online'
 button(row,'查看依据',()=>inspectEvidence(n))
 if(d.coverage?.length)button(row,'定位主张',()=>inspect(d.origin,n,d.coverage[0].target==='全国'?'全国':'连续'))
 if(d.flags?.some(f=>f.startsWith('优惠条件')))button(row,'定位门槛',()=>inspect(d.origin,n,'满'))
 if(n!==items.length-1){if(d.kind==='分析')button(row,'修改复检',()=>revise(d.origin??n));return}
 button(row,'追问',()=>ask('为什么这么判断？'))
 if(d.kind==='补证')button(row,'对比补证',()=>ask('补证后有什么变化？'))
 if(items[d.origin??n]?.reviews?.some(r=>r.signal))button(row,'查补证进度',()=>ask('补证进度'))
 button(row,'补充证明',()=>{kind.value='补证';kind.onchange();input.focus()})
 if(d.kind==='分析'&&d.mode==='营销自检'&&d.image&&!d.diff&&d.raw.includes('青岚茶社'))button(row,'载入示例证明',()=>{kind.value='补证';kind.onchange();demo('proof.png')})
 if(d.kind==='分析'||Number.isInteger(d.origin))button(row,'修改复检',()=>revise(d.origin??n))
 })
 if(items.length){inspectEvidence(items.length-1,false);feed.scrollTop=Math.max(0,feed.scrollTop+feed.lastElementChild.previousElementSibling.previousElementSibling.getBoundingClientRect().top-feed.getBoundingClientRect().top-12);if(innerWidth<=720)$('section').scrollTop=0}
 historyView()
 window.updateDaily?.()
}
function proofOptions(){
 const picker=el('proofTarget')
 picker.replaceChildren(new Option('通用补证 · 核对整组材料',''))
 const origin=items.findLastIndex(d=>d.kind==='分析')
 picker.dataset.origin=origin
 if(kind.value==='补证')for(const row of items[origin]?.reviews||[]){
  if(row.signal)picker.add(new Option('关联 '+row.source.id+' · '+row.source.quote,row.source.id))
 }
 picker.onchange=()=>{
  const row=items[origin]?.reviews?.find(r=>r.source.id===picker.value)
  input.placeholder=row?.critic?.request||row?.judge?.question||row?.source.gap||'上传证明，或描述新的证据…'
 }
 picker.hidden=picker.length<2
 picker.title='云端复核会按原句和类型对照，仍核验整组材料'
}
kind.onchange=()=>{proofOptions();resetRevision();mode.disabled=kind.value!=='分析';input.placeholder=kind.value==='分析'?'粘贴文案、描述问题，或拖入图片、PDF…':kind.value==='追问'?'围绕最近一次分析继续提问…':'上传证明，或描述新的证据…'}
let smartEnabled=false
function setSmart(enabled){
 smartEnabled=enabled
 if(!enabled)el('autoSource').checked=false
 el('smartToggle').textContent=enabled?(el('autoSource').checked?'智能研判 + 自动溯源 · 关闭':'智能研判 · 点击关闭'):'本地模式 ▾'
 el('smartToggle').setAttribute('aria-pressed',String(enabled))
 el('smartToggle').style.color=enabled?'#5476f7':''
 el('status').textContent=enabled?'Enter 智能研判':'Enter 本地发送'
 el('send').title=enabled?'智能研判 · 按量计费':'本地发送'
 el('cloud').textContent=enabled?'仅本地发送':document.body.classList.contains('daily')?'云端回答':'云端研判'
}
el('smartToggle').onclick=()=>{if(!busy)smartEnabled?setSmart(false):el('smartConsent').showModal()}
el('smartConsent').onclose=()=>{if(!smartEnabled)el('autoSource').checked=false}
el('stayLocal').onclick=()=>el('smartConsent').close()
el('enableSmart').onclick=()=>{el('smartConsent').close();setSmart(true)}
function ordinarySend(){
 if(!smartEnabled)return send()
 if(image||reference||kind.value!=='分析'||revision!==null)return confirmCloud()
 return send(true,true)
}
async function send(cloud=false,smart=false){
 if(busy||loadingFile||(!input.value.trim()&&!image))return
 busy=true;input.disabled=true;el('status').textContent=cloud?'云端处理中…':'本地处理中…';el('send').textContent='···';el('composer').inert=true
 const job=crypto.randomUUID(),stopActivity=activity(job)
 try{const response=await api('send',{job,daily:document.body.classList.contains('daily'),cloud,smart,autoSource:smart&&el("autoSource").checked,revision,proofTarget:kind.value==='补证'?el('proofTarget').value:'',proofOrigin:Number(el('proofTarget').dataset.origin),text:input.value,kind:kind.value,mode:mode.value,image,reference,previewOnly,version:items.length});stopActivity();show(response);await refresh()}
 catch(e){stopActivity();alert(e.message)}
 finally{el('composer').inert=false;busy=false;input.disabled=false;setSmart(smartEnabled);el('send').innerHTML='<svg width="19" height="19"><path d="M9 17V2M2 9L9 2L16 9" stroke="white" stroke-width="2" fill="none"/></svg>'}
}
input.onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();ordinarySend()}}
el('send').onclick=ordinarySend
el('cloud').onclick=()=>smartEnabled?send():confirmCloud()
el('cancelCloud').onclick=()=>el('consent').close()
el('agreeCloud').onclick=()=>{el('consent').close();send(true)}
el('revision').onclick=resetRevision
mode.onchange=()=>{
 resetRevision()
 if(mode.value==='新闻核验')api('warmNews').catch(()=>{})
}
el('exportText').onclick=()=>{
 let text=items.map((d,i)=>[i+1+' · '+d.mode+' / '+d.kind,d.raw,d.answer,photoReport(d),sourceText(d),diffText(d.diff),...(d.diff?.changes||[]).map(c=>'修改前 · '+c.before+'\n修改后 · '+c.after),d.question||'',...(d.trace||[]).map(t=>t.name+' '+(t.ok?t.ms+'ms':'未完成')),...(d.coverage||[]).map(r=>[r.target,r.seen||'未提取到',r.state].join(' · ')),...d.notes,d.news?'新闻模型风险分 '+d.news.score+'，仅供参考':'','检索线索',...d.cards.map(c=>[c.id,c.title,c.url].join(' '))].join('\n')).join('\n\n')
 let link=document.createElement('a');link.href=URL.createObjectURL(new Blob(['明鉴 AI · 研判记录（仅供参考）\n'+text],{type:'text/plain'}));link.download='明鉴研判记录.txt';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),3000)
}
refresh()

