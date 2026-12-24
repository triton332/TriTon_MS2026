// S13: same frame-domain interpolation and fade rules as studio/animation.py.
const defaultAnimation=()=>({version:1,camera:[],fades:{},transition:{kind:'none',ms:600}})
function cameraPose(keys,index,rate){
  if(!keys.length)return null
  const i=keys.findIndex(k=>k.time*rate>index*1000)
  const right=i<0?keys[keys.length-1]:keys[i],left=i<=0?(i<0?right:keys[0]):keys[i-1]
  let p=left===right?0:Math.max(0,Math.min(1,(index*1000-left.time*rate)/((right.time-left.time)*rate)))
  if(left.ease==='smooth')p=p*p*(3-2*p)
  else if(left.ease==='hold')p=0
  return ['zoom','x','y'].map(k=>(left[k]+(right[k]-left[k])*p)/100)
}
const animationIndex=time=>Math.max(0,Math.floor(time*fps+1e-6))
function animatedCamera(time){
  const a=design().animation
  const pose=a&&cameraPose(a.camera,animationIndex(time),fps)
  return pose||[...cameraAt(design().motion,time),.5]
}
function animatedOpacity(row,time){
  const a=design().animation,f=a&&a.fades[row.id]
  const now=a?animationIndex(time)*1000/fps:time*1000
  if(!row.enabled||now<row.start||row.end!==null&&now>=row.end)return 0
  const alpha=row.opacity/100
  if(!f)return alpha
  const end=row.end===null?dur()*1000:Math.min(dur()*1000,row.end)
  return alpha*Math.max(0,Math.min(1,f.in?(now-row.start)/f.in:1,f.out?(end-now)/f.out:1))
}
function dipAt(seq,transition,index,rate,start=0){
  if(!seq||seq.clips.length<2||transition.kind==='none')return 0
  index=Math.max(0,index-Math.ceil(start*rate/1000))
  const at=sequenceAt(seq,index,rate)
  const total=seq.clips.reduce((s,c)=>s+Math.ceil(bgLength(c)*rate/1000),0)
  const span=Math.min(Math.floor(at.count/2),Math.max(1,Math.ceil(transition.ms*rate/2000)))
  if(!span)return 0
  let amount=0
  if((at.n>0||seq.repeat&&index>=total)&&at.local<span)amount=(span-at.local)/span
  if((at.n<seq.clips.length-1||seq.repeat)&&at.local>=at.count-span)amount=Math.max(amount,(at.local-(at.count-span)+1)/span)
  return amount
}
function animatedDip(seq,time){
  const a=design().animation
  return a?[dipAt(seq,a.transition,animationIndex(time),fps,layerById('background').start),a.transition.kind]:[0,'black']
}
function showAnimation(key='background'){
  if(!tr().buffer||busy||importing||projectBusy)return
  stop()
  const saved=design().animation, work=saved?copyData(saved):defaultAnimation()
  const isBg=key==='background', layer=layerById(key)
  const limit=timelineDuration()
  const fade=work.fades[key]||{in:0,out:0}
  dialog('Motion & Animation · '+layerInfo(key)[1],
    '<div class="motionEditor">'+
    (isBg?'<div class="motionHelp">Keyframe theo thời gian bài hát. Zoom 100–200%, X/Y là vị trí vùng cắt (0–100%). Khi có keyframe, chuyển động cũ được thay thế.</div>'+
      '<div class="motionTools"><button id="motionAdd" class="outline">+ Tại '+sec(pos*1000)+' s</button><select id="motionPreset" aria-label="Mẫu chuyển động"><option value="">Mẫu chuyển động</option><option value="push">Cinematic push in</option><option value="pull">Slow pull out</option><option value="pan">Pan trái → phải</option><option value="rise">Pan dưới → trên</option><option value="clear">Xóa toàn bộ keyframe</option></select></div>'+
      '<div id="motionKeys" class="motionKeys"></div>':'')+
    '<div class="motionFields"><label>Fade In (s)<input id="motionFadeIn" type="number" min="0" max="30" step=".001"></label><label>Fade Out (s)<input id="motionFadeOut" type="number" min="0" max="30" step=".001"></label></div>'+
    '<small class="sub">Fade áp dụng tương đối với điểm đầu/cuối lớp, không thay đổi audio.</small>'+
    (isBg?'<div class="motionFields"><label>Chuyển cảnh slideshow<select id="motionDip"><option value="none">Cắt trực tiếp</option><option value="black">Dip to black</option><option value="white">Dip to white</option></select></label><label>Thời lượng (s)<input id="motionDipMs" type="number" min=".1" max="5" step=".1"></label></div><small class="sub">Chỉ slideshow từ 2 ảnh; thời gian mỗi phía không vượt nửa clip.</small>':'')+
    '<div id="motionMessage" class="warning" role="status"></div><div class="actions lined"><button id="motionReset" class="remove">Xóa animation lớp</button><button id="motionApply" class="primary">Áp dụng</button></div></div>')
  let target=tr()
  $('motionFadeIn').value=fade.in/1000;$('motionFadeOut').value=fade.out/1000
  if(isBg){$('motionDip').value=work.transition.kind;$('motionDipMs').value=work.transition.ms/1000}
  const ms=(id)=>$(id).value===''?NaN:Math.round(Number($(id).value)*1000)
  function valid(){
    const bounds=(x,lo,hi)=>Number.isInteger(x)&&x>=lo&&x<=hi
    const keys=work.camera
    let ok=keys.length<=32&&keys.every((k,i)=>bounds(k.time,0,1800000)&&(!i||k.time>keys[i-1].time)&&bounds(k.zoom,100,200)&&bounds(k.x,0,100)&&bounds(k.y,0,100))
    ok=ok&&bounds(ms('motionFadeIn'),0,30000)&&bounds(ms('motionFadeOut'),0,30000)
    if(isBg)ok=ok&&bounds(ms('motionDipMs'),100,5000)
    $('motionApply').disabled=!ok
    $('motionMessage').textContent=ok?'':'Kiểm tra mốc tăng dần, zoom và thời lượng hợp lệ.'
    return ok
  }
  function field(row,label,k,name,min,max,scale=1){
    const lab=document.createElement('label');lab.textContent=label
    const input=document.createElement('input');input.type='number';input.min=min;input.max=max;input.step=scale===1000?'.001':'1';input.value=k[name]/scale
    input.oninput=()=>{k[name]=input.value===''?NaN:Math.round(Number(input.value)*scale);valid()}
    lab.append(input);row.append(lab)
  }
  function render(){
    if(!isBg)return valid()
    const box=$('motionKeys');box.textContent=''
    if(!work.camera.length){box.textContent='Chưa có keyframe · dùng chuyển động nền hiện tại.'}
    work.camera.forEach((k,i)=>{
      const row=document.createElement('div');row.className='motionKey'
      field(row,'Giây',k,'time',0,1800,1000);field(row,'Zoom %',k,'zoom',100,200)
      field(row,'X %',k,'x',0,100);field(row,'Y %',k,'y',0,100)
      const ease=document.createElement('select');ease.setAttribute('aria-label','Nội suy đến keyframe sau')
      for(const [v,n] of [['linear','Linear'],['smooth','Smooth'],['hold','Hold']])ease.add(new Option(n,v))
      ease.value=k.ease;ease.onchange=()=>{k.ease=ease.value};row.append(ease)
      const del=button(row,'×',()=>{work.camera.splice(i,1);render()},'remove');del.title='Xóa keyframe';del.setAttribute('aria-label','Xóa keyframe '+(i+1))
      box.append(row)
    })
    valid()
  }
  if(isBg){
    $('motionAdd').onclick=()=>{
      const time=Math.round(pos*1000),existing=work.camera.find(k=>k.time===time)
      if(existing){$('motionMessage').textContent='Mốc này đã có. Chỉnh giá trị trong danh sách.';return}
      if(work.camera.length>=32){$('motionMessage').textContent='Tối đa 32 keyframe.';return}
      const pose=cameraPose(work.camera,animationIndex(pos),fps)||animatedCamera(pos)
      work.camera.push({time,zoom:Math.round(pose[0]*100),x:Math.round(pose[1]*100),y:Math.round(pose[2]*100),ease:'smooth'})
      work.camera.sort((a,b)=>a.time-b.time);render()
    }
    $('motionPreset').onchange=e=>{
      const preset=e.target.value;e.target.value=''
      if(!preset)return
      if(preset==='clear'){work.camera=[];render();return}
      const start=Math.min(limit-1,layer.start),end=Math.max(start+1,Math.min(limit,clipEnd(layer)))
      const values={push:[[100,50,50],[125,50,50]],pull:[[125,50,50],[100,50,50]],pan:[[125,0,50],[125,100,50]],rise:[[125,50,100],[125,50,0]]}[preset]
      work.camera=[start,end].map((time,i)=>({time,zoom:values[i][0],x:values[i][1],y:values[i][2],ease:'smooth'}))
      render()
    }
    $('motionDipMs').oninput=valid
  }
  $('motionFadeIn').oninput=valid;$('motionFadeOut').oninput=valid
  function commit(){
    if(target!==tr())return
    ensureComposition()
    if(!work.camera.length&&!Object.keys(work.fades).length&&work.transition.kind==='none')delete design().animation
    else design().animation=copyData(work)
    changed();settings();syncDesigner();visual();$('modal').close()
  }
  $('motionApply').onclick=()=>{
    if(!valid())return
    const f={in:ms('motionFadeIn'),out:ms('motionFadeOut')}
    if(f.in||f.out)work.fades[key]=f;else delete work.fades[key]
    if(isBg){work.transition={kind:$('motionDip').value,ms:ms('motionDipMs')}}
    commit()
  }
  $('motionReset').onclick=()=>{
    delete work.fades[key]
    if(isBg){work.camera=[];work.transition=defaultAnimation().transition}
    commit()
  }
  render()
}
function initAnimation(){
  $('backgroundAnimation').onclick=()=>showAnimation()
  $('designerAnimation').onclick=()=>showAnimation(designerSelected)
}

async function testAnimation(){
  openDesigner(true);designerSelect('background');seek(0)
  $('designerAnimation').click()
  $('motionPreset').value='push';$('motionPreset').dispatchEvent(new Event('change'))
  $('motionDip').value='black';$('motionDipMs').value='.200'
  if($('motionApply').disabled)throw Error('Animation controls invalid')
  $('motionApply').click()
  if(!design().animation||design().animation.camera.length!==2)throw Error('Animation not saved')
  if($('version').textContent!=='S16'||!$('designerMotionSelect').disabled||$('designerMotionSelect').selectedIndex!==4)throw Error('Animation version or active state label')
  if(all('.motionMark').length!==2)throw Error('Missing timeline key markers')
  const pose=animatedCamera(.5)
  if(Math.abs(pose[0]-1.125)>.002)throw Error('Smooth camera interpolation '+pose)
  seek(11/30);await waitBackground()
  let pixel=$('art').getContext('2d').getImageData(10,10,1,1).data
  if(Math.max(pixel[0],pixel[1],pixel[2])>8)throw Error('Transition preview outgoing '+pixel)
  seek(12/30);await waitBackground()
  pixel=$('art').getContext('2d').getImageData(10,10,1,1).data
  if(Math.max(pixel[0],pixel[1],pixel[2])>8)throw Error('Transition preview incoming '+pixel)
  seek(.6);await waitBackground()
  pixel=$('art').getContext('2d').getImageData(10,10,1,1).data
  if(pixel[1]<pixel[0]+20)throw Error('Transition preview resolved '+pixel)
  designerSelect('artist');$('designerAnimation').click()
  $('motionFadeIn').value='.300';$('motionFadeOut').value='.200';$('motionApply').click()
  if(Math.abs(layerOpacity(layerById('artist'),.1)-.25)>.001||Math.abs(layerOpacity(layerById('artist'),.9)-.375)>.001)
    throw Error('Animated opacity mismatch')
  if(manifest().format!=='TriTon/4')throw Error('Animation project version missing')
  if(!await flushDraft())throw Error('Animation draft save failed')
  openDesigner(false)
}
