function drawBrand(){
 const canvas=el('art'),ctx=canvas.getContext('2d')
 canvas.width=1100;canvas.height=400
 ctx.translate(550,200);ctx.scale(1,.84)
 ctx.lineWidth=1.75
 for(let band=0;band<2;band++){
  const gradient=ctx.createLinearGradient(-320,0,320,40)
  const colors=band?['#5cdcf9','#386fff','#504afa','#9f7af9']:['#8dcaff','#6e6bfc','#344eee','#25ccff']
  colors.forEach((c,i)=>gradient.addColorStop(i/3,c))
  ctx.strokeStyle=gradient
  ctx.globalAlpha=band ? .32 : .24
  for(let j=0;j<=92;j++){
   const u=j/92
   ctx.beginPath()
   for(let i=0;i<=190;i++){
    const t=i/190, a=Math.PI*t
    const x=(t-.5)*(625-110*u)
    const y=(band?1:-1)*Math.sin(a)*(112+54*Math.cos(2*a+u*3.3))-Math.sin(2*a)*(40+u*54)
    ctx.lineTo(x,y)
   }
   ctx.stroke()
  }
 }
 ctx.globalAlpha=1
 const light=ctx.createRadialGradient(-17,-21,4,0,0,52)
 light.addColorStop(0,'#bff9ff');light.addColorStop(.4,'#52baff');light.addColorStop(1,'#4146df')
 ctx.fillStyle=light;ctx.beginPath();ctx.arc(0,0,44,0,2*Math.PI);ctx.fill()
}
drawBrand()
el('cloud').insertAdjacentHTML('afterbegin','<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M6 18a4.5 4.5 0 0 1-.3-9A7 7 0 0 1 19 10a4.1 4.1 0 0 1-1 8z"/></svg>')
async function checkEnvironment(){
 const dialog=el('healthDialog'),target=el('healthList')
 dialog.showModal();target.textContent='检查本机环境…'
 try{
  const rows=await api('health')
  target.innerHTML=rows.map(r=>'<div class="healthRow"><div>'+esc(r.name)+'<small>'+esc(r.fix)+'</small></div><b class="'+(r.ok?'':'warn')+'">'+(r.ok?r.optional?'已配置':'就绪':r.optional?'可选':'待处理')+'</b></div>').join('')
 }catch{target.textContent='无法读取环境状态，请检查本机服务。'}
}
el('health').onclick=checkEnvironment
el('healthClose').onclick=()=>el('healthDialog').close()

