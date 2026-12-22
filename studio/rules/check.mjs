import {relations} from './relations.mjs'
import {createEngine} from './rule-engine.js'
import {supplemental} from './supplement.mjs'
import fs from 'node:fs'
const dict=JSON.parse(fs.readFileSync(new URL('./dictionary.json',import.meta.url)))
const engine=createEngine({...dict,entries:[...dict.entries,...supplemental,...relations]})

// Keep original UTF-16 positions while folding full-width characters and inline OCR spaces.
function normalized(source){
 let text='',at=[]
 for(let i=0;i<source.length;i++){
  let c=source[i]
  if(/[\t \u3000\u200b]/u.test(c))continue
  if(/[！-～]/u.test(c))c=String.fromCharCode(c.charCodeAt(0)-65248)
  at.push(i);text+=c
 }
 return {text,at}
}
function disclaimed(text,start){
 const prefix=text.slice(Math.max(0,start-36),start).split(/[，,。；;！!?？\n]/).pop()
 return /(?:不存在|不能代替药物|不能替代药物|不可代替药物|不能用于|不用于|没有|并未|并非|从未|未曾|未|不|不作|不可|不能|不得|禁止|切勿|请勿|并不)(?:全国|全网|行业|保证|承诺|宣传|声称|宣称|属于|代表|意味着|获得|相信|轻信|具有|具备|提供|所谓的|能够|可以|使用|达到|任何|是|为){0,3}[“‘「"']?$/.test(prefix)
}
const source=fs.readFileSync(0,'utf8')
const {text,at}=normalized(source)
const found=[],seen=new Set(),excluded=[]
for(let offset=0;offset<text.length;offset+=2800){
 const a=engine.analyze(text.slice(offset,offset+3000),{scene:'other'})
 for(const v of a.violations){
  const pos=offset+v.start
  if(offset&&v.end<=200)continue
  const context=text.slice(Math.max(0,pos-24),pos).split(/[，,。；;！!?？]/).pop()
  if(v.entryId.startsWith('MJ-SHARE-')&&/(?:不|未|禁止|不得|避免|请勿)(?:再)?(?:以|通过|采用)$/.test(context))continue
  if(v.entryId.startsWith('MJ-GAIN-')&&/(?:不能说|不能认为|不应宣称|不能保证|不可断言)[^。!?]{0,12}$/.test(context))continue
  if(disclaimed(text,pos)){excluded.push([at[pos],at[offset+v.end-1]+1]);continue}
  const key=v.entryId+'@'+v.matchedText
  if(seen.has(key))continue
  seen.add(key)
  const start=at[pos],end=at[offset+v.end-1]+1
  found.push({...v,start,end,violationId:v.entryId+'@'+start+'-'+end,matchedText:source.slice(start,end)})
 }
}
// A short generic match inside a longer claim must respect the same negation.
const results=found.filter(v=>!excluded.some(([a,b])=>a<=v.start&&v.end<=b)&&
 !found.some(w=>w.start<=v.start&&v.end<=w.end&&w.end-w.start>v.end-v.start&&
 (w.category===v.category||/^(治疗|原价|最安全|国家级|官方认证|国家认证|有机产品|非遗|顶级|美白)$/.test(v.matchedText))))
console.log(JSON.stringify(results))
