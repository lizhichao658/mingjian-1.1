function drawBrand(){
 const canvas=el('art'),ctx=canvas.getContext('2d')
 canvas.width=1400;canvas.height=440
 canvas.setAttribute('aria-hidden','true')
 ctx.translate(700,390)
 ctx.lineCap='round'
 const colors=['#00afbb','#178fd8','#3265ea','#5b53ea','#8860ed']
 function stroke(path,color,width){
  ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke(new Path2D(path))
 }
 function node(x,y,r,c){
  ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2)
  ctx.fillStyle=c;ctx.fill()
  ctx.strokeStyle='#ffffffdf';ctx.lineWidth=3;ctx.stroke()
 }
 for(let n=0;n<3;n++){
  ctx.beginPath();ctx.ellipse(0,0,95+n*85,9+n*10,0,0,Math.PI*2)
  ctx.strokeStyle='#618bf04d';ctx.lineWidth=2;ctx.stroke()
 }
 for(let i=-5;i<=5;i++){
  const t=i/5,x=t*290,y=-280+155*t*t,ink=colors[Math.round((i+5)*.4)]
  const gradient=ctx.createLinearGradient(0,0,x,y)
  gradient.addColorStop(0,'#3854dc');gradient.addColorStop(1,ink)
  stroke('M0 0 Q'+(t*15)+' -100 '+(x*.48)+' '+(y*.55)+' T'+x+' '+y,gradient,7)
  for(let j=-1;j<=1;j++){
   const a=x+j*33+28*t,b=y-65+(j?25:0)+9*Math.sin(i*8+j)
   stroke('M'+x+' '+y+' Q'+x+' '+(y-22)+' '+a+' '+b,ink,3.6)
   if((i+j)%2===0){
    ctx.save();ctx.translate(a,b);ctx.rotate((j*.8+t*.9))
    ctx.fillStyle=ink
    ctx.fill(new Path2D('M0 12 Q-23 -3 0 -27 Q23 -3 0 12'))
    ctx.restore()
   }else node(a,b,j?7:11,ink)
  }
  node(x,y,8,ink)
 }
 for(let i=0;i<42;i++){
  const a=(i+1)*2.39996,r=1+(i%5)*.07
  const x=395*r*Math.cos(a),y=-86-230*r*Math.abs(Math.sin(a))
  ctx.fillStyle=colors[i%5]+'68'
  ctx.beginPath();ctx.arc(x,y,2+i%4,0,7);ctx.fill()
 }
 node(0,-66,31,'#3559df')
 stroke('M-13 -66 l9 10 18 -21','white',6)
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

