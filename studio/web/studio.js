function drawBrand(){
 const canvas=el('art'),ctx=canvas.getContext('2d')
 canvas.width=1100;canvas.height=400
 canvas.setAttribute('aria-hidden','true')
 ctx.translate(550,358)
 const palette=['#15b7cb','#3089ef','#4358ec','#7357ea','#a17af7']
 const line=(x,y,a,b,c,d,u,v,color,width)=>{
  ctx.beginPath();ctx.moveTo(x,y);ctx.bezierCurveTo(a,b,c,d,u,v)
  ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke()
 }
 function dot(x,y,r,color){
  ctx.fillStyle=color+'22';ctx.beginPath();ctx.arc(x,y,r*1.9,0,7);ctx.fill()
  ctx.fillStyle=color;ctx.beginPath();ctx.arc(x,y,r,0,7);ctx.fill()
  ctx.fillStyle='white';ctx.beginPath();ctx.arc(x,y,r*.42,0,7);ctx.fill()
 }
 for(let i=0;i<5;i++){
  ctx.strokeStyle='#5471ed25';ctx.lineWidth=2
  ctx.beginPath();ctx.ellipse(0,0,46+i*38,5+i*4,0,0,7);ctx.stroke()
 }
 for(let i=-4;i<=4;i++){
  const t=i/4,x=t*265,y=-246+120*t*t,color=palette[Math.round((i+4)/2)]
  for(let j=-5;j<=5;j++){
   line(j*2,0,t*22+j*4,-142,x*.86+j*6,y+90,x,y,color+'85',2.4)
  }
  for(let j=-1;j<=1;j++){
   const a=x+j*30+t*38,b=y-54+(j?15:0)+12*Math.sin(i*7+j*3)
   line(x,y,x,y-27,a,b+25,a,b,color,3)
   dot(a,b,j?6:10,color)
  }
  dot(x,y,7,color)
 }
 dot(0,-65,20,'#365bea')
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

