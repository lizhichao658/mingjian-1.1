const pdfDlg=el('pdfImport')
let pdfContent='',pageData=null
async function receive(file){
 if(!file||busy||loadingFile)return
 if(file.type!=='application/pdf'&&!file.name.toLowerCase().endsWith('.pdf'))return load(file)
 if(file.size>12*1024*1024){alert('请选择 12 MB 以内的 PDF。');return}
 pdfContent=await new Promise((ok,bad)=>{const r=new FileReader();r.onload=()=>ok(r.result.split(',')[1]);r.onerror=bad;r.readAsDataURL(file)})
 el('pdfNumber').value=1
 pdfDlg.showModal()
 fetchPage(1)
}
async function fetchPage(number){
 if(loadingFile||!pdfDlg.open)return
 const hint=el('importHint')
 hint.textContent='正在本机读取页面…'
 pageData=null;loadingFile=true;el('pageText').value='';el('pagePreview').removeAttribute('src')
 try{
  const v=await api('pdfpage',{number,content:pdfContent})
  if(v.error)throw Error(v.error)
  if(!pdfDlg.open)return
  pageData=v
  el('pdfNumber').max=v.pages
  el('pdfNumber').value=v.number
  el('pdfCount').textContent=' / '+v.pages+' 页'
  el('pageText').value=v.text
  el('pagePreview').src=v.image
  hint.textContent=v.text?'本页有 '+(v.truncated?'至少 ':'')+v.text.length+' 个字符。可选中片段导入，或将整页作为图片核验。':'未提取到文字，可导入页图进行本地 OCR。'
 }catch(e){hint.textContent=e.message}
 finally{loadingFile=false}
}
el('pdfNumber').onchange=e=>fetchPage(+e.target.value)
el('importCancel').onclick=()=>pdfDlg.close()
pdfDlg.onclose=()=>{pdfContent='';pageData=null;el('pageText').value='';el('pagePreview').removeAttribute('src')}
el('importWords').onclick=()=>{
 if(!pageData)return
 const field=el('pageText')
 const fragment=(field.value.slice(field.selectionStart,field.selectionEnd)||field.value).trim()
 if(!fragment)return
 const body=[input.value.trim(),fragment].filter(Boolean).join('\n')
 if(body.length>3000){el('importHint').textContent='合并后超过 3000 字，请选中需要核验的段落后再导入。';return}
 input.value=body;input.dispatchEvent(new Event('input'));pdfDlg.close();input.focus()
}
el('importPage').onclick=()=>{
 if(!pageData||image&&!confirm('用当前页替换已选图片？'))return
 attach(pageData.image,true);pdfDlg.close();input.focus()
}
function maskContact(text){
 return text.replace(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g,'[邮箱]').replace(/(?<!\d)\d{17}[\dXx](?!\d)/g,'[证件号]').replace(/(?<!\d)1[3-9]\d{9}(?!\d)/g,'[手机号]')
}
el('maskText').onclick=()=>{
 const before=input.value,after=maskContact(before)
 if(before===after){alert('未匹配到常见手机号、邮箱或 18 位证件号。请另行检查图片与其他敏感信息。');return}
 input.focus();input.select()
 if(!document.execCommand('insertText',false,after))input.value=after
}
input.addEventListener('input',()=>el('maskText').hidden=maskContact(input.value)===input.value)

