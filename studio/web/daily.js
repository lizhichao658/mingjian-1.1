const dailyTitle=$('#home h1'),dailySub=$('#home p')
const proCopy=[dailyTitle.textContent,dailySub.textContent]
const freshLabel=el('fresh').lastChild
let savedView=null
function dailyPrompt(){
 const follow=kind.value==='追问'
 input.placeholder=follow?'接着上一个问题问…':'输入想了解的问题…'
 el('topicSwitch').textContent=follow?'追问中 · 换个问题':'新问题 · 接着问'
 el('topicSwitch').hidden=!items.length
}
function updateDaily(){
 if(!document.body.classList.contains('daily'))return
 savedView=null
 kind.value=items.at(-1)?.daily?'追问':'分析';mode.value='综合研判';kind.onchange()
 dailyPrompt()
 const log=el('dailyFeed')
 log.replaceChildren()
 items.forEach((d,n)=>{
  const entry=document.createElement('div')
  entry.className='dailyTurn'
  const q=document.createElement('div')
  q.className='bubble';q.textContent=d.text||'图片材料'
  entry.append(q)
  const head=document.createElement('div')
  head.className='dailyName'
  const label=d.models&&Object.keys(d.models).length?'云端模型参与':d.fact?.calendar?'本机日历':d.fact?'本地资料':d.trace?.some(t=>t.name==='本地问答'&&t.ok)?'本地千问':'本地记录'
  head.innerHTML='<img src="mark.svg" alt="">明鉴 AI <small>'+label+'</small>'
  entry.append(head)
  const answer=document.createElement('div')
  answer.className='plainAnswer'
  answer.textContent=d.answer||'请打开专业详情查看核验结果。'
  entry.append(answer)
  if(d.notes?.length){
   const note=document.createElement('small')
   note.textContent=d.notes.join(' ');entry.append(note)
  }
  const refs=d.fact?.cards||d.cards?.filter(c=>c.status==='常识资料').slice(0,2)||[]
  if(refs.length){
   const details=document.createElement('details')
   details.innerHTML='<summary>相关资料 · '+refs.length+'</summary>'+cards(refs)
   entry.append(details)
  }
  const tools=document.createElement('div')
  tools.className='dailyTools'
  if(n===items.length-1)button(tools,'继续追问',()=>{kind.value='追问';kind.onchange();dailyPrompt();input.focus()})
  if(d.daily&&!d.models?.追问&&!d.fact?.calendar)button(tools,'云端再答',()=>{
   if(input.value.trim()&&input.value!==d.text){alert('输入框中还有草稿，请先发送或清空，再使用云端再答。');input.focus();return}
   kind.value=d.kind==='追问'&&n===items.length-1?'追问':'分析';kind.onchange();dailyPrompt();input.value=d.text;confirmCloud()
  })
  button(tools,'专业详情 ↗',()=>{switchView(false);inspectEvidence(n);document.querySelectorAll('#feed>.reply')[n]?.scrollIntoView({block:'start'})})
  entry.append(tools);log.append(entry)
 })
 if(log.lastElementChild)log.scrollTop=log.lastElementChild.offsetTop-log.offsetTop
}
function switchView(simple){
 if(simple===document.body.classList.contains('daily'))return
 if(simple&&(image||reference||revision!==null||kind.value==='补证')){
  alert('当前有附件、复检或补证任务，请先完成本轮或新建会话。');return
 }
 document.body.classList.toggle('daily',simple)
 el('dailyView').setAttribute('aria-pressed',String(simple))
 el('proView').setAttribute('aria-pressed',String(!simple))
 freshLabel.textContent=simple?'新建对话':'新建研判'
 dailyTitle.textContent=simple?'有什么想了解的？':proCopy[0]
 dailySub.textContent=simple?'直接提问，随时查看依据':proCopy[1]
 if(simple){
  const previous=[mode.value,kind.value]
  setSmart(false);updateDaily();savedView=previous
 }else{
  if(savedView)[mode.value,kind.value]=savedView
  else {mode.value=items.at(-1)?.mode||'综合研判';kind.value=items.length?'追问':'分析'}
  kind.onchange();setSmart(false)
  el('dailyFeed').replaceChildren()
  const feed=el('feed')
  if(feed.lastElementChild)feed.scrollTop=feed.lastElementChild.previousElementSibling.previousElementSibling.offsetTop-feed.offsetTop
 }
 try{localStorage.setItem('mj-view',simple?'daily':'pro')}catch{}
}
const topicSwitch=document.createElement('button')
topicSwitch.id='topicSwitch'
topicSwitch.hidden=true
el('upload').after(topicSwitch)
topicSwitch.onclick=()=>{kind.value=kind.value==='分析'?'追问':'分析';kind.onchange();dailyPrompt();input.focus()}
el('dailyView').onclick=()=>{if(!busy&&!loadingFile)switchView(true)}
el('proView').onclick=()=>{if(!busy&&!loadingFile)switchView(false)}
for(const idea of document.querySelectorAll('#ideas button'))idea.onclick=()=>{if(!busy){input.value=idea.textContent;input.focus()}}
try{if(localStorage.getItem('mj-view')==='daily')switchView(true)}catch{}
