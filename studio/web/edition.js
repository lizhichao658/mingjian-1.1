function taskTree(tasks){
 let art='<svg viewBox="0 0 96 54" aria-hidden="true">'
 tasks.forEach(([name,state],i)=>{
  const t=(i+1)/(tasks.length+1),x=4+t*88,y=6+Math.abs(t-.5)*30
  const color=state==='done'?'#21b59c':state==='failed'?'#ee9944':'#688aff'
  art+='<g stroke="'+color+'" fill="'+color+'"><path fill="none" stroke-width="2" d="M48 50 C48 27 '+x+' 36 '+x+' '+y+'"/><circle cx="'+x+'" cy="'+y+'" r="3"><title>'+esc(name)+'</title></circle></g>'
 })
 return art+'</svg>'
}
const themeButton=el('theme')
function setTheme(dark){
 document.documentElement.classList.toggle('night',dark)
 themeButton.title=dark?'切换浅色':'切换深色'
 themeButton.setAttribute('aria-label',themeButton.title)
 themeButton.innerHTML='<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round">'+(dark?'<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/>':'<path d="M20.8 14A9 9 0 0 1 10 3.2 9 9 0 1 0 20.8 14Z"/>')+'</svg>'
}
try{setTheme(localStorage.getItem('mj-theme')==='dark')}catch{setTheme(false)}
themeButton.onclick=()=>{
 const dark=!document.documentElement.classList.contains('night')
 setTheme(dark)
 try{localStorage.setItem('mj-theme',dark?'dark':'light')}catch{}
}
