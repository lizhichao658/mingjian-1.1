import {createEngine} from './rule-engine.js'
import fs from 'node:fs'
const engine=createEngine(JSON.parse(fs.readFileSync(new URL('./dictionary.json',import.meta.url))))
const text=fs.readFileSync(0,'utf8')
const found=[]
for(let start=0;start<text.length;start+=2800){
 const a=engine.analyze(text.slice(start,start+3000),{scene:'other'})
 for(const v of a.violations||[]) if(!found.some(z=>z.entryId===v.entryId))found.push(v)
}
console.log(JSON.stringify(found))
