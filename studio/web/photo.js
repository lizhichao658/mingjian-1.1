let reference='',previewOnly=false,loadingFile=false
function resetRef(src=''){
 reference=src
 el('refThumb').hidden=!src
 el('refThumb').src=src
 el('refAdd').textContent=src?'移除参考图':'＋ 添加参考图'
}
async function load(file,asRef=false){
 if(busy||!file||loadingFile)return
 loadingFile=true
 const active=chat
 try{
  if(file.size>8*1024*1024)throw Error('文件超过 8 MB，请选择较小的副本。')
  const im=await createImageBitmap(file)
  const total=im.width*im.height
  im.close()
  if(total>20000000)throw Error('当前仅支持 2000 万像素以内图片，请先选择缩小副本。')
  const src=await new Promise((ok,bad)=>{
    let r=new FileReader()
    r.onload=()=>ok(r.result)
    r.onerror=()=>bad(Error('读取文件失败'))
    r.readAsDataURL(file)
  })
  if(chat!==active)return
  if(asRef)resetRef(src)
  else attach(src)
  input.focus()
 }catch(err){alert(err.message||'请使用 JPEG、PNG、WEBP、BMP 或 GIF 图片。')}
 finally{loadingFile=false}
}
el('refAdd').onclick=()=>reference?resetRef():el('refFile').click()
el('refFile').onchange=e=>{load(e.target.files[0],true);e.target.value=''}
function photoCard(node,d){
 const p=d.photo
 if(!p)return
 const box=document.createElement('div')
 box.className='photoSummary'
 box.innerHTML='<div><b>图像核验</b><small>'+esc(p.info.format)+' · '+p.info.width+' × '+p.info.height+'</small></div>'
 const line=document.createElement('div')
 line.textContent=p.pair?p.pair.status:p.copies.length?'发现重复纹理，建议查看对应位置。':p.similar?'发现一对近似纹理，可查看匹配热图。':'已生成重压缩残差图。可添加同构图参考图比对。'
 box.append(line)
 for(const f of p.fields){
  const tag=button(box,f.name+' · 文字 '+f.text+' / 图中 '+f.ocr+' · '+(f.same?'一致':'核对差异'),()=>openPhoto(d,'文字',f.index))
  if(!f.same)tag.className='warnField'
 }
 button(box,p.pair?'查看两图对照 →':'打开图像核验 →',()=>openPhoto(d))
 jointCard(box,d)
 node.prepend(box)
}
function openPhoto(d,first='',index=-1){
 const p=d.photo,m=p.info,dialog=el('photoView'),tools=el('photoTools'),stage=el('photoStage')
 const modes=['预览','残差',...(p.pair?.textureChecks?.length?['纹理对照']:[]),...(p.copies.length?['重复区域']:[]),...(p.similar?['近似区域','匹配热图']:[]),...(p.pair?['差异区域',...(p.pair.heat?['差异热图']:[]),'滑动对照']:[]),...(d.boxes.length?['文字']:[])]
 const help={
 '预览':'这是归一化预览。文件指纹只标识上传字节，无法证明拍摄内容真实。',
 '残差':'按 JPEG 质量 90 重压缩分析副本。越亮表示变化越大。文字、锐利边缘和缩放也会产生亮区，不能据此判定篡改。',
 '重复区域':'标记一对像素完全相同的纹理。重复排版也会命中，压缩、位移或缩放可能漏检。',
 '纹理对照':'底图为版本差异，越亮表示差异越大。框内可比面积至少 90%，且差异像素至少 24 个并占可比面积 5% 才提示。不能确定哪一版被修改。',
 '近似区域':'框内两处纹理经尺度对齐后相似。重复设计、建筑和自然纹理也会命中，不能确定复制方向。',
 '匹配热图':'只比较两框内的平滑灰度。越亮表示对齐后局部差异越小，暗灰背景未参与比较。颜色不表示篡改概率。',
 '文字':'框线表示 OCR 定位。请对照原图排除识别错误，数字一致也不证明主张真实。',
 '差异热图':'亮色表示两图平滑后颜色差异较大。灰色区域未参与比较。压缩、光照与错位也会产生亮区。',
 '差异区域':'方框标示超过阈值的差异，重新排版、错位和压缩也会造成差异。',
 '滑动对照':p.pair?.aligned?'左侧为自动对齐的参考图，灰色表示无可比内容。右侧为待核图。':'左侧是参考图，右侧是待核图。拖动滑块比对，参考图按待核图尺寸显示。'
 }
 tools.replaceChildren()
 const slider=el('divider')
 function draw(mode){
  for(const b of tools.children)b.classList.toggle('chosen',b.textContent===mode)
  stage.replaceChildren()
  stage.dataset.mode=mode
  stage.onpointerdown=stage.onpointermove=stage.onpointerup=null
  const base=new Image()
  base.src=mode==='匹配热图'?p.similar.heat:mode==='残差'?p.residual:['差异热图','纹理对照'].includes(mode)?p.pair.heat:d.image
  base.alt='待核图'
  stage.append(base)
  slider.hidden=mode!=='滑动对照'
  if(!slider.hidden){
   const ref=new Image()
   ref.src=p.pair.aligned||p.pair.image;ref.className='overlay';ref.alt='参考图'
   stage.append(ref)
   const edge=document.createElement('div');edge.className='edge';stage.append(edge)
   slider.oninput=()=>{ref.style.clipPath='inset(0 '+(100-slider.value)+'% 0 0)';edge.style.left=slider.value+'%'}
   slider.setAttribute('aria-label','参考图覆盖百分比')
   slider.value=50;slider.oninput()
   const slide=e=>{
    const rect=stage.getBoundingClientRect()
    slider.value=Math.round(100*(e.clientX-rect.left)/rect.width)
    slider.oninput()
   }
   stage.onpointerdown=e=>{stage.setPointerCapture(e.pointerId);slide(e)}
   stage.onpointermove=e=>{if(stage.hasPointerCapture(e.pointerId))slide(e)}
   stage.onpointerup=e=>{if(stage.hasPointerCapture(e.pointerId))stage.releasePointerCapture(e.pointerId)}
  }
  let regions=mode==='纹理对照'?(p.copies.length?p.copies:p.similar.regions):['近似区域','匹配热图'].includes(mode)?p.similar.regions:mode==='差异区域'?p.pair.regions:mode==='重复区域'?p.copies:[]
  if(mode==='文字')regions=d.boxes.flatMap(([,pts],i)=>{
   if(index>=0&&i!==index)return []
   const xs=pts.map(a=>a[0]),ys=pts.map(a=>a[1])
   return [[Math.min(...xs),Math.min(...ys),Math.max(...xs)-Math.min(...xs),Math.max(...ys)-Math.min(...ys)]]
  })
  for(const [i,[x,y,w,h]] of regions.entries()){
   const mark=document.createElement('div')
   mark.className='imageMark'
   Object.assign(mark.style,{left:x*100+'%',top:y*100+'%',width:w*100+'%',height:h*100+'%'})
   if(mode==='纹理对照'){
    const c=p.pair.textureChecks[i]
    const tag=document.createElement('b')
    tag.textContent=String.fromCharCode(65+i)
    Object.assign(tag.style,{position:'absolute',left:'0',top:'0',color:'white',background:c.flagged?'#a63e12':'#244569',padding:'1px 4px'})
    mark.append(tag)
   }
   stage.append(mark)
  }
  el('photoHelp').textContent=(mode==='纹理对照'?p.pair.textureChecks.map((c,i)=>String.fromCharCode(65+i)+' 框 · '+(c.percent==null?'可比范围不足':c.changed+'/'+c.usable+' 像素有差异（'+c.percent+'%）')).join('　')+'。':'')+help[mode]
 }
 for(const mode of modes)button(tools,mode,()=>{index=-1;draw(mode)})
 el('photoMeta').innerHTML='<h3>文件信息</h3><b>'+esc(m.format)+' · '+m.width+' × '+m.height+'</b><p>'+
 esc(m.previewOnly?'本轮使用上次保存的预览副本，非原文件。':'')+(m.animated?'多帧文件，仅检查首帧。':'')+
 '拍摄时间　'+esc(m.date||'未读取到')+'<br>软件标签　'+(m.editor?'存在':'未读取到')+'<br>元数据可修改或被平台移除。</p>'+
 (m.declarations?'<h3>生成内容声明</h3><p>'+esc(m.declarations.join('、')||'未在已支持字段中读到声明。')+'<br>标签可被移除或改写，未验证来源签名。</p>':'')+
 (p.pair?'<h3>参考图比对</h3><p>'+esc(p.pair.status)+(p.pair.alignment?'<br>几何匹配 '+p.pair.alignment.inliers+' / '+p.pair.alignment.matches+' 对特征点':'')+(p.pair.percent!=null?'<br>可比范围内超阈值像素 '+p.pair.percent+'%':'')+'<br>'+p.pair.info.width+' × '+p.pair.info.height+' · '+esc(p.pair.info.format)+'</p>':'')+
 '<h3>重复纹理</h3><p>'+(p.copies.length?'发现像素完全相同的区域，重复排版也会出现这种情况，无法确认复制方向。':p.similar?'近似区域的边长比约为 '+p.similar.scale.toFixed(2)+'，仅供对照，重复设计也可能命中。':p.similarUnavailable?'近似纹理检测未完成。':'未找到符合条件的重复块。压缩、旋转或缩放可能导致漏检。')+'</p>'+
 '<details><summary>SHA-256 文件指纹</summary><code>'+esc(m.sha)+'</code>'+(p.pair?'<br>参考图<code>'+esc(p.pair.info.sha)+'</code>':'')+'</details>'
 draw(first||(p.pair?'差异区域':p.copies.length?'重复区域':p.similar?'近似区域':'预览'))
 dialog.showModal()
}
el('photoClose').onclick=()=>el('photoView').close()
function photoReport(d){
 if(!d.photo)return ''
 return [d.photoSummary,jointReport(d.photo),d.photo.info.previewOnly?'当前使用历史预览副本':'本机上传文件','SHA-256 '+d.photo.info.sha,d.photo.pair?'参考图 SHA-256 '+d.photo.pair.info.sha:''].join('\n')
}


const pairSample=button(el('grid'),'',async()=>{
 mode.value='综合研判'
 input.value='海报的券后价是169元，两张图有何差异？'
 await demo('price129.png')
 await load(await (await fetch('price169.png')).blob(),true)
})
pairSample.innerHTML='<svg width="45" height="42" viewBox="0 0 44 44"><rect x="5" y="6" width="28" height="29" rx="5" fill="#e0dcff"/><rect x="11" y="11" width="28" height="28" rx="5" fill="#8772ed"/><path stroke="white" stroke-width="2" fill="none" d="M25 14V36M15 29L20 23L24 27M27 28L31 23L35 29"/></svg><div>图片核验<small>价格被改动了吗？</small></div>'
