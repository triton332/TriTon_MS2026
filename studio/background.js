// Source-level background timeline. Native FFmpeg/Pillow supplies silent
// preview JPEGs; original media is used again at output resolution.
let bgPending=null,bgFrame=null,bgFailed=null,bgWanted=null,bgSerial=0
const bgLength=c=>c.kind==='image'?c.duration:c.out-c.in
const sequenceLabel=s=>s.clips[0].kind==='video'?'Video nền · '+s.clips[0].name:'Slideshow · '+s.clips.length+' ảnh'
function sequenceAt(seq,index,rate){
  const counts=seq.clips.map(c=>Math.ceil(bgLength(c)*rate/1000))
  const total=counts.reduce((a,b)=>a+b,0)
  index=seq.repeat?index%total:Math.min(index,total-1)
  for(let n=0;n<counts.length;n++){
    if(index<counts[n])return {n,local:index,count:counts[n]}
    index-=counts[n]
  }
  throw Error('Timeline nền không hợp lệ.')
}
function sequencePacket(seq,time){
  const start=design().composition?layerById("background").start:0
  const index=Math.max(0,Math.min(108000,Math.floor(time*fps+1e-6)-Math.ceil(start*fps/1000)))
  const at=sequenceAt(seq,index,fps),clip=seq.clips[at.n]
  // Paused seek uses exact output-frame time; playing samples about 5 fps.
  const local=clip.kind==='image'?0:playing?Math.floor(at.local/Math.max(1,Math.round(fps/5)))*Math.max(1,Math.round(fps/5)):at.local
  const owner=[workspaceKey,tr().id,aspectNo(),fps,clip.ref,clip.kind,clip.in||0,clip.out||0,seq.shade].join(':')
  return {owner,key:owner+':'+local,index:seq.clips.slice(0,at.n).reduce((sum,c)=>sum+Math.ceil(bgLength(c)*fps/1000),0)+local,fps,aspect:aspectNo(),seq}
}
function requestBackground(params){
  if(bgPending||busy||!window.projectApi||bgFailed===params.key||bgFrame&&bgFrame.key===params.key)return
  bgPending={...params,request:String(++bgSerial)}
  projectApi.backgroundFrame(JSON.stringify({key:bgPending.request,seq:params.seq,index:params.index,fps:params.fps,aspect:params.aspect}))
}
function receiveBackground(raw){
  const result=JSON.parse(raw), pending=bgPending
  if(!pending||result.key!==pending.request)return
  bgPending=null
  if(result.error||!result.jpeg){
    bgFailed=pending.key
    if(bgWanted&&bgWanted.owner===pending.owner) $('bgState').textContent='Không đọc được khung nền. Kiểm tra FFmpeg hoặc nguồn.'
    if(design().sequence)visual()
    return
  }
  const img=new Image()
  img.onload=()=>{
    // A frame from a different source/ratio must not appear after a seek.
    if(bgWanted&&bgWanted.owner===pending.owner){
      bgFrame={...pending,img}
      bgFailed=null
    }
    if(design().sequence)visual()
  }
  img.onerror=()=>{bgFailed=pending.key;$('bgState').textContent='Không đọc được preview.'}
  img.src='data:image/jpeg;base64,'+result.jpeg
}
function paintSequence(canvas,time){
  const seq=design().sequence, H=heightsMV[aspectNo()], a=canvas.getContext('2d'), scale=canvas.width/1440
  const params=sequencePacket(seq,time)
  bgWanted=params
  requestBackground(params)
  a.setTransform(scale,0,0,scale,0,0)
  a.globalAlpha=1
  a.fillStyle='#101114';a.fillRect(0,0,1440,H)
  backgroundAlphaPreview=design().composition?layerOpacity(layerById('background'),time):1
  if(bgFrame&&bgFrame.owner===params.owner&&backgroundAlphaPreview){
    const [z,x,y]=animatedCamera(time)
    a.save();a.globalAlpha=1
    a.translate(-(z-1)*1440*x,-(z-1)*H*y);a.scale(z,z)
    a.drawImage(bgFrame.img,0,0,1440,H)
    a.restore()
    const [dip,color]=animatedDip(seq,time)
    if(dip){a.globalAlpha=dip;a.fillStyle=color;a.fillRect(0,0,1440,H);a.globalAlpha=1}
    if(backgroundAlphaPreview<1){a.fillStyle="#101114";a.globalAlpha=1-backgroundAlphaPreview;a.fillRect(0,0,1440,H);a.globalAlpha=1}
  }
  const status=$('bgState')
  status.hidden=false
  status.textContent=bgFailed===params.key?'Lỗi đọc nền · kiểm tra nguồn':bgFrame&&bgFrame.key===params.key?
    (seq.clips[0].kind==='video'?'Video nền · preview giảm mẫu':'Slideshow ảnh'):'Đang đọc khung nền…'
}
function resetBackgroundPreview(){
  bgWanted=bgFrame=bgFailed=null
  $('bgState').hidden=true
}
function applySequence(seq,sizes){
  design().sequence=copyData(seq)
  tr().sequenceSizes={...sizes}
  ensureComposition()
  resetBackgroundPreview()
  changed();settings();syncDesigner()
}
function removeSequence(){
  delete design().sequence
  tr().sequenceSizes={}
  resetBackgroundPreview()
  changed();settings()
}

function showBackground(){
  if(!tr().buffer||busy||importing||projectBusy)return
  stop()
  let work=design().sequence?copyData(design().sequence):{version:1,clips:[],repeat:true,shade:25}
  const sizes={...tr().sequenceSizes}
  dialog('Background & Video',
    '<div class="bgEditor"><div class="bgIntro"><span>Chỉ hình ảnh từ video nền; audio master giữ nguyên.</span>'+
    '<div class="row"><button id="bgPickVideo" class="outline">Chọn video MP4 / MOV / WebM</button><button id="bgPickImages" class="outline">Thêm ảnh slideshow</button></div>'+
    '<input id="bgVideoFile" type="file" accept=".mp4,.mov,.webm,.mkv" hidden><input id="bgImageFiles" type="file" accept=".png,.jpeg,.jpg,.webp" multiple hidden>'+
    '<div id="bgDrop" tabindex="0">Thả video hoặc ảnh tại đây</div></div>'+
    '<div id="bgClips"></div><div class="bgOptions"><label>Độ tối nền (%) <input id="bgShade" type="number" min="0" max="75" step="1"></label>'+
    '<label>Cuối đoạn<select id="bgRepeat"><option value="loop">Lặp lại</option><option value="hold">Giữ khung cuối</option></select></label></div>'+
    '<div id="bgMessage" class="warning" role="status"></div><div class="actions lined"><button id="bgRemove" class="remove">Về nền tĩnh</button><button id="bgApply" class="primary">Áp dụng nền</button></div></div>')
  const msg=$('bgMessage'), panel=$('bgClips')
  $('bgShade').value=work.shade
  $('bgRepeat').value=work.repeat?'loop':'hold'
  function valid(){
    const shade=Number($('bgShade').value)
    if($('bgShade').value===''||!Number.isInteger(shade)||shade<0||shade>75)return false
    if(!work.clips.length||work.clips.length>12)return false
    if(work.clips.some(c=>c.kind==='image'?(!Number.isInteger(c.duration)||c.duration<100||c.duration>1800000):
       (!Number.isInteger(c.in)||!Number.isInteger(c.out)||c.in<0||c.out>c.duration||c.out-c.in<100)))return false
    return work.clips.reduce((sum,c)=>sum+bgLength(c),0)<=1800000
  }
  function refresh(){
    $('bgApply').disabled=projectBusy||!valid()
  }
  function number(parent,label,value,min,max,fn){
    const lab=document.createElement('label');lab.textContent=label
    const input=document.createElement('input');input.type='number';input.min=min;input.max=max
    input.step='.001';input.value=value/1000
    input.oninput=()=>{fn(input.value===''?NaN:Math.round(Number(input.value)*1000));refresh()}
    lab.append(input);parent.append(lab)
  }
  function render(){
    panel.textContent=''
    if(!work.clips.length){panel.textContent='Chưa có nguồn nền. Chọn một video hoặc tối đa 12 ảnh.';refresh();return}
    work.clips.forEach((clip,i)=>{
      const row=document.createElement('div');row.className='bgClip'
      const head=document.createElement('div');head.className='row spread'
      const name=document.createElement('strong');name.textContent=(i+1)+'. '+clip.name;head.append(name)
      const actions=document.createElement('div');actions.className='row'
      if(clip.kind==='image'){
        const up=button(actions,'↑',()=>{[work.clips[i-1],work.clips[i]]=[work.clips[i],work.clips[i-1]];render()},'outline')
        up.disabled=i===0;up.title='Đưa ảnh lên trước'
        const down=button(actions,'↓',()=>{[work.clips[i+1],work.clips[i]]=[work.clips[i],work.clips[i+1]];render()},'outline')
        down.disabled=i===work.clips.length-1;down.title='Đưa ảnh xuống sau'
      }
      button(actions,'Gỡ',()=>{work.clips.splice(i,1);render()},'remove')
      head.append(actions);row.append(head)
      const fields=document.createElement('div');fields.className='bgOptions'
      if(clip.kind==='video'){
        const detail=document.createElement('small');detail.textContent='Nguồn '+sec(clip.duration)+' giây · trim tối thiểu 0,1 giây';row.append(detail)
        number(fields,'Điểm vào (s)',clip.in,0,clip.duration/1000,v=>clip.in=v)
        number(fields,'Điểm ra (s)',clip.out,0,clip.duration/1000,v=>clip.out=v)
      }else number(fields,'Thời lượng (s)',clip.duration,.1,1800,v=>clip.duration=v)
      row.append(fields);panel.append(row)
    })
    refresh()
  }
  async function ingest(files,kind){
    if(projectBusy||!files.length)return
    const target=tr()
    if(kind==='video'&&files.length!==1){msg.textContent='Chọn đúng một video.';return}
    const existing=kind==='image'&&work.clips.every(c=>c.kind==='image')?work.clips.slice():[]
    if(files.length+existing.length>12){msg.textContent='Tối đa 12 ảnh.';return}
    projectBusy=true
    $('close').hidden=true
    for(const b of all('#dialogbody button'))b.disabled=true
    msg.textContent='Đang kiểm tra và lưu nguồn…'
    try{
      const added=[],pending={...sizes}
      for(const f of files){
        if(!f.size||f.size>(kind==='video'?120:10)*1048576)throw Error('Tệp vượt giới hạn 120 MB/video hoặc 10 MB/ảnh.')
        const ref=await storeFile(f)
        if(!fitsProject(ref,f.size,pending))throw Error('Dự án vượt 512 MB.')
        const info=await archive('backgroundInspect',{ref,kind})
        pending[ref]=f.size
        const clip={kind,ref,name:f.name.slice(0,200),duration:kind==='video'?info.duration:Math.min(5000,Math.max(100,Math.round(dur()*1000)))}
        if(kind==='video'){clip.in=0;clip.out=info.duration}
        added.push(clip)
      }
      if(tr()!==target)throw Error('Bản thu đã thay đổi.')
      Object.assign(sizes,pending)
      work.clips=existing.concat(added)
      msg.textContent='Nguồn đã kiểm tra. Chỉnh thời gian rồi bấm Áp dụng.'
    }catch(e){msg.textContent=e.message}
    finally{
      projectBusy=false;$('close').hidden=false
      for(const b of all('#dialogbody button'))b.disabled=false
      render()
    }
  }
  $('bgPickVideo').onclick=()=>$('bgVideoFile').click()
  $('bgPickImages').onclick=()=>$('bgImageFiles').click()
  $('bgVideoFile').onchange=e=>{const files=[...e.target.files];e.target.value='';ingest(files,'video')}
  $('bgImageFiles').onchange=e=>{const files=[...e.target.files];e.target.value='';ingest(files,'image')}
  $('bgDrop').ondragover=e=>{e.preventDefault();e.stopPropagation()}
  $('bgDrop').ondrop=e=>{
    e.preventDefault();e.stopPropagation()
    const files=[...e.dataTransfer.files]
    const image=files.every(f=>/\.(png|jpe?g|webp)$/i.test(f.name))
    if(!files.length)return
    if(!image&&(files.length!==1||!/\.(mp4|mov|webm|mkv)$/i.test(files[0].name))){msg.textContent='Thả một video hoặc nhóm ảnh.';return}
    ingest(files,image?'image':'video')
  }
  $('bgShade').oninput=refresh
  $('bgApply').onclick=()=>{
    if(!valid())return
    work.shade=Number($('bgShade').value);work.repeat=$('bgRepeat').value==='loop'
    const use={};for(const c of work.clips)use[c.ref]=sizes[c.ref]
    applySequence(work,use);$('modal').close()
  }
  $('bgRemove').onclick=()=>{removeSequence();$('modal').close()}
  render()
}
function initBackground(){
  $('backgroundMedia').onclick=showBackground
  $('designerBackground').onclick=showBackground
}

let testBackgroundAssets
async function waitBackground(){
  for(let i=0;i<100;i++){
    await new Promise(r=>setTimeout(r,50))
    if(bgWanted&&bgFrame&&bgFrame.key===bgWanted.key)return
    if(bgWanted&&bgFailed===bgWanted.key)throw Error('Preview nền thất bại.')
  }
  throw Error('Preview nền timeout.')
}
async function testVideoBackground(){
  testBackgroundAssets=await archive('backgroundFixture')
  const v=testBackgroundAssets[0],info=await archive('backgroundInspect',{ref:v.ref,kind:'video'})
  if(info.duration!==800)throw Error('Video fixture duration '+info.duration)
  applySequence({version:1,repeat:true,shade:0,clips:[{kind:'video',ref:v.ref,name:v.name,duration:v.duration,in:0,out:v.duration}]},{[v.ref]:v.bytes})
  showBackground()
  const inputs=all('#bgClips input')
  inputs[0].value='.100';inputs[0].dispatchEvent(new Event('input'))
  inputs[1].value='.500';inputs[1].dispatchEvent(new Event('input'))
  if($('bgApply').disabled)throw Error('Trim fields refused')
  $('bgApply').click()
  if(design().sequence.clips[0].in!==100||design().sequence.clips[0].out!==500)throw Error('Trim values')
  seek(.01);await waitBackground()
  const a=$('art').getContext('2d')
  let px=a.getImageData(10,10,1,1).data
  if(px[0]<px[2]+20)throw Error('Preview first frame '+px)
  seek(.25);await waitBackground()
  px=a.getImageData(10,10,1,1).data
  if(px[2]<px[0]+20)throw Error('Preview second frame '+px)
  seek(.45);await waitBackground()
  px=a.getImageData(10,10,1,1).data
  if(px[0]<px[2]+20)throw Error('Preview loop '+px)
}
async function testSlidesBackground(){
  const clips=testBackgroundAssets.slice(1).map(v=>({kind:'image',ref:v.ref,name:v.name,duration:400}))
  const sizes=Object.fromEntries(testBackgroundAssets.slice(1).map(v=>[v.ref,v.bytes]))
  applySequence({version:1,repeat:false,shade:0,clips},sizes)
  showBackground()
  // Move first image down and then back; verify ordering control.
  all('#bgClips button')[1].click()
  all('#bgClips button')[1].click()
  $('bgApply').click()
  if(design().sequence.clips[0].ref!==clips[0].ref)throw Error('Slide order')
  seek(.1);await waitBackground()
  seek(.9);await waitBackground()
  const px=$('art').getContext('2d').getImageData(10,10,1,1).data
  if(px[1]<px[0]+20)throw Error('Slide hold '+px)
}
