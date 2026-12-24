// S11 composition contract: ordered visual layers, absolute milliseconds,
// exclusive end (null = master end). Master audio is never edited here.
const layerDefs=[
 ['background','Hình nền','#7b8aa8'],['visualizer','Sóng nhạc','#72cbb9'],
 ['logo','Logo','#ae9acb'],['cover','Ảnh bìa','#d3a477'],
 ['artist','Nghệ sĩ','#879cd9'],['title','Tiêu đề','#b7d980'],
 ['caption','Lời bài hát','#e0b76f']
]
const layerInfo=key=>layerDefs.find(x=>x[0]===key)
const defaultComposition=()=>({version:1,layers:layerDefs.map(([id])=>({id,enabled:true,start:0,end:null,opacity:100}))})
const composition=()=>design().composition||defaultComposition()
const layerById=key=>composition().layers.find(x=>x.id===key)
const layerOpacity=(row,time)=>animatedOpacity(row,time)
const textLayer=key=>['title','artist','caption'].includes(key)
let designerOpen=false, designerSelected='title', timelineDrag=null
const timelineDuration=()=>Math.min(1800000,Math.max(1,Math.ceil(dur()*1000)))
const clipEnd=row=>row.end===null?timelineDuration():row.end
const sec=ms=>(ms/1000).toFixed(3)
const timelineTime=ms=>timelineDuration()<10000?(ms/1000).toFixed(2)+'s':clock(ms/1000)
const ensureComposition=()=>design().composition||(design().composition=defaultComposition())
function designerCommit(){
  changed()
  syncDesigner()
  visual()
}
function designerEdit(fn){
  if(!designerOpen||busy||importing||projectBusy||!tr().buffer) return
  stop()
  fn(ensureComposition().layers.find(x=>x.id===designerSelected))
  designerCommit()
}
function openDesigner(value=true){
  if(busy||importing) return
  if(value && !tr().buffer){note('Nhập âm thanh trước khi thiết kế timeline.');return}
  stop()
  designerOpen=value
  document.querySelector('main').classList.toggle('advanced',value)
  $('advancedPane').hidden=!value
  $('advancedTimeline').hidden=!value
  $('classicTimeline').hidden=value
  $('advancedMV').setAttribute('aria-pressed',String(value))
  if(value){
    designerSelected='title'
    selectedLayer='title'
  }
  setEditing(value)
  syncDesigner()
  visual()
}
function designerSelect(key){
  designerSelected=key
  if(textLayer(key)) selectedLayer=key
  syncDesigner()
  visual()
}
function designerCursor(){
  if(!designerOpen) return
  $('advancedTime').textContent=sec(pos*1000)+' / '+sec(timelineDuration())+' s'
  const f=lim(pos*1000/timelineDuration()*100,0,100)+'%'
  for(const n of all('.advLane')) n.style.setProperty('--playhead',f)
}
function syncDesigner(){
  if(!designerOpen) return
  const d=timelineDuration(), rows=composition().layers, row=layerById(designerSelected)
  const title=designerSelected==='audio'?'Âm thanh gốc':layerInfo(designerSelected)[1]
  $('designerLayerName').textContent=title
  $('designerSong').textContent=tr().title||tr().n
  $('designerControls').hidden=!row||!tr().buffer
  $('designerAudio').hidden=!!row
  $('designerNotice').textContent=!tr().buffer?'Chọn một bản thu để chỉnh sửa.':''
  if(row){
    $('designerEnabled').checked=row.enabled
    $('designerOpacity').value=row.opacity
    $('designerStart').value=sec(row.start)
    $('designerEnd').value=row.end===null?'':sec(row.end)
    for(const key of ['designerStart','designerEnd']) $(key).max=sec(d)
    const n=rows.findIndex(x=>x.id===row.id)
    $('designerUp').disabled=n===0||n===rows.length-1
    $('designerDown').disabled=n<=1
    $('designerText').hidden=!textLayer(row.id)
    $('designerMotion').hidden=!['background','logo'].includes(row.id)
    $('designerBackground').hidden=row.id!=='background'
    $('designerAnimation').textContent=row.id==='background'?'Motion & Animation':'Fade In / Out'
    $('designerBackground').textContent=design().sequence?sequenceLabel(design().sequence):'Video nền / Slideshow'
    $('designerMedia').hidden=!['background','logo','cover'].includes(row.id)
    $('designerLyrics').hidden=row.id!=='caption'
    $('designerTypography').hidden=!textLayer(row.id)
    $('designerTypography').textContent=typeRow(row.id)?'Typography · Đang áp dụng':'Typography & Animation'
    $('designerWave').hidden=row.id!=='visualizer'
    $('designerWave').textContent=design().visualizer?vizRegistry.find(r=>r[0]===design().visualizer.style)[1]:'Audio Visualizer'
    $('designerMotionSelect').textContent=''
    $('designerMotionSelect').disabled=false
    if(row.id==='logo'||row.id==='background'){
      const opts=row.id==='logo'?['Đứng yên','Nâng hạ','Mờ dần']:['Đứng yên','Tiến gần','Lùi xa','Trượt ngang']
      for(const name of opts) $('designerMotionSelect').add(new Option(name))
      $('designerMotionSelect').selectedIndex=row.id==='logo'?design().logo:design().motion
      if(row.id==='background'&&design().animation&&design().animation.camera.length){
        $('designerMotionSelect').add(new Option('Keyframe đang dùng'));$('designerMotionSelect').selectedIndex=4;$('designerMotionSelect').disabled=true
      }
    }
    if(textLayer(row.id)){
      $('designerContentLabel').hidden=row.id==='caption'
      $('designerContent').maxLength=row.id==='artist'?45:68
      $('designerContent').value=row.id==='title'?(tr().title===undefined?tr().n:tr().title):(tr().artist===undefined?'TriTon Studio':tr().artist)
      const style=layout()[row.id]
      $('designerX').value=style.x/10; $('designerY').value=style.y/10
      $('designerSize').value=style.size; $('designerFont').selectedIndex=typeRow(row.id)?.font??style.font
      $('designerFont').disabled=$('designerInk').disabled=!!typeRow(row.id)
      $('designerInk').selectedIndex=style.ink
    }
  }
  if(!timelineDrag) renderDesignerTimeline()
  designerCursor()
}
function drawClip(clip,row){
  const d=timelineDuration()
  clip.style.left=lim(row.start/d*100,0,100)+'%'
  clip.style.width=lim((Math.min(d,clipEnd(row))-row.start)/d*100,0,100)+'%'
  clip.classList.toggle('mutedClip',!row.enabled||row.opacity===0)
  clip.title=sec(row.start)+' – '+sec(clipEnd(row))+' s'
  clip.querySelector('.clipLabel').textContent=(row.id==='background'&&design().sequence?sequenceLabel(design().sequence):layerInfo(row.id)[1])+(row.opacity===100?'':' · '+row.opacity+'%')
}
function renderDesignerTimeline(){
  const box=$('designerTracks'), d=timelineDuration()
  box.textContent=''
  box.style.setProperty('--trackWidth',(100*Number($('designerZoom').value))+'%')
  const scales=document.createElement('div');scales.className='advRow advScale'
  const label=document.createElement('div');label.className='advLabel';label.textContent='Lớp hình'
  const scale=document.createElement('div');scale.className='advLane'
  const steps=8*Number($('designerZoom').value)
  for(let i=0;i<=steps;i++){
    const mark=document.createElement('span')
    mark.textContent=timelineTime(d*i/steps);mark.style.left=(i/steps*100)+'%';scale.append(mark)
  }
  scales.append(label,scale);box.append(scales)
  const rows=[...composition().layers].reverse().concat([{id:'audio',enabled:true,start:0,end:null,opacity:100}])
  for(const r of rows){
    const wrap=document.createElement('div');wrap.className='advRow'+(r.id===designerSelected?' chosen':'')
    const name=document.createElement('button');name.className='advLabel'
    const audio=r.id==='audio'
    name.textContent=(audio?'Âm thanh gốc':layerInfo(r.id)[1])
    if(!r.enabled) name.textContent+=' · ẩn'
    name.onclick=()=>designerSelect(r.id)
    const lane=document.createElement('div');lane.className='advLane'
    lane.dataset.id=r.id
    const clip=document.createElement('div');clip.className='advClip'+(audio?' audioClip':'')
    clip.style.setProperty('--clipColor',audio?'#697a8e':layerInfo(r.id)[2])
    clip.innerHTML=audio?'<span class="clipLabel">Master · toàn bộ bài</span>':'<span class="trim left"></span><span class="clipLabel"></span><span class="trim right"></span>'
    if(audio){
      clip.style.left='0';clip.style.width='100%'
      const waveform=document.createElement('canvas')
      waveform.width=1600;waveform.height=24;waveform.className='masterPeaks'
      const a=waveform.getContext('2d')
      a.fillStyle='#b5c7de'
      for(let i=0;i<1600;i++){
        const level=Math.max(1,Math.round(20*Math.max(peaks[i*2]||0,peaks[i*2+1]||0)))
        a.fillRect(i,(24-level)/2,1,level)
      }
      clip.prepend(waveform)
    }else drawClip(clip,r)
    clip.dataset.id=r.id
    lane.append(clip)
    if(r.id==='background'&&design().animation) for(const k of design().animation.camera){
      if(k.time>d)continue
      const mark=document.createElement('button');mark.className='motionMark';mark.style.left='calc('+(k.time/d*100)+'% + '+(6-12*k.time/d)+'px)';mark.title='Keyframe '+sec(k.time)+' s';mark.setAttribute('aria-label',mark.title);mark.onclick=e=>{e.stopPropagation();seek(k.time/1000);designerSelect('background')};lane.append(mark)
    }
    if(r.id==='caption') for(const [time,text] of design().cues){
      if(time>d)continue
      const mark=document.createElement('button');mark.className='lyricTrackMark'+(text?'':' blank');mark.style.left='calc('+(time/d*100)+'% + '+(4-8*time/d)+'px)';mark.title=sec(time)+' s · '+(text||'Ẩn lời');mark.setAttribute('aria-label',mark.title)
      mark.onclick=e=>{e.stopPropagation();stop();seek(time/1000);designerSelect('caption')};lane.append(mark)
    }
    wrap.append(name,lane);box.append(wrap)
  }
}
function designerPointer(e){
  if(!designerOpen||!tr().buffer||busy||importing||projectBusy||e.button!==0) return
  if(e.target.closest('.motionMark,.lyricTrackMark'))return
  const lane=e.target.closest('.advLane')
  if(!lane) return
  const clip=e.target.closest('.advClip'), key=lane.dataset.id, rect=lane.getBoundingClientRect()
  if(!clip||key==='audio'){
    if(key) designerSelect(key)
    seek(lim((e.clientX-rect.left)/rect.width,0,1)*dur())
    return
  }
  stop()
  const old=copyData(layerById(key))
  designerSelected=key
  if(textLayer(key)) selectedLayer=key
  const kind=e.target.classList.contains('left')?'left':e.target.classList.contains('right')?'right':'move'
  timelineDrag={key,kind,old,x:e.clientX,width:rect.width,id:e.pointerId,clip,had:!!design().composition,moved:false}
  $('designerTracks').setPointerCapture(e.pointerId)
  syncDesigner()
  visual()
  e.preventDefault()
}
function designerMove(e){
  const drag=timelineDrag
  if(!drag||e.pointerId!==drag.id) return
  const delta=Math.round((e.clientX-drag.x)/drag.width*timelineDuration()/10)*10
  if(!delta&&!drag.moved) return
  const original=drag.old,d=timelineDuration()
  const start=Math.min(original.start,d-1),end=Math.max(start+1,Math.min(d,clipEnd(original)))
  let a=start,b=end
  if(drag.kind==='left') a=lim(start+delta,0,end-1)
  else if(drag.kind==='right') b=lim(end+delta,start+1,d)
  else {a=lim(start+delta,0,d-(end-start));b=a+end-start}
  const row=ensureComposition().layers.find(x=>x.id===drag.key)
  row.start=a;row.end=b===d?null:b
  drag.moved=true
  drawClip(drag.clip,row);syncDesigner();visual()
}
function designerEnd(e){
  const drag=timelineDrag
  if(!drag||e.pointerId!==drag.id) return
  if(e.type==='pointerup') designerMove(e)
  const cancelled=e.type!=='pointerup'
  timelineDrag=null
  if(cancelled && drag.moved){
    if(!drag.had) delete design().composition
    else Object.assign(layerById(drag.key),drag.old)
  }
  if(drag.moved&&!cancelled) designerCommit()
  else {syncDesigner();visual()}
}
function setRangeFromFields(){
  const row=layerById(designerSelected)
  if(!row) return
  const a=Math.round(Number($('designerStart').value)*1000)
  const b=$('designerEnd').value.trim()===''?null:Math.round(Number($('designerEnd').value)*1000)
  if($('designerStart').value.trim()===''||!Number.isInteger(a)||a<0||a>=timelineDuration()||
     (b!==null&&(!Number.isInteger(b)||b<=a||b>timelineDuration()))){
    $('designerNotice').textContent='Mốc phải nằm trong bài; kết thúc phải sau bắt đầu.'
    return
  }
  designerEdit(r=>{r.start=a;r.end=b})
}
function initDesigner(){
  $('advancedMV').onclick=()=>openDesigner(!designerOpen)
  const oldEdit=$('editMV').onclick
  $('editMV').onclick=()=>{if(designerOpen){openDesigner(false);setEditing(true)}else oldEdit()}
  $('designerClose').onclick=()=>openDesigner(false)
  $('designerEnabled').onchange=e=>designerEdit(r=>r.enabled=e.target.checked)
  $('designerOpacity').onchange=e=>{if(e.target.value===''||!e.target.checkValidity()){syncDesigner();return} designerEdit(r=>r.opacity=Number(e.target.value))}
  $('designerStart').onchange=$('designerEnd').onchange=setRangeFromFields
  $('designerReset').onclick=()=>designerEdit(r=>Object.assign(r,defaultComposition().layers.find(x=>x.id===r.id)))
  for(const [id,step] of [['designerUp',1],['designerDown',-1]]) $(id).onclick=()=>designerEdit(r=>{
    const rows=ensureComposition().layers,i=rows.indexOf(r),j=i+step
    if(i>0&&j>0&&j<rows.length) [rows[i],rows[j]]=[rows[j],rows[i]]
  })
  for(const [id,key,convert] of [['designerX','x',v=>Math.round(v*10)],['designerY','y',v=>Math.round(v*10)],
    ['designerSize','size',v=>Math.round(v)],['designerFont','font',v=>Number(v)],['designerInk','ink',v=>Number(v)]]){
    $(id).onchange=e=>{
      const t=e.target
      if(t.value===''||!t.checkValidity()){syncDesigner();return}
      designerEdit(r=>layout()[r.id][key]=convert(Number(t.value)))
    }
  }
  $('designerContent').onchange=e=>designerEdit(r=>{
    if(r.id==='title'||r.id==='artist'){tr()[r.id]=e.target.value;list()}
  })
  $('designerMotionSelect').onchange=e=>designerEdit(r=>design()[r.id==='logo'?'logo':'motion']=e.target.selectedIndex)
  $('designerMedia').onclick=showImages
  $('designerLyrics').onclick=showLyrics
  $('designerWave').onclick=()=>{openDesigner(false);note('Chọn dạng sóng, màu và độ cao trong Thiết lập.')}
  $('designerZoom').onchange=()=>{renderDesignerTimeline();designerCursor()}
  const box=$('designerTracks')
  box.onpointerdown=designerPointer
  box.onpointermove=designerMove
  box.onpointerup=box.onpointercancel=box.onlostpointercapture=designerEnd
  syncDesigner()
}
