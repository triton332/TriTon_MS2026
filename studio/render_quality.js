// S18: exact block maxima for repeated waveform queries during export.
// No audio synthesis, resampling, or quantization of the source.
const PEAK_BLOCK=64
async function buildPeakIndex(a,b,shouldStop=()=>false,yieldTask=()=>Promise.resolve()){
 const blocks=new Float32Array(Math.ceil(a.length/PEAK_BLOCK))
 for(let start=0,i=0;start<a.length;start+=PEAK_BLOCK,i++){
  let peak=0
  for(let j=start;j<Math.min(a.length,start+PEAK_BLOCK);j++)peak=Math.max(peak,Math.abs(a[j]),Math.abs(b[j]))
  blocks[i]=peak
  if(i%4096===4095){if(shouldStop())throw Error('Đã hủy.');await yieldTask()}
 }
 return (start,end)=>{
  start=Math.max(0,start);end=Math.min(a.length,end)
  let peak=0
  while(start<end&&start%PEAK_BLOCK){peak=Math.max(peak,Math.abs(a[start]),Math.abs(b[start]));start++}
  while(start+PEAK_BLOCK<=end){peak=Math.max(peak,blocks[start/PEAK_BLOCK]);start+=PEAK_BLOCK}
  while(start<end){peak=Math.max(peak,Math.abs(a[start]),Math.abs(b[start]));start++}
  return peak
 }
}
function renderTargetRate(rate,w,h,fps,quality){
 return quality==='high'?Math.max(rate,Math.min(80,Math.ceil(w*h*fps*.18/1000000))):rate
}
if(typeof module!=='undefined')module.exports={buildPeakIndex,renderTargetRate}
