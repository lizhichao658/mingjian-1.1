const $=s=>document.querySelector(s), el=id=>$('#'+id)
const paths={plus:'M12 4V20M4 12H20',arrow:'M12 20V4M5 11L12 4L19 11',book:'M12 6Q7 3 2 5V19Q7 17 12 20Q17 17 22 19V5Q17 3 12 6V20',search:'M18 10A8 8 0 1 1 2 10A8 8 0 1 1 18 10M16 16L22 22',fold:'M3 4H21V20H3ZM9 4V20',shield:'M12 2L21 6Q21 19 12 22Q3 19 3 6ZM8 12L11 15L16 9'}
document.querySelectorAll('i').forEach(i=>i.innerHTML='<svg width="19" height="19" viewBox="0 0 24 24"><path d="'+paths[i.getAttribute('i')]+'" stroke="currentColor" fill="none" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/></svg>')
const a=el('art'),c=a.getContext('2d')
a.width=1600;a.height=360
let g=c.createLinearGradient(450,0,1150,0)
;['#90baff00','#55bcff','#3453fe','#8053ff','#4cafff','#92bbff00'].forEach((v,i)=>g.addColorStop(i/5,v))
c.strokeStyle=g;c.globalAlpha=.27;c.lineWidth=1.65
for(let j=0;j<95;j++){
 let u=j/94
 c.beginPath()
 for(let x=-430;x<=430;x++){
 let y=180+Math.sin(x/69+u*2.8)*Math.exp(-x*x/48000)*(155-55*u)+Math.sin(x/92-u*4)*32
 c.lineTo(x+800,y)
 }
 c.stroke()
}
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
function attach(src=''){image=src;el('attach').hidden=!src;el('thumb').src=src}
async function load(file){
 if(busy||!file)return
 try{
 let im=await createImageBitmap(file),canvas=document.createElement('canvas'),s=Math.min(1,1800/Math.max(im.width,im.height))
 canvas.width=im.width*s;canvas.height=im.height*s
 let ctx=canvas.getContext('2d');ctx.fillStyle='white';ctx.fillRect(0,0,canvas.width,canvas.height);ctx.drawImage(im,0,0,canvas.width,canvas.height);im.close()
 attach(canvas.toDataURL('image/jpeg',.94))
 input.focus()
 }catch{alert('无法读取图片，请更换文件。')}
}
const demo=async name=>load(await (await fetch(name)).blob())
examples.forEach(([m,t,f,color,path],i)=>{
 let b=button(el('grid'),'',()=>{mode.value=m;input.value=t;demo(f)})
 b.innerHTML='<svg width="48" height="46" viewBox="0 0 44 44"><defs><linearGradient id="p'+i+'" x2="1" y2="1"><stop stop-color="'+color+'" stop-opacity=".45"/><stop offset="1" stop-color="'+color+'"/></linearGradient></defs><g transform="translate(3 3) rotate(-10 20 20)"><rect x="6" y="7" width="31" height="30" rx="7" fill="'+color+'" opacity=".15"/><path fill="url(#p'+i+')" fill-rule="evenodd" stroke="white" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" d="'+path+'"/></g></svg><div>'+m+'<small>'+t+'</small></div>'
})
el('remove').onclick=()=>attach()
el('upload').onclick=()=>el('file').click()
el('file').onchange=e=>{load(e.target.files[0]);e.target.value=''}
document.ondragover=e=>e.preventDefault()
document.ondrop=e=>{e.preventDefault();load(e.dataTransfer.files[0])}
document.onpaste=e=>{if(e.clipboardData.files.length)load(e.clipboardData.files[0])}
el('fold').onclick=()=>document.body.classList.toggle('hide')
if(innerWidth<=950)el('fold').click()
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
$('form').onsubmit=async e=>{e.preventDefault();el('hits').textContent='检索中…';el('hits').innerHTML=cards(await api('search',{text:$('form input').value}))}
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
 let hit=focus?d.boxes.findIndex(([word])=>word.replace(/\\s/g,'').includes(focus)):-1
 im.onload=()=>draw('框',hit);im.src=d.image
 button(side,'原图',()=>draw());button(side,'识别框',()=>draw('框'))
 if(d.news?.cam?.length)button(side,'关注热图',()=>draw('热'))
 side.insertAdjacentHTML('beforeend','<h5>识别文本 · 点击定位并追问</h5>')
 d.boxes.forEach(([word],i)=>button(side,word,()=>{draw('框',i);ask('如何核实“'+word+'”？')}).classList.toggle('focusWord',i===hit))
 }
 side.insertAdjacentHTML('beforeend',(d.news?'<p>新闻模型风险分 '+(d.news.score*100).toFixed(2)+'%<br>热图显示分类模型关注区域，不代表篡改或真伪。</p>':'')+(d.rules||[]).map(r=>'<details><summary>规则 · '+esc(r.matchedText)+'</summary>'+esc(r.reason)+'<small>'+esc(r.lawRef)+'</small></details>').join('')+'<h5>相关资料 · 仅供查证</h5>'+cards(d.cards))
 side.querySelector('h3').insertAdjacentHTML('afterend',processLog(d))
 side.scrollTop=0
 if(!manual&&d.lookups?.length)sourceSide(d,n,d.lookups.at(-1))
 if(manual&&innerWidth<=720)side.scrollIntoView()
}
function ask(t){kind.value='追问';kind.onchange();input.value=t;input.focus()}
function show(v){
 chat=v?.chat||'';items=v?.items||[];attach();input.value=''
 document.body.classList.toggle('chat',!!items.length)
 if(innerWidth<=950)document.body.classList.add('hide')
 kind.value=items.length?'追问':'分析';mode.value=items.at(-1)?.mode||'综合研判'
 kind.onchange()
 let feed=el('feed');feed.replaceChildren()
 items.forEach((d,n)=>{
 feed.insertAdjacentHTML('beforeend','<div class="bubble">'+(d.image?'<img src="'+d.image+'">':'')+esc(d.text)+'</div><b>明鉴 AI　·　'+esc(d.mode)+' / '+d.kind+'</b>')
 const reply=review(d,n);addLookup(reply,d,n);feed.append(reply)
 let row=document.createElement('div');row.className='actions';feed.append(row)
 button(row,'联网溯源',()=>startLookup(n)).className='online'
 button(row,'查看依据',()=>inspect(n))
 if(d.coverage?.length)button(row,'定位主张',()=>inspect(d.origin,n,d.coverage[0].target==='全国'?'全国':'连续'))
 if(d.flags?.some(f=>f.startsWith('优惠条件')))button(row,'定位门槛',()=>inspect(d.origin,n,'满'))
 if(n!==items.length-1){if(d.kind==='分析')button(row,'修改复检',()=>revise(d.origin??n));return}
 button(row,'追问',()=>ask('关于“'+d.answer.slice(0,100)+'”，这个判断有哪些局限？'))
 button(row,'补充证明',()=>{kind.value='补证';kind.onchange();input.focus()})
 if(d.kind==='分析'&&d.mode==='营销自检'&&d.image&&!d.diff&&d.raw.includes('青岚茶社'))button(row,'载入示例证明',()=>{kind.value='补证';kind.onchange();demo('proof.png')})
 if(d.kind==='分析'||Number.isInteger(d.origin))button(row,'修改复检',()=>revise(d.origin??n))
 })
 if(items.length){inspect(items.length-1,items.length-1,'',false);feed.scrollTop=Math.max(0,feed.scrollTop+feed.lastElementChild.previousElementSibling.previousElementSibling.getBoundingClientRect().top-feed.getBoundingClientRect().top-12);if(innerWidth<=720)$('section').scrollTop=0}
 historyView()
}
kind.onchange=()=>{resetRevision();mode.disabled=kind.value!=='分析';input.placeholder=kind.value==='分析'?'粘贴文案、描述问题，或拖入图片…':kind.value==='追问'?'围绕最近一次分析继续提问…':'上传证明，或描述新的证据…'}
async function send(cloud=false){
 if(busy||(!input.value.trim()&&!image))return
 busy=true;input.disabled=true;el('status').textContent=cloud?'云端处理中…':'本地处理中…';el('send').textContent='···';el('composer').inert=true
 try{show(await api('send',{cloud,revision,text:input.value,kind:kind.value,mode:mode.value,image,version:items.length}));await refresh()}
 catch(e){alert(e.message)}
 finally{el('composer').inert=false;busy=false;input.disabled=false;el('status').textContent='Enter 本地发送';el('send').innerHTML='<svg width="19" height="19"><path d="M9 17V2M2 9L9 2L16 9" stroke="white" stroke-width="2" fill="none"/></svg>'}
}
input.onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();send()}}
el('send').onclick=()=>send()
el('cloud').onclick=confirmCloud
el('cancelCloud').onclick=()=>el('consent').close()
el('agreeCloud').onclick=()=>{el('consent').close();send(true)}
el('revision').onclick=resetRevision
mode.onchange=resetRevision
el('report').onclick=()=>{
 let text=items.map((d,i)=>[i+1+' · '+d.mode+' / '+d.kind,d.raw,d.answer,sourceText(d),diffText(d.diff),d.question||'',...(d.trace||[]).map(t=>t.name+' '+(t.ok?t.ms+'ms':'未完成')),...(d.coverage||[]).map(r=>[r.target,r.seen||'未提取到',r.state].join(' · ')),...d.notes,d.news?'新闻模型风险分 '+d.news.score+'，仅供参考':'','检索线索',...d.cards.map(c=>[c.id,c.title,c.url].join(' '))].join('\n')).join('\n\n')
 let link=document.createElement('a');link.href=URL.createObjectURL(new Blob(['明鉴 AI · 研判记录（仅供参考）\n'+text],{type:'text/plain'}));link.download='明鉴研判记录.txt';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),3000)
}
refresh()

