const {buildPeakIndex,renderTargetRate}=require('../studio/render_quality.js')
const assert=require('node:assert/strict')
;(async()=>{
 let seed=7
 const rnd=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
 let comparisons=0
 for(const n of [0,1,63,64,65,2048,48001]){
  const a=Float32Array.from({length:n},()=>rnd()*2-1),b=Float32Array.from({length:n},()=>rnd()*2-1)
  for(const right of [a,b]){
   const index=await buildPeakIndex(a,right)
   for(let j=0;j<200;j++){
    const x=Math.floor(rnd()*(n+300))-150,y=x+Math.floor(rnd()*600)
    let expected=0
    for(let k=Math.max(0,x);k<Math.min(n,y);k++)expected=Math.max(expected,Math.abs(a[k]),Math.abs(right[k]))
    assert.equal(index(x,y),expected)
    comparisons++
   }
  }
 }
 assert.equal(renderTargetRate(6,3840,2160,30,'high'),45)
 assert.equal(renderTargetRate(6,3840,2160,60,'high'),80)
 assert.equal(renderTargetRate(12,3840,2160,30,'standard'),12)
 const a=new Float32Array(64*4096)
 await assert.rejects(buildPeakIndex(a,a,()=>true),/hủy/)
 console.log('S18 exact block peak index:',comparisons,'comparisons passed; quality targets and cancel passed')
})().catch(e=>{console.error(e);process.exitCode=1})
