// The editor holds decoded previews. Only the whitelisted manifest and original
// file bytes enter a portable project. No absolute file paths are persisted.
const chunkSize=384*1024
const labels=['Bản nháp','Chờ duyệt','Đã duyệt','Đã đăng']
const platforms=['YouTube','Facebook']
const rights=['Chưa xác nhận','Được phép','Không được phép']
const projectTracks=()=>tracks.filter(t=>t.buffer)
const projectLength=()=>projectTracks().reduce((sum,t)=>sum+t.d,0)
const makeId=()=>Array.from(crypto.getRandomValues(new Uint8Array(16)),v=>v.toString(16).padStart(2,'0')).join('')
let projectName='Dự án mới', projectBusy=false, restoring=false
let revision=0, autosaveTimer, writeChain=Promise.resolve()
let batchComplete=null, batchActive=false, batchStop=false, batchPrefix=''
let lastDraftOK=true

async function rpc(action,data=null) {
  await ready
  const text=await new Promise(resolve=>projectApi.request(action,JSON.stringify(data),resolve))
  const result=JSON.parse(text)
  if(result.error) throw Error(result.error)
  return result.value
}

async function archive(action,data=null) {
  await ready
  return new Promise((resolve,reject)=>{
    function receive(text) {
      projectApi.completed.disconnect(receive)
      const result=JSON.parse(text)
      if(result.error) reject(Error(result.error))
      else resolve(result.value)
    }
    projectApi.completed.connect(receive)
    projectApi.archive(action,JSON.stringify(data))
  })
}

function to64(bytes) {
  const parts=[]
  for(let i=0;i<bytes.length;i+=8192) parts.push(String.fromCharCode(...bytes.subarray(i,i+8192)))
  return btoa(parts.join(''))
}

async function storeFile(f) {
  let ref
  for(let i=0;i<f.size;i+=chunkSize) {
    const bytes=new Uint8Array(await f.slice(i,i+chunkSize).arrayBuffer())
    ref=await rpc('store',{data:to64(bytes),first:i===0,last:i+chunkSize>=f.size})
  }
  if(!ref) throw Error('Không thể lưu tệp nguồn.')
  return ref
}

async function fetchBytes(ref,size) {
  const bytes=new Uint8Array(size)
  for(let offset=0;offset<size;offset+=chunkSize) {
    const part=atob(await rpc('chunk',{ref,offset}))
    if(part.length!==Math.min(chunkSize,size-offset)) throw Error('Dữ liệu tệp bị thiếu.')
    for(let j=0;j<part.length;j++) bytes[offset+j]=part.charCodeAt(j)
  }
  if(crypto.subtle) {
    const digest=await crypto.subtle.digest('SHA-256',bytes)
    if(Array.from(new Uint8Array(digest),v=>v.toString(16).padStart(2,'0')).join('')!==ref)
      throw Error('Tệp đính kèm đã thay đổi.')
  }
  return bytes
}

function newRecord(parent,audio,bytes) {
  const copies=parent?projectTracks().filter(t=>t.song===parent.song):[]
  let v=copies.length+1
  while(copies.some(t=>t.label==='V'+v)) v++
  return {
    audio, bytes, id:makeId(), song:parent?parent.song:makeId(), label:'V'+v,
    master:!parent, title:parent?(parent.title===undefined?parent.n:parent.title):undefined,
    artist:parent?parent.artist:undefined, notes:'',
    channels:platforms.map(()=>({rights:0,state:0,url:''})),
    design:parent?{...copyData(parent.design),cues:[]}:newDesignForTrack(),
    sequenceSizes:parent?{...parent.sequenceSizes}:{},
    settings:options(),media:parent?{...parent.media}:{}
  }
}

function newDesignForTrack(){const d=copyData({...design(),cues:[]});delete d.sequence;return d}
function fitsProject(ref,bytes,extra={}) {
  const sizes=new Map([[ref,bytes],...Object.entries(extra)])
  for(const t of projectTracks()) {
    sizes.set(t.audio,t.bytes)
    Object.values(t.media).forEach(obj=>sizes.set(obj.ref,obj.bytes))
    for(const [id,n] of Object.entries(t.sequenceSizes||{})) sizes.set(id,n)
  }
  return [...sizes.values()].reduce((a,b)=>a+b,0)<=512*1024*1024
}

function manifest(real=projectTracks(),selected=tr(),name=projectName,at=pos) {
  if(!real.length) return null
  return {
    format:real.some(t=>t.design&&t.design.typography)?'TriTon/6':real.some(t=>t.design&&t.design.visualizer)?'TriTon/5':real.some(t=>t.design&&t.design.animation)?'TriTon/4':real.some(t=>t.design&&t.design.sequence)?'TriTon/3':'TriTon/2',name,selected:selected.id||real[0].id,
    millis:selected.buffer?Math.round(at*1000):0,
    tracks:real.map(t=>({
      id:t.id,song:t.song,master:t.master,label:t.label,filename:t.filename,
      title:t.title===undefined?t.n:t.title,artist:t.artist===undefined?'TriTon Studio':t.artist,
      design:t.design||defaultDesign(),audio:t.audio,settings:t.settings,notes:t.notes,channels:t.channels,
      background:t.media.background?t.media.background.ref:null,
      logo:t.media.logo?t.media.logo.ref:null,cover:t.media.cover?t.media.cover.ref:null
    }))
  }
}

function draftState(text,warning=false) {
  $('projectName').textContent=projectName
  $('projectName').title=projectName
  $('draftState').textContent=text
  $('draftState').classList.toggle('problem',warning)
}

function invalidate(t) {
  let reset=false
  for(const row of t.channels) {
    if(row.state>=2) {
      row.state=1
      reset=true
    }
  }
  if(reset) note('Nội dung đã đổi. Cần duyệt lại phiên bản này.')
}

function changed(content=true) {
  if(restoring || batchActive || !tr().buffer) return
  tr().settings=options()
  if(content) invalidate(tr())
  revision++
  draftState('Đang lưu nháp…')
  clearTimeout(autosaveTimer)
  autosaveTimer=setTimeout(flushDraft,450)
}

function flushDraft() {
  clearTimeout(autosaveTimer)
  const doc=manifest(), n=revision
  if(!doc) return Promise.resolve(true)
  writeChain=writeChain.then(async()=>{
    try {
      await rpc('draft',doc)
      lastDraftOK=true
      if(n===revision) draftState('Đã lưu nháp')
      return true
    } catch(e) {
      lastDraftOK=false
      draftState('Chưa lưu nháp',true)
      note('Không lưu được bản nháp. '+e.message)
      return false
    }
  })
  return writeChain
}

function onExit() {
  if(projectBusy || busy || importing || batchActive) return 'busy'
  if($('statsModal').open && statsBusy) return 'busy'
  if($('statsModal').open && statsDirty()) return 'stats'
  if($('planModal').open && releaseDirty()) return 'release'
  clearTimeout(autosaveTimer)
  const doc=manifest()
  return doc?JSON.stringify(doc):null
}

async function emptyProject(name='Dự án mới') {
  clearTimeout(autosaveTimer)
  await writeChain
  await rpc('new')
  projectName=name
  revision=0
  lastDraftOK=true
  draftState('Chưa có bản thu')
}

function dialog(title,body) {
  $('modal').classList.add('wide')
  modal(title,'<div class="stack">'+body+'</div>')
}

function field(label,id,limit=80) {
  return '<label class="field">'+label+'<input id="'+id+'" maxlength="'+limit+'"></label>'
}

function line(container,name,detail='') {
  const row=document.createElement('div')
  row.className='entry'
  const box=document.createElement('div')
  box.className='grow'
  const title=document.createElement('div')
  title.className='name'
  title.textContent=name
  title.title=name
  const sub=document.createElement('span')
  sub.className='sub status'
  sub.textContent=detail
  box.append(title,sub)
  row.append(box)
  container.append(row)
  return row
}

function button(container,title,action,cls='outline') {
  const btn=document.createElement('button')
  btn.className=cls
  btn.textContent=title
  btn.onclick=action
  container.append(btn)
  return btn
}

async function withProgress(title,task) {
  if(projectBusy || batchActive || importing || busy) return
  stop()
  projectBusy=true
  $('close').hidden=true
  dialog(title,'<p id="loading">Đang xử lý trên máy…</p>')
  try {
    await task()
    $('modal').close()
  } catch(e) {
    dialog('Chưa hoàn tất','<p id="problem"></p>')
    $('problem').textContent=e.message
    if(!lastDraftOK) draftState('Chưa lưu nháp',true)
  } finally {
    projectBusy=false
    $('close').hidden=false
    syncExport()
  }
}

async function beforeSwitch() {
  if(projectTracks().length && !await flushDraft())
    throw Error('Chưa lưu được dự án hiện tại. Hãy kiểm tra ổ đĩa rồi thử lại.')
}

function saveAs() {
  return withProgress('Lưu dự án',async()=>{
    await flushDraft()
    const result=await archive('save',manifest())
    if(result) note('Đã lưu '+result.name)
  })
}

async function decodeImage(bytes) {
  const url=URL.createObjectURL(new Blob([bytes]))
  const img=new Image()
  try {
    await new Promise((ok,fail)=>{
      img.onload=ok
      img.onerror=()=>fail(Error('Không thể đọc ảnh.'))
      img.src=url
    })
    if(!img.width || !img.height || img.width*img.height>36000000) throw Error('Ảnh quá lớn.')
    return img
  } catch(e) {
    URL.revokeObjectURL(url)
    throw e
  }
}

async function restoreProject(packet) {
  const {doc,sizes}=packet, next=[], pictures=new Map()
  let duration=0
  const verifiedBackgrounds=new Map()
  try {
    for(const rec of doc.tracks) {
      if($('loading')) $('loading').textContent='Đang đọc bản '+(next.length+1)+' / '+doc.tracks.length+' · '+rec.filename
      const bytes=await fetchBytes(rec.audio,sizes[rec.audio])
      const buffer=await audioContext().decodeAudioData(bytes.buffer)
      duration+=buffer.duration
      if(!buffer.duration || duration>1800.001 || buffer.numberOfChannels>2)
        throw Error('Dự án vượt giới hạn âm thanh.')
      const media={}
      for(const key of ['background','cover','logo']) {
        const ref=rec[key]
        if(!ref) continue
        if(sizes[ref]>10*1024*1024) throw Error('Ảnh trong dự án quá lớn.')
        if(!pictures.has(ref)) {
          const data=await fetchBytes(ref,sizes[ref])
          if(!validPicture(data)) throw Error('Định dạng ảnh không hỗ trợ.')
          pictures.set(ref,{ref,bytes:data.length,img:await decodeImage(data)})
        }
        media[key]=pictures.get(ref)
      }
      if(rec.design && rec.design.cues.some(c=>c[0]>Math.round(buffer.duration*1000)+10))
        throw Error('Phụ đề vượt thời lượng bản thu.')
      const sequenceSizes={}
      if(rec.design&&rec.design.sequence){
        for(const clip of rec.design.sequence.clips){
          if(!(sizes[clip.ref]>0)) throw Error('Thiếu nguồn nền.')
          const k=clip.kind+clip.ref
          if(!verifiedBackgrounds.has(k)) verifiedBackgrounds.set(k,await archive('backgroundInspect',{ref:clip.ref,kind:clip.kind}))
          const info=verifiedBackgrounds.get(k)
          if(clip.kind==='video'&&info.duration!==clip.duration)throw Error('Thời lượng video nền đã thay đổi.')
          sequenceSizes[clip.ref]=sizes[clip.ref]
        }
      }
      next.push({...rec,sequenceSizes, design:rec.design||defaultDesign(),media,buffer,bytes:bytes.length,d:buffer.duration,t:rec.settings.theme,
        n:rec.filename.replace(/\.[^.]+$/,'')||rec.filename,
        type:rec.filename.split('.').pop().toUpperCase().slice(0,8)})
    }
    await rpc('activate')
  } catch(e) {
    pictures.forEach(item=>URL.revokeObjectURL(item.img.src))
    throw e
  }
  // Only replace the visible timeline after every source has decoded.
  restoring=true
  try {
    clearTimeout(autosaveTimer)
    stop()
    releaseImages()
    tracks.splice(0,tracks.length-3,...next)
    projectName=doc.name
    $('filter').value=''
    select(next.findIndex(t=>t.id===doc.selected))
    seek(doc.millis/1000)
    revision=0
  } finally {restoring=false}
  await flushDraft()
}

function freePictures(media) {
  const keep=new Set()
  projectTracks().forEach(t=>Object.values(t.media).forEach(m=>keep.add(m.img)))
  Object.values(media).forEach(m=>{if(!keep.has(m.img)) URL.revokeObjectURL(m.img.src)})
}

function releaseImages() {
  projectTracks().forEach(t=>Object.values(t.media).forEach(m=>URL.revokeObjectURL(m.img.src)))
}

function loadProject(key) {
  return withProgress(key?'Khôi phục bản nháp':'Mở dự án',async()=>{
    await beforeSwitch()
    const packet=key?await rpc('restore',key):await archive('open')
    if(packet) await restoreProject(packet)
  })
}

function newProject() {
  return withProgress('Tạo dự án',async()=>{
    await beforeSwitch()
    await emptyProject()
    releaseImages()
    tracks.splice(0,tracks.length-3)
    select(0)
  })
}

async function showProjects() {
  if(importing || projectBusy || busy) return
  stop()
  dialog('Quản lý dự án',
    field('Tên dự án','renameProject',100)+
    '<div class="actions"><button id="rename" class="outline">Đổi tên</button><button id="newProject" class="outline">Tạo mới</button><button id="openProject" class="outline">Mở .triton</button><button id="archive" class="primary">Lưu thành…</button></div>'+
    '<p class="sub">Tệp .triton chứa cả bản thu và ảnh. Bản nháp tự lưu trên máy. Tạo mới hoặc mở dự án khác sẽ giữ lại bản nháp hiện tại.</p>'+
    '<div class="cols"><button class="outline" id="projectMusic">Thư viện toàn kho</button><button class="outline" id="openBackup">Sao lưu và phục hồi</button></div>'+
    '<button id="projectHealth" class="outline">Kiểm tra sức khỏe kho</button>'+
    '<div class="sectionTitle lined">Bản nháp trên máy</div><div id="recent" class="scroller"></div>')
  $('openBackup').onclick=showBackup
  $('projectMusic').onclick=showMusic
  $('projectHealth').onclick=()=>showHealth()
  $('renameProject').value=projectName
  const rename=()=>{
    const value=$('renameProject').value.trim()
    if(value) {
      projectName=value
      $('projectName').textContent=value
      if(tr().buffer) changed(false)
    }
  }
  $('rename').onclick=()=>{rename();$('modal').close()}
  $('archive').disabled=!projectTracks().length
  $('archive').onclick=()=>{rename();saveAs()}
  $('openProject').onclick=()=>loadProject()
  $('newProject').onclick=newProject
  const list=$('recent')
  try {
    if(tr().buffer) await flushDraft()
    const rows=await rpc('recent')
    if(!rows.length) list.textContent='Bản nháp sẽ xuất hiện sau khi nhập bản thu.'
    for(const d of rows) {
      const row=line(list,d.name,d.count+' bản thu · '+new Date(d.updated).toLocaleString('vi-VN')+(d.backup?' · dự phòng':''))
      if(d.current) button(row,'Đang mở',null,'badge').disabled=true
      else {
        button(row,'Khôi phục',()=>loadProject(d.key))
        button(row,'Xóa',async()=>{try {await rpc('forget',d.key);showProjects()}catch(e){note(e.message)}},'remove')
      }
    }
  } catch(e) {list.textContent=e.message}
}

$('projects').onclick=showProjects
$('saveProject').onclick=saveAs
function fold(text) {
  return text.toLocaleLowerCase('vi').normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/đ/g,'d')
}

function matches(t) {
  const text=[t.title,t.artist,t.n,t.label,t.song,t.id,t.master?'master':'',...t.channels.map(c=>labels[c.state])].join(' ')
  return fold(text).includes(fold($('filter').value.trim()))
}

$('filter').oninput=()=>{
  for(const [i,b] of Array.from($('tracks').children).entries())
    b.hidden=tracks[i].buffer?!matches(tracks[i]):projectTracks().length>0
}

function showProfile() {
  const t=tr()
  if(!t.buffer || importing) return
  stop()
  dialog('Hồ sơ bản thu',
    '<div class="sub" id="trackId"></div><div class="cols">'+field('Phiên bản','labelVersion')+
    '<label class="field">Bản chính<span><input type="checkbox" id="master"> Dùng làm master</span></label></div>'+
    '<div class="actions"><button id="addVersion" class="outline">Thêm bản thu cùng bài</button></div>'+
    '<div class="sectionTitle lined">Quyền và phát hành</div><div class="sub">Đây là hồ sơ chung của bản thu. Dùng Phát hành để quản lý riêng từng MP4 đã xuất.</div>'+
    '<div id="channels" class="stack"></div>'+
    '<label class="field">Ghi chú / bằng chứng quyền sử dụng<textarea id="notes" maxlength="1000"></textarea></label>'+
    '<div id="profileError" class="warning"></div><div class="actions"><button id="applyProfile" class="primary">Lưu hồ sơ</button></div>')
  $('trackId').textContent=t.filename+' · Mã bài '+t.song.slice(0,8)+' · Mã bản thu '+t.id.slice(0,8)
  $('master').checked=t.master
  $('master').disabled=t.master
  $('labelVersion').value=t.label
  $('notes').value=t.notes
  const elements=[]
  for(const [i,c] of t.channels.entries()) {
    const row=document.createElement('div')
    row.className='cols'
    row.innerHTML='<label class="field">'+platforms[i]+' · Quyền<select></select></label>'+
      '<label class="field">Trạng thái<select></select></label><label class="field" style="grid-column:1/-1">Liên kết bài đăng<input maxlength="500" placeholder="https://…"></label>'
    const [r,s]=row.querySelectorAll('select')
    rights.forEach(text=>r.add(new Option(text)))
    labels.forEach(text=>s.add(new Option(text)))
    r.selectedIndex=c.rights
    s.selectedIndex=c.state
    const link=row.querySelector('input')
    link.value=c.url
    elements.push({r,s,link})
    $('channels').append(row)
  }
  function saveProfile() {
    const label=$('labelVersion').value.trim()
    const channels=elements.map(e=>({rights:e.r.selectedIndex,state:e.s.selectedIndex,url:e.link.value.trim()}))
    let error=''
    if(!label || projectTracks().some(x=>x!==t && x.song===t.song && fold(x.label)===fold(label)))
      error='Nhập tên phiên bản riêng cho bản thu này.'
    if(channels.some(c=>c.state>=2 && c.rights!==1))
      error='Cần xác nhận quyền trước khi duyệt hoặc đánh dấu đã đăng.'
    if(channels.some(c=>c.url && !/^https?:\/\/[^\s]+$/i.test(c.url)))
      error='Liên kết cần bắt đầu bằng https:// hoặc http://.'
    if(error) {
      $('profileError').textContent=error
      return false
    }
    t.channels=channels
    t.label=label
    t.notes=$('notes').value
    if($('master').checked) projectTracks().filter(x=>x.song===t.song).forEach(x=>x.master=x===t)
    list()
    changed(false)
    $('modal').close()
    return true
  }
  $('applyProfile').onclick=saveProfile
  $('addVersion').onclick=()=>{
    if(!saveProfile()) return
    $('versionFile').onchange=e=>{
      const f=e.target.files[0]
      e.target.value=''
      if(f) openFiles([f],t)
    }
    $('versionFile').click()
  }
}
$('profile').onclick=showProfile

function validPicture(data) {
  const sig=Array.from(data.subarray(0,12))
  return (sig[0]===255 && sig[1]===216 && sig[2]===255) ||
    sig.slice(0,8).join(',')==='137,80,78,71,13,10,26,10' ||
    (String.fromCharCode(...sig.slice(0,4))==='RIFF' && String.fromCharCode(...sig.slice(8))==='WEBP')
}

async function addPicture(key,f) {
  if(f.size>10*1024*1024) throw Error('Ảnh vượt quá 10 MB.')
  const bytes=new Uint8Array(await f.arrayBuffer())
  if(!validPicture(bytes)) throw Error('Chọn ảnh PNG, JPEG hoặc WebP.')
  const img=await decodeImage(bytes)
  try {
    const ref=await storeFile(f)
    if(!fitsProject(ref,f.size)) throw Error('Dự án vượt 512 MB.')
    const old=tr().media[key]
    tr().media[key]={ref,bytes:f.size,img}
    if(key==="background"){delete design().sequence;tr().sequenceSizes={}}
    if(old) freePictures({old})
    changed()
    list()
    settings()
  } catch(e) {
    URL.revokeObjectURL(img.src)
    throw e
  }
}

function showImages() {
  if(!tr().buffer) return
  stop()
  dialog('Ảnh & logo','<p>Dùng ảnh tĩnh JPG, PNG hoặc WebP tối đa 10 MB. Nền phủ kín khung, bìa cắt vuông ở giữa, logo nằm ở góc trên bên phải.</p><div id="pictures" class="stack"></div><div class="actions"><button class="primary" id="endPics">Xong</button></div>')
  $('endPics').onclick=()=>$('modal').close()
  for(const [key,title] of [['background','Hình nền'],['cover','Ảnh bìa'],['logo','Logo']]) {
    const src=tr().media[key]
    const row=line($('pictures'), title, src?'Đang dùng':'Chưa chọn')
    const thumb=document.createElement(src?'img':'div')
    thumb.className='pic placeholder'
    if(src) thumb.src=src.img.src
    else thumb.textContent='+'
    row.prepend(thumb)
    const file=document.createElement('input')
    file.type='file'
    file.accept='.png,.jpg,.jpeg,.webp'
    file.hidden=true
    row.append(file)
    file.onchange=async()=>{
      const f=file.files[0]
      if(!f) return
      projectBusy=true
      $('close').hidden=true
      $('dialogbody').querySelectorAll('button').forEach(b=>b.disabled=true)
      let problem=''
      try {await addPicture(key,f)} catch(e) {problem=e.message}
      finally {
        $('close').hidden=false
        projectBusy=false
        showImages()
        if(problem) {
          const p=document.createElement('span')
          p.className='warning'
          p.textContent=problem
          $('pictures').append(p)
        }
      }
    }
    button(row,src?'Thay ảnh':'Chọn ảnh',()=>file.click())
    if(src) button(row,'Gỡ',()=>{
      delete tr().media[key]
      freePictures({src})
      changed()
      list()
      settings()
      showImages()
    },'remove')
  }
}
$('images').onclick=showImages

function showBatch() {
  if($('batch').disabled || busy || projectBusy) return
  stop()
  dialog('Xuất loạt',
    '<p>Mặc định chọn bản chính của mỗi bài. Chọn nhiều tỷ lệ để xuất cùng một bản thu. Để trống nếu muốn giữ tỷ lệ riêng từng bản.</p>'+
    '<div class="row spread" id="ratios">'+formats.map((f,i)=>'<label><input type="checkbox" value="'+i+'">'+f+'</label>').join('')+'</div>'+
    '<div id="jobs" class="scroller"></div>'+renderChoices()+keepControl()+'<div class="actions"><button class="outline" id="allJobs">Chọn tất cả</button><button class="primary" id="startJobs">Chọn thư mục và xuất</button></div>')
  bindRenderChoices(true)
  const boxes=projectTracks().map(t=>{
    const row=document.createElement('label')
    row.className='entry'
    const box=document.createElement('input')
    box.type='checkbox'
    box.checked=t.master
    const name=document.createElement('span')
    name.className='grow name'
    name.textContent=(t.title||t.n)+' · '+t.label+(t.master?' ★':'')
    name.title=t.filename
    const desc=document.createElement('span')
    desc.className='sub'
    desc.textContent=dimensions(t.settings).join(' × ')+' · '+t.settings.fps+' fps'
    row.append(box,name,desc)
    $('jobs').append(row)
    return {box,t}
  })
  const ratios=()=>all('#ratios input:checked').map(x=>Number(x.value))
  function refresh() {
    const n=boxes.filter(x=>x.box.checked).length
    $('startJobs').disabled=!n
    $('startJobs').textContent='Xuất '+(n*(ratios().length||1))+' video…'
    $('allJobs').textContent=n===boxes.length?'Bỏ chọn':'Chọn tất cả'
  }
  all('#ratios input').forEach(x=>x.onchange=refresh)
  boxes.forEach(x=>x.box.onchange=refresh)
  $('allJobs').onclick=()=>{
    const next=!boxes.every(x=>x.box.checked)
    boxes.forEach(x=>x.box.checked=next)
    refresh()
  }
  refresh()
  $('startJobs').onclick=()=>runBatch(boxes.filter(x=>x.box.checked).map(x=>x.t),ratios())
}

async function runBatch(sources,ratios=[]) {
  const queue=[]
  for(const t of sources) {
    for(const aspect of (ratios.length?ratios:[t.settings.aspect])) queue.push({t,aspect})
  }
  if(batchActive || busy || !queue.length) return
  const original=tr(), when=pos, results=[]
  const keep=!!($('keepBuild') && $('keepBuild').checked)
  batchActive=true
  historyWarning=''
  $('dialogbody').querySelectorAll('button,input,select').forEach(b=>b.disabled=true)
  batchStop=false
  $('close').hidden=true
  try {
    if(!await rpc('batch')) {
      $('dialogbody').querySelectorAll('button,input,select').forEach(b=>b.disabled=false)
      return
    }
    for(const {t,aspect} of queue) {
      if(batchStop) break
      select(tracks.indexOf(t))
      $('aspect').selectedIndex=aspect
      settings()
      batchPrefix=(results.length+1)+'/'+queue.length+' · '+formats[aspect]+' · '
      $('dialogtitle').textContent=batchPrefix+t.filename
      const result=await new Promise(resolve=>{
        batchComplete=resolve
        exportVideo(keep).catch(e=>{
          batchComplete=null
          resolve({ok:false,message:e.message})
        })
      })
      $('close').hidden=true
      results.push({...result,name:t.filename+' · '+formats[aspect]})
    }
    dialog(batchStop?'Đã dừng xuất loạt':'Kết quả xuất loạt','<p id="countDone"></p><div class="scroller" id="reportJobs"></div><div class="actions" id="batchActions"></div>')
    const count=results.filter(x=>x.ok).length
    $('countDone').textContent='Đã xuất '+count+' / '+queue.length+' video.'+(historyWarning?' Không ghi đủ lịch sử. '+historyWarning:'')
    results.forEach(r=>line($('reportJobs'),(r.ok?'Đã lưu · ':'Chưa xuất · ')+r.name,r.message))
    if(count) {
      button($('batchActions'),'Phát hành',()=>{$('modal').close();showReleases()})
      button($('batchActions'),'Mở thư mục',()=>native.showOutput(),'primary')
    }
    return results
  } catch(e) {
    dialog('Chưa xuất loạt','<p id="batchError"></p>')
    $('batchError').textContent=e.message
  } finally {
    await rpc('endBatch').catch(()=>{})
    select(tracks.indexOf(original))
    seek(when)
    batchPrefix=''
    batchActive=false
    $('close').hidden=false
  }
}
$('batch').onclick=showBatch

// Runs inside the packaged Windows app. Use only a silent test file and a bundled scene.
async function testProjects(good) {
  const original=tr()
  const image=await new Promise(resolve=>scenes[0].toBlob(resolve,'image/png'))
  await addPicture('cover',image)
  original.title='Bài thử có dấu'
  changed()
  await openFiles([good],original)
  const next=tr()
  if(next===original || next.master || next.song!==original.song) throw Error('Version grouping failed')
  showProfile()
  $('master').checked=true
  $('applyProfile').click()
  if(original.master || !next.master) throw Error('Master selection failed')
  $('aspect').selectedIndex=1
  $('res').selectedIndex=0
  fps=30
  settings()
  changed()
  select(1)
  $('aspect').selectedIndex=2
  $('res').selectedIndex=0
  fps=30
  settings()
  changed()
  seek(.25)
  if(!await flushDraft()) throw Error('Draft failed')
  setEditing(true)
  showLyrics()
  const lines=$('lrcText')
  lines.value='[00:00.10]\n[00:00.40][00:00.60] Dòng sau'
  lines.setSelectionRange(0,0)
  $('stampLine').click()
  if(lines.value!==lrcStamp(Math.round(pos*1000))+' \n[00:00.40][00:00.60] Dòng sau')
    throw Error('Restamping a blank cue damaged the next line')
  const second=lines.value.indexOf('\n')+1
  lines.setSelectionRange(second,second)
  $('stampLine').click()
  if(!lines.value.endsWith(' [00:00.60] Dòng sau'))
    throw Error('Restamping erased a repeated cue')
  $('lrcText').value='[00:00.20] Kiểm thử có dấu\n[00:00.70]'
  $('saveLyrics').click()
  setEditing(false)
  if(design().cues.length!==2 || labelFor('caption',.3)!=='Kiểm thử có dấu' || labelFor('caption',.7)!=='')
    throw Error('LRC timing mismatch')
  applyPreset(1)
  for(const H of heightsMV.slice(1)) {
    const plain=sceneCrop(H,false), covered=sceneCrop(H,true)
    if(covered.left<0 || covered.left+covered.width>=1020-93)
      throw Error('Stock scene clipped behind portrait cover')
    for(const motion of [0,1,2,3]) {
      for(const t of [0,10]) {
        const [zoom,pan]=cameraAt(motion,t)
        const left=plain.left+plain.width*(1-1/zoom)*pan
        if(left>1020-93 || left+plain.width/zoom<1020+93)
          throw Error('Stock scene clipped in portrait motion')
      }
    }
  }
  if(parseLRC('[offset:+40]\n[00:00.2][00:00.45] Test',1)[1][0]!==490)
    throw Error('Repeated timestamp or offset failed')
  let refused=false
  try {parseLRC('[00:00.12] A\n[00:00.12] B',1)} catch(e) {refused=true}
  if(!refused) throw Error('Duplicate cue accepted')
  await addPicture('logo',image)
  design().logo=1
  design().layouts[2].title.size=65
  // Exercise the actual inspector, then carry the composition through all
  // three exports, portable archive, snapshot, backup and clean restore.
  openDesigner(true)
  designerSelect('title')
  $('designerStart').value='.100'
  $('designerEnd').value='.600'
  $('designerEnd').dispatchEvent(new Event('change'))
  if(layerById('title').start!==100||layerById('title').end!==600) throw Error('Timeline timing')
  designerSelect('artist')
  $('designerOpacity').value='75'
  $('designerOpacity').dispatchEvent(new Event('change'))
  if(layerById('artist').opacity!==75) throw Error('Layer opacity')
  designerSelect('visualizer')
  $('designerEnabled').click()
  if(layerById('visualizer').enabled) throw Error('Layer visibility')
  $('designerEnabled').click()
  designerSelect('cover')
  $('designerUp').click()
  if(composition().layers[4].id!=='cover') throw Error('Layer ordering')
  $('designerDown').click()
  if(composition().layers[3].id!=='cover') throw Error('Layer ordering reset')
  designerSelect('title')
  if(layerOpacity(layerById('title'),.099)!==0||layerOpacity(layerById('title'),.1)!==1||
     layerOpacity(layerById('title'),.6)!==0) throw Error('Preview timing')
  openDesigner(false)
  await testVideoBackground()
  changed()
  if(!await flushDraft()) throw Error('MV draft failed')
  const savedDoc=manifest()
  const recent=await rpc('recent')
  if(!recent.length || !recent[0].current) throw Error('Recovery list missing')
  await archive('save',savedDoc)
  await emptyProject()
  await restoreProject(await rpc('restore',recent[0].key))
  if(JSON.stringify(manifest())!==JSON.stringify(savedDoc)) throw Error('Recovery mismatch')
  await restoreProject(await archive('open'))
  if(JSON.stringify(manifest())!==JSON.stringify(savedDoc) || !tr().media.cover) throw Error('Archive mismatch')
  showBatch()
  const source=tr(), originalAspect=source.settings.aspect
  if($('keepBuild').checked) throw Error('Unexpected default retention')
  $('keepBuild').click()
  const report=await runBatch([source],[1,2])
  if(!report || report.length!==2 || !report.every(r=>r.ok)) throw Error('Batch failed '+JSON.stringify(report))
  if(aspectNo()!==originalAspect || source.settings.aspect!==originalAspect) throw Error('Batch mutated layout')
  const history=await rpc('history',0)
  if(history.rows.length<2 || !history.rows.slice(0,2).every(x=>x.id===source.id && x.captions===2))
    throw Error('Missing export history')
  $('modal').close()
  const expected=copyData(design()), sourceID=source.id
  tr().title='Tên mới'
  tr().notes='Ghi chú riêng'
  design().cues=[]
  changed()
  await showHistory(0,true)
  if(all('#pastExports .reopen').length!==2) throw Error('Missing saved builds')
  const saved=history.rows.find(r=>r.aspect===1)
  await openBuild(saved.key)
  if(projectTracks().length!==1 || tr().id!==sourceID || aspectNo()!==1 ||
     tr().title==='Tên mới' || tr().notes || !tr().media.cover || !tr().media.logo ||
     tr().channels.some(c=>c.rights || c.state || c.url) ||
     JSON.stringify(design())!==JSON.stringify(expected)) throw Error('History restoration failed')
  const drafts=await rpc('recent')
  if(drafts.length<2 || !drafts.some(d=>!d.current && d.count===2))
    throw Error('Previous draft missing after restoration')
  await testPlans(saved.key)
  await testAnalytics(saved.key)
  $('aspect').selectedIndex=0
  settings()
  changed()
}

initMV()
