// Canvas uses a 1440-unit layout in all formats. Persist layer centres as
// thousandths of the frame so the same layout scales to any output resolution.
const formats=['16:9','4:5','9:16']
const heightsMV=[810,1800,2560]
const inks=['#fffbe9','#ffffff','#c1f57c','#ffcf88','#e8c0ff','#92f6ff']
const presets=[
  {name:'Nguyên bản',theme:0,mode:0,tint:0,motion:0,logo:0,font:0,ink:0,amp:65},
  {name:'Ballad',theme:1,mode:0,tint:0,motion:1,logo:2,font:0,ink:0,amp:48},
  {name:'Acoustic',theme:0,mode:0,tint:1,motion:2,logo:0,font:1,ink:1,amp:55},
  {name:'City Pop',theme:2,mode:1,tint:3,motion:3,logo:1,font:2,ink:3,amp:62},
  {name:'EDM',theme:1,mode:1,tint:2,motion:3,logo:2,font:2,ink:5,amp:82}
]
let editing=false, selectedLayer='title', dragType=null, historyWarning=''
const copyData=value=>JSON.parse(JSON.stringify(value))
const aspectNo=()=>document.getElementById('aspect').selectedIndex
function defaultDesign(preset=0) {
  const p=presets[preset]
  const layouts=heightsMV.map((H,n)=>{
    function centre(y) {return Math.round(1000*((H-810)/2+y)/H)}
    const big=n!==0 && preset!==0
    return {
      title:{x:500,y:centre(447),size:big?102:84,font:p.font,ink:p.ink},
      artist:{x:500,y:centre(358),size:big?30:19,font:2,ink:0},
      caption:{x:500,y:[914,823,806][n],size:n?55:37,font:2,ink:1}
    }
  })
  return {preset,motion:p.motion,logo:p.logo,cues:[],layouts}
}
function design() {
  if(!tr().design) tr().design=defaultDesign()
  return tr().design
}
function layout() {return design().layouts[aspectNo()]}
function fontFor(style) {
  return (style.font===2?'700 ':'400 ')+style.size+'px '+(style.font===0?'StudioSerif':'Inter')
}

function pose(style,text,H) {
  const g=$('visual').getContext('2d')
  g.save()
  g.font=fontFor(style)
  const width=Math.min(1330,Math.max(80,g.measureText(text).width))
  g.restore()
  const height=style.size*1.4
  const x=lim(style.x*1.44,42+width/2,1398-width/2)
  const y=lim(style.y*H/1000,18+height/2,H-18-height/2)
  return {x,y,width,height}
}
function labelFor(key,time) {
  if(key==='artist') {
    const name=tr().artist===undefined?'TriTon Studio':tr().artist
    return typeRow('artist')?name:Array.from(name.toUpperCase()).join(' ')
  }
  if(key==='title') return tr().title===undefined?tr().n:tr().title
  const cues=design().cues
  let left=0,right=cues.length
  while(left<right) {
    const mid=(left+right)>>1
    if(cues[mid][0]<=time*1000) left=mid+1
    else right=mid
  }
  return left ? cues[left-1][1] : ''
}
function paintWords(a,key,text,H,scale,outline=false,time=null) {
  if(!text && !outline) return
  const placeholder=!text
  if(placeholder && key==='caption' && design().cues.length) return
  if(!text) text={title:'Tên bài hát',artist:'Nghệ sĩ',caption:'Vị trí phụ đề'}[key]
  const style=layout()[key], advanced=typeRow(key)
  if(advanced){
    const box=paintAdvancedWords(a,style,advanced,text,H,scale,time===null||placeholder?[0,0,1,1,1]:typeAt(key,time,advanced))
    if(outline){a.save();a.strokeStyle='#c1f57c';a.lineWidth=2.5;a.setLineDash([10,6]);a.strokeRect(box.x-box.width/2-10,box.y-box.height/2,box.width+20,box.height);a.restore()}
    return box
  }
  const box=pose(style,text,H)
  a.save()
  a.font=fontFor(style)
  a.textAlign='center'
  a.textBaseline='middle'
  a.fillStyle=inks[style.ink]
  a.shadowColor='#010817ed'
  a.shadowBlur=Math.max(6,style.size*.22)*scale
  a.shadowOffsetY=2*scale
  if(placeholder) a.globalAlpha=.65
  if(key==='caption') {
    a.lineWidth=Math.max(2,style.size*.07)
    a.lineJoin='round'
    a.strokeStyle='#020814a8'
    a.strokeText(text,box.x,box.y,1330)
  }
  a.fillText(text,box.x,box.y,1330)
  a.restore()
  if(outline) {
    a.save()
    a.strokeStyle='#c1f57c'
    a.lineWidth=2.5
    a.setLineDash([10,6])
    a.strokeRect(box.x-box.width/2-10,box.y-box.height/2,box.width+20,box.height)
    a.restore()
  }
  return box
}

function cameraAt(kind,t) {
  const phase=(1-Math.cos(Math.PI*t/10))/2
  return [[1,.5],[1+.08*phase,.5],[1.08-.08*phase,.5],[1.10,phase]][kind]
}

// The stock scene is 1440 × 810. Keep the disc at x=1020 visible
// during portrait pans. With a cover, use the unobstructed left hillside.
function sceneCrop(H,hasCover) {
  const width=810*1440/H
  const left=hasCover?1440*.40-width/2:1020-width*.60
  return {left,width}
}

let backgroundAlphaPreview=1
function paintBase(canvas,time,output=false) {
  const k=aspectNo(), H=heightsMV[k], scale=canvas.width/1440
  const a=canvas.getContext('2d'), m=tr().media||{}
  if(design().sequence && !output){paintSequence(canvas,time);return}
  if(!output){bgWanted=null;$('bgState').hidden=true}
  const base=m.background?m.background.img:output?landscape(theme,Math.max(canvas.width,k?2560:0)):scenes[theme]
  const [zoom,crop,cropY]=output?[1,.5,.5]:animatedCamera(time)
  a.setTransform(scale,0,0,scale,0,0)
  a.clearRect(0,0,1440,H)
  a.fillStyle='#101114'
  a.fillRect(0,0,1440,H)
  a.save()
  a.translate(-(zoom-1)*1440*crop,-(zoom-1)*H*cropY)
  a.scale(zoom,zoom)
  if(k && !m.background && design().preset) {
    const cropBox=sceneCrop(H,!!m.cover), ratio=base.width/1440
    a.drawImage(base,cropBox.left*ratio,0,cropBox.width*ratio,base.height,0,0,1440,H)
  } else {
    coverImage(a,base,0,0,1440,H)
  }
  const shade=a.createLinearGradient(0,0,0,H)
  shade.addColorStop(0,'#07101c16')
  shade.addColorStop(.51,m.background?'#05101c86':'#05101c35')
  shade.addColorStop(.78,m.background?'#05101c99':'#05101c18')
  shade.addColorStop(1,'#05101c25')
  a.fillStyle=shade
  a.fillRect(0,0,1440,H)
  a.restore()
  if(!output) {
    backgroundAlphaPreview=design().composition?layerOpacity(layerById('background'),time):1
    if(backgroundAlphaPreview<1) {
      a.fillStyle='#101114'; a.globalAlpha=1-backgroundAlphaPreview;
      a.fillRect(0,0,1440,H); a.globalAlpha=1
    }
  }
}
function drawLogo(a,time) {
  const logo=tr().media && tr().media.logo
  if(!logo) return
  const img=logo.img, f=Math.min(210/img.width,96/img.height)
  const phase=(1-Math.cos(time*Math.PI/3))/2
  a.save()
  if(design().logo===2) a.globalAlpha*=1-.45*phase
  a.drawImage(img,1376-img.width*f,52+(design().logo===1?17*phase:0),img.width*f,img.height*f)
  a.restore()
}
function drawCover(a,H) {
  const m=tr().media||{}
  if(m.cover) {
    const side=H>810?Math.min((H-810)/2+110,580):232
    const top=(H-810)/2+290-side
    a.save()
    a.beginPath()
    a.roundRect(720-side/2,top,side,side,16)
    a.clip()
    coverImage(a,m.cover.img,720-side/2,top,side,side)
    a.restore()
  }
}
function drawType(a,H,scale,preview) {
  drawCover(a,H)
  for(const key of ['artist','title']) {
    paintWords(a,key,labelFor(key,0),H,scale,preview&&editing&&key===selectedLayer)
  }
}
function showLayers(a) {
  const H=heightsMV[aspectNo()]
  drawLogo(a,pos)
  drawType(a,H,1,true)
  paintWords(a,'caption',labelFor('caption',pos),H,1,editing&&selectedLayer==='caption')
}
function movieConfig(cfg) {
  const d=design(), H=heightsMV[cfg.aspect], scale=dimensions(cfg)[0]/1440
  const cap=layout().caption
  const y=pose(cap,'',H).y,extra=typeRow('caption')?typeRow('caption').shadow*2+typeRow('caption').stroke+12:0
  cfg.mv={
    motion:d.motion,logo:d.logo,hasLogo:!!tr().media.logo,
    top:Math.max(0,Math.floor((y-1.25*cap.size-8-extra)*scale)),
    cues:d.cues.map(c=>[c[0],!!c[1]])
  }
  if(d.composition) cfg.mv.composition=copyData(d.composition)
  if(d.sequence) cfg.mv.sequence=copyData(d.sequence)
  if(d.animation) cfg.mv.animation=copyData(d.animation)
  if(d.visualizer) cfg.mv.visualizer=copyData(d.visualizer)
  if(d.typography){
    cfg.mv.typography=copyData(d.typography)
    cfg.mv.textAnchors=Object.fromEntries(Object.keys(d.typography.layers).map(k=>[k,[layout()[k].x,layout()[k].y]]))
  }
  cfg.record={id:tr().id,song:tr().song,audio:tr().audio,source:tr().filename,
    version:tr().label,project:projectName,preset:presets[d.preset].name,
    artist:tr().artist===undefined?'TriTon Studio':tr().artist}
}

// Rasterize text in the same Qt font environment used for preview. Only one
// small transparent strip is sent per distinct timed event, never per frame.
async function sendLayers(cfg) {
  const [w,h]=dimensions(cfg), H=heightsMV[cfg.aspect], scale=w/1440
  const layer=document.createElement('canvas')
  layer.width=w
  layer.height=h
  const a=layer.getContext('2d')
  a.scale(scale,scale)
  async function push(name) {
    if(cancelled) throw Error('Đã hủy.')
    const raw=layer.toDataURL('image/png').split(',')[1]
    if(!raw || !await call('addLayer',name,raw)) throw Error(cancelled?'Đã hủy.':'Không thể lưu lớp hình tạm. Kiểm tra dung lượng trống.')
  }
  if(cfg.mv.composition) {
    for(const key of ['cover','artist','title']) {
      a.clearRect(0,0,1440,H)
      if(key==='cover') drawCover(a,H)
      else paintWords(a,key,labelFor(key,0),H,scale)
      await push(key+'.png')
    }
  } else {
    drawType(a,H,scale,false)
    await push('type.png')
  }
  if(cfg.mv.hasLogo) {
    a.clearRect(0,0,1440,H)
    drawLogo(a,0)
    await push('logo.png')
  }
  const cap=layout().caption
  const end=Math.ceil((pose(cap,'',H).y+cap.size*1.25+8+(typeRow('caption')?typeRow('caption').shadow*2+typeRow('caption').stroke+12:0))*scale)
  layer.height=Math.min(h,end)-cfg.mv.top
  const cues=design().cues
  for(let i=0;i<cues.length;i++) {
    if(!cues[i][1]) continue
    a.setTransform(1,0,0,1,0,0)
    a.clearRect(0,0,w,layer.height)
    a.setTransform(scale,0,0,scale,0,-cfg.mv.top)
    paintWords(a,'caption',cues[i][1],H,scale)
    await push('cue-'+i+'.png')
    updateProgress(Math.round((i+1)*100/cues.length),'Đang chuẩn bị phụ đề')
  }
  layer.width=0
}

function lrcStamp(ms) {
  const pad=n=>String(n).padStart(2,'0')
  return '['+pad(Math.floor(ms/60000))+':'+pad(Math.floor(ms/1000)%60)+'.'+String(ms%1000).padStart(3,'0')+']'
}
function parseLRC(raw,seconds) {
  const input=raw.replace(/^\uFEFF/,'').replace(/\r\n?/g,'\n')
  if(!input.trim()) return []
  const offset=input.match(/^\s*\[offset:\s*([+-]?\d+)\s*\]\s*$/im)
  const correction=offset?Number(offset[1]):0
  const result=new Map()
  for(const [i,row] of input.split('\n').entries()) {
    let line=row.trim()
    if(!line || /^\[(ar|al|ti|au|length|by|re|ve|tool|id|language):.*\]$/i.test(line) || /^\[offset:\s*[+-]?\d+\s*\]$/i.test(line)) continue
    const times=[]
    let hit
    while((hit=line.match(/^\[(\d{1,3}):([0-5]\d)(?:[.:](\d{1,3}))?\]/))) {
      times.push(Number(hit[1])*60000+Number(hit[2])*1000+Number((hit[3]||'').padEnd(3,'0')))
      line=line.slice(hit[0].length).trim()
    }
    if(!times.length) throw Error('Dòng '+(i+1)+' thiếu mốc hoặc sai định dạng [mm:ss.xx].')
    if(line.length>300) throw Error('Dòng '+(i+1)+' dài quá 300 ký tự.')
    for(const t of times) {
      const time=Math.max(0,t+correction)
      if(time>Math.round(seconds*1000)) throw Error('Mốc ở dòng '+(i+1)+' vượt thời lượng bản thu.')
      if(result.has(time)) throw Error('Hai dòng cùng mốc '+lrcStamp(time)+'. Hãy sửa mốc bị trùng.')
      result.set(time,line)
    }
  }
  if(!result.size || result.size>1000) throw Error('Mỗi bản thu cần từ 1 đến 1.000 mốc.')
  return [...result.entries()].sort((a,b)=>a[0]-b[0])
}

function applyPreset(index) {
  const p=presets[index], old=design()
  const d=defaultDesign(index)
  d.cues=old.cues
  if(old.composition) d.composition=copyData(old.composition)
  if(old.sequence) d.sequence=copyData(old.sequence)
  if(old.animation) d.animation=copyData(old.animation)
  if(old.visualizer) d.visualizer=copyData(old.visualizer)
  if(old.typography) d.typography=copyData(old.typography)
  tr().design=d
  setTheme(p.theme)
  mode=p.mode
  tint=p.tint
  $('amp').value=p.amp
  list()
  settings()
  changed()
  if(tr().media&&tr().media.background) note('Đã giữ nền riêng. Gỡ ảnh nền để dùng phong cảnh của mẫu.')
}
function repaintMV() {
  poster()
  visual()
  changed()
}
function setLayerPosition(x,y) {
  const style=layout()[selectedLayer]
  style.x=Math.round(lim(x,0,1000))
  style.y=Math.round(lim(y,0,1000))
  const H=heightsMV[aspectNo()]
  const box=pose(style,labelFor(selectedLayer,pos)||'Vị trí phụ đề',H)
  style.x=Math.round(box.x/1.44)
  style.y=Math.round(1000*box.y/H)
  visual()
}
function stageBounds() {
  const box=$('stage').getBoundingClientRect()
  const scale=Math.min(box.width/1440, box.height/heightsMV[aspectNo()])
  const width=1440*scale, height=heightsMV[aspectNo()]*scale
  return {width,height,left:box.left+(box.width-width)/2,top:box.top+(box.height-height)/2}
}
function beginType(e) {
  if(!editing || busy || importing || e.button!==0) return
  if(typeof designerOpen!=='undefined' && designerOpen && !textLayer(designerSelected)) return
  const b=stageBounds(), H=heightsMV[aspectNo()]
  const x=(e.clientX-b.left)*1440/b.width,y=(e.clientY-b.top)*H/b.height
  for(const key of [selectedLayer,...['artist','title','caption'].filter(k=>k!==selectedLayer)]) {
    if(design().composition&&!layerOpacity(layerById(key),pos)) continue
    const text=labelFor(key,pos)
    if(!text && (key!==selectedLayer || (key==='caption' && design().cues.length))) continue
    const advanced=typeRow(key),rect=advanced?advancedBox($('visual').getContext('2d'),layout()[key],advancedText(text||'Vị trí phụ đề',advanced),H,advanced):pose(layout()[key],text||'Vị trí phụ đề',H)
    if(Math.abs(x-rect.x)<=rect.width/2+14 && Math.abs(y-rect.y)<=rect.height/2+14) {
      selectedLayer=key
      if(typeof designerOpen!=='undefined' && designerOpen) designerSelected=key
      dragType={dx:x-rect.x,dy:y-rect.y,id:e.pointerId,x:e.clientX,y:e.clientY,moved:false}
      $('stage').setPointerCapture(e.pointerId)
      syncMV()
      visual()
      e.preventDefault()
      break
    }
  }
}
function moveType(e) {
  if(!dragType || dragType.id!==e.pointerId) return
  if(!dragType.moved && e.clientX===dragType.x && e.clientY===dragType.y) return
  dragType.moved=true
  const b=stageBounds(), H=heightsMV[aspectNo()]
  setLayerPosition(((e.clientX-b.left)*1440/b.width-dragType.dx)/1.44,
    ((e.clientY-b.top)*H/b.height-dragType.dy)*1000/H)
}
function endType(e) {
  if(!dragType || dragType.id!==e.pointerId) return
  // A quick drag may have no intermediate pointermove events.
  if(e.type==='pointerup') moveType(e)
  const moved=dragType.moved
  dragType=null
  if(moved) {changed(); if(typeof syncDesigner==='function') syncDesigner()}
}

function showLyrics() {
  if(!tr().buffer || busy || importing) return
  stop()
  dialog('Lời & phụ đề',
    '<p class="sub">Dán lời hoặc nhập tệp UTF-8. Mỗi dòng có dạng [00:12.50] Nội dung. Mốc không có chữ sẽ ẩn dòng trước.</p>'+
    '<textarea spellcheck="false" id="lrcText" aria-label="Nội dung LRC" placeholder="[00:00.00] Dòng thứ nhất&#10;[00:04.50] Dòng tiếp theo"></textarea>'+
    '<input type="file" hidden accept=".txt,.lrc" id="lrcFile">'+
    '<div class="actions"><button class="outline" id="loadLyrics">Nhập LRC / TXT</button><button class="outline" id="distribute">Chia đều thời gian</button><button class="outline" id="stampLine">Gắn mốc tại '+clock(pos)+'</button></div>'+
    '<div id="lrcError" class="warning" role="status"></div>'+
    '<div class="actions lined"><button class="remove" id="clearLyrics">Xóa nội dung</button><button class="primary" id="saveLyrics">Áp dụng phụ đề</button></div>')
  const box=$('lrcText'), msg=$('lrcError')
  box.value=design().cues.map(c=>lrcStamp(c[0])+' '+c[1]).join('\n')
  $('loadLyrics').onclick=()=>$('lrcFile').click()
  $('lrcFile').onchange=async e=>{
    const f=e.target.files[0]
    if(!f) return
    try {
      if(f.size>1024*1024) throw Error('Tệp lời quá 1 MB.')
      box.value=new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer())
      msg.textContent='Kiểm tra mốc rồi bấm Áp dụng. Nếu là TXT chưa có mốc, dùng Chia đều thời gian.'
    } catch (err) {msg.textContent='Không đọc được tệp UTF-8. '+err.message}
    e.target.value=''
  }
  $('stampLine').onclick=()=>{
    const index=box.value.slice(0,box.selectionStart).lastIndexOf('\n')+1
    // Change only the first stamp on this line. Whitespace must not
    // consume a newline after a blank cue or another occurrence's stamp.
    const len=(box.value.slice(index).match(/^[ \t]*(?:\[\d+:\d+(?:[.:]\d+)?\][ \t]*)?/)||[''])[0].length
    box.setRangeText(lrcStamp(Math.round(pos*1000))+' ',index,index+len,'end')
    box.focus()
  }
  $('distribute').onclick=()=>{
    const lines=box.value.split(/\r?\n/).map(x=>x.trim()).filter(Boolean)
    if(!lines.length || lines.some(x=>x.startsWith('['))) {
      msg.textContent='Chia đều dành cho lời văn bản chưa có mốc. Giữ nguyên mốc LRC đã nhập.'
      return
    }
    box.value=lines.map((line,i)=>lrcStamp(Math.floor(i*dur()*1000/lines.length))+' '+line).join('\n')
    msg.textContent='Các mốc này chỉ là ước tính. Hãy nghe lại và sửa mốc trước khi xuất.'
  }
  $('clearLyrics').onclick=()=>{box.value='';msg.textContent='Bấm Áp dụng để gỡ phụ đề.'}
  $('saveLyrics').onclick=()=>{
    try {
      const cues=parseLRC(box.value,dur())
      design().cues=cues
      $('modal').close()
      selectedLayer='caption'
      syncMV()
      repaintMV()
    } catch(e) {msg.textContent=e.message}
  }
}

function keepControl() {
  return '<label class="keepOption"><input type="checkbox" id="keepBuild">'+
    '<span><b>Giữ bản dựng trên máy</b><small>Giữ nguồn, ảnh, lời và thiết kế để mở lại từ Lịch sử.</small></span></label>'
}

function keepBuild() {
  const t=tr(), media=t.media
  return {artist:t.artist===undefined?'TriTon Studio':t.artist,design:copyData(design()),
    background:media.background?media.background.ref:null,
    cover:media.cover?media.cover.ref:null,logo:media.logo?media.logo.ref:null}
}

async function openBuild(key) {
  return withProgress('Mở bản sao từ lịch sử',async()=>{
    await beforeSwitch()
    const packet=await archive('snapshot',key)
    await restoreProject(packet)
    if(lastDraftOK) note('Đã mở bản sao riêng. Quyền và trạng thái duyệt được đặt lại.')
  })
}

async function showHistory(offset=0,keptOnly=false) {
  stop()
  dialog('Lịch sử xuất trên máy',
    '<p class="sub">Mở bản sao sẽ lưu nháp dự án hiện tại và tạo dự án riêng với một bản thu. Cần xác nhận lại quyền và duyệt trước khi đăng.</p>'+
    '<label class="onlyKept"><input type="checkbox" id="keptFilter">Chỉ hiện bản dựng đã giữ</label>'+
    '<div class="scroller" id="pastExports"></div><div class="actions" id="historyPages"></div>')
  const container=$('pastExports'), actions=$('historyPages')
  try {
    $('keptFilter').checked=keptOnly
    $('keptFilter').onchange=()=>showHistory(0,!keptOnly)
    const page=await rpc(keptOnly?'keptHistory':'history',offset)
    if(!page.rows.length && offset>0) return showHistory(offset-20,keptOnly)
    for(const r of page.rows) {
      const row=line(container,r.file,new Date(r.created).toLocaleString('vi-VN')+' · '+r.project+' · '+r.version+
        ' · '+r.size.join(' × ')+' · '+r.fps+' fps')
      const details=document.createElement('details')
      const summary=document.createElement('summary')
      summary.textContent='Chi tiết'
      const text=document.createElement('div')
      text.className='sub status'
      text.textContent=(r.path||'Chưa kèm MP4')+'\nNguồn · '+r.source+'\nMã bài · '+r.song+'\nMã bản thu · '+r.id+
        '\nSHA-256 · '+r.audio+'\nMẫu · '+r.preset+' · '+formats[r.aspect]+' · '+r.bitrate+' Mbps · '+r.captions+' mốc'
      if(r.render)text.textContent+='\nRender · '+r.render.encoder+' · '+r.render.rate_mbps+' Mbps target · '+r.render.elapsed_s+'s · '+r.render.render_fps+' fps dựng · A/V Δ '+r.render.av_delta_ms+' ms'
      details.append(summary,text)
      row.firstChild.append(details)
      button(details,'Phát hành',()=>{
        $('modal').close()
        showReleases(r.key)
      },'outline')
      if(r.kept) {
        button(row,'Mở bản sao',()=>openBuild(r.key),'outline reopen')
        const remove=button(details,'Bỏ bản dựng…',async()=>{
          remove.disabled=true
          try {
            if(await rpc('forgetSnapshot',r.key)) await showHistory(offset,keptOnly)
          } catch(e) {text.textContent=e.message}
          finally {remove.disabled=false}
        },'remove')
      }
    }
    if(!page.rows.length) container.textContent=keptOnly?
      'Chưa giữ bản dựng nào. Chọn “Giữ bản dựng trên máy” khi xuất video.':'Chưa có video đã xuất.'
    if(offset>0) button(actions,'Trang trước',()=>showHistory(offset-20,keptOnly))
    if(page.more) button(actions,'Trang tiếp',()=>showHistory(offset+20,keptOnly))
  } catch(e) {container.textContent='Không đọc được lịch sử. '+e.message}
}

function syncMV() {
  if(!$('mvPane')) return
  const d=design(), style=layout()[selectedLayer]
  $('layer').selectedIndex=['title','artist','caption'].indexOf(selectedLayer)
  $('font').selectedIndex=typeRow(selectedLayer)?.font??style.font
  $('font').disabled=!!typeRow(selectedLayer)
  for(const b of all('#ink button'))b.disabled=!!typeRow(selectedLayer)
  $('typeStudio').textContent=typeRow(selectedLayer)?'Typography · Đang áp dụng':'Typography & Animation'
  $('typeSize').value=style.size
  $('typeSize').style.setProperty('--fill', (style.size-14)*100/126+'%')
  $('sizeNumber').textContent=String(style.size)
  const hasKeys=!!(d.animation&&d.animation.camera.length)
  $('bgMotion').options[4].hidden=!hasKeys
  $('bgMotion').selectedIndex=hasKeys?4:d.motion
  $('bgMotion').disabled=hasKeys
  $('markMotion').selectedIndex=d.logo
  $('markMotion').disabled=!(tr().media&&tr().media.logo)
  $('markMotion').title=$('markMotion').disabled?'Thêm logo ở mục Ảnh & logo':''
  $('editLyrics').disabled=!tr().buffer || importing
  $('editLyrics').textContent='Lời & phụ đề'+(d.cues.length?' · '+d.cues.length+' mốc':'')
  setGroup('ink',style.ink)
  setGroup('looks',d.preset)
  if(typeof syncDesigner==='function') syncDesigner()
}
function setEditing(value) {
  editing=value
  $('params').hidden=value
  $('mvPane').hidden=!value
  $('stage').classList.toggle('editing',value)
  $('editMV').setAttribute('aria-pressed',String(value))
  syncMV()
  visual()
}
function initMV() {
  for(const [i,p] of presets.entries()) {
    const b=button($('looks'),p.name,()=>applyPreset(i),'look')
    b.style.setProperty('--preview','url("'+thumbs[p.theme]+'")')
    b.style.setProperty('--lookInk',inks[p.ink])
  }
  for(const [i,color] of inks.entries()) {
    const b=button($('ink'),'',()=>{layout()[selectedLayer].ink=i;repaintMV()},'swatch')
    b.setAttribute('aria-label',['Kem','Trắng','Lục','Vàng','Tím','Lam'][i])
    b.style.setProperty('--color',color)
  }
  $('editMV').onclick=()=>setEditing(!editing)
  $('exitMV').onclick=()=>setEditing(false)
  $('layer').onchange=()=>{
    selectedLayer=['title','artist','caption'][$('layer').selectedIndex]
    syncMV()
    visual()
  }
  $('typeSize').oninput=()=>{layout()[selectedLayer].size=Number($('typeSize').value);repaintMV()}
  $('font').onchange=()=>{layout()[selectedLayer].font=$('font').selectedIndex;repaintMV()}
  $('resetType').onclick=()=>{
    layout()[selectedLayer]=defaultDesign(design().preset).layouts[aspectNo()][selectedLayer]
    repaintMV()
  }
  $('bgMotion').onchange=()=>{design().motion=$('bgMotion').selectedIndex;repaintMV()}
  $('markMotion').onchange=()=>{design().logo=$('markMotion').selectedIndex;repaintMV()}
  $('editLyrics').onclick=showLyrics
  $('history').onclick=()=>showHistory()
  $('stage').onpointerdown=beginType
  $('stage').onpointermove=moveType
  $('stage').onpointerup=$('stage').onpointercancel=$('stage').onlostpointercapture=endType
  syncMV()
}
