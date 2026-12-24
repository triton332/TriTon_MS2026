// One offline plan per immutable video and publishing channel.
const plan=$('planModal')
const phases={draft:'Bản nháp',review:'Chờ duyệt',approved:'Đã duyệt',posted:'Đã đăng'}
const channelNames={youtube:'YouTube',facebook:'Facebook'}
const planFields=['title','genre','kind','description','hashtags','evidence','schedule','url','rights','disclosure']
let rel=null, relChannel='youtube', relBoard={rows:[],now:''}, relBusy=false
const relField=k=>$('rel-'+k)
const choiceField=k=>k==='rights'||k==='disclosure'
const planHome='Lịch chỉ để theo dõi. Ứng dụng không tự đăng bài.'

function releaseMessage(text,kind='') {
  $('planMessage').className=kind
  $('planMessage').textContent=text
}

function planValues() {
  const data={}
  for(const k of planFields) data[k]=choiceField(k)?relField(k).selectedIndex:relField(k).value
  return data
}
function releaseDirty() {
  if(!rel) return false
  const data=planValues()
  return planFields.some(k=>data[k]!==rel.data[k]) || relField('schedule').validity.badInput
}
function canLeavePlan() {
  if(relBusy) return false
  if(!releaseDirty()) return true
  releaseMessage('Có thay đổi chưa lưu. Chọn Lưu hoặc Hoàn tác trước khi rời hồ sơ.','warn')
  return false
}
function closePlan() {
  if(canLeavePlan()) {
    rel=null
    plan.close()
  }
}
function setPlanBusy(on) {
  relBusy=on
  plan.classList.toggle('pending',on)
  plan.setAttribute('aria-busy',String(on))
  plan.querySelectorAll('button,input,textarea,select').forEach(el=>{
    if(on && !el.disabled) {
      el.disabled=true
      el.dataset.waiting='1'
    } else if(!on && el.dataset.waiting) {
      el.disabled=false
      delete el.dataset.waiting
    }
  })
}
async function planTask(task,text='Đang đọc dữ liệu trên máy…') {
  if(relBusy) return
  setPlanBusy(true)
  releaseMessage(text)
  try {
    await task()
  } catch(e) {
    releaseMessage(e.message||String(e),'warn')
  } finally {
    setPlanBusy(false)
    if(rel) refreshActions()
  }
}

function dateVN(value,short=false) {
  if(!value) return 'Chưa đặt lịch'
  const day=value.slice(8,10)+'/'+value.slice(5,7)
  return day+(short?'':'/'+value.slice(0,4))+' · '+value.slice(11,16)
}

function renderPlanList() {
  relBoard.now=new Date(Date.now()+7*3600000).toISOString().slice(0,16)
  const channel=relChannel, q=fold($('planSearch').value.trim()), filter=$('planFilter').value
  const due=p=>p.schedule && p.state!=='posted' && p.schedule<=relBoard.now
  const rows=relBoard.rows.filter(v=>{
    const p=v[channel]
    if(!fold([p.title,v.file,v.title,v.artist].join(' ')).includes(q)) return false
    if(filter==='scheduled') return !!p.schedule
    if(filter==='due') return due(p)
    return !filter || p.state===filter
  })
  rows.sort((a,b)=>{
    const schedule=v=>(v[channel].state==='posted' && filter!=='scheduled'?'~':'')+(v[channel].schedule||'z')
    return schedule(a)===schedule(b)?b.key-a.key:schedule(a)<schedule(b)?-1:1
  })
  const list=$('planList')
  list.textContent=''
  $('planCount').textContent=rows.length+' / '+relBoard.rows.length
  for(const v of rows) {
    const p=v[channel], active=!!rel&&v.key===rel.video.key
    const el=button(list,'',()=>chooseRelease(v.key,channel),'planVideoRow')
    el.setAttribute('aria-current',String(active))
    el.dataset.key=String(v.key)
    const title=document.createElement('div'), meta=document.createElement('small')
    title.className='name'
    title.textContent=p.title||v.file
    meta.textContent=v.size.join(' × ')+' · '+v.file
    el.title=v.file+' · '+dateVN(p.schedule)
    const foot=document.createElement('div'), state=document.createElement('span'), date=document.createElement('span')
    state.textContent=phases[p.state]
    state.dataset.phase=p.state
    date.textContent=dateVN(p.schedule,true)
    if(due(p)) {
      date.className='due'
      date.textContent='Đến hạn · '+date.textContent
    }
    foot.className='planItemFoot'
    foot.append(state,date)
    el.append(title,meta,foot)
  }
  if(!rows.length) list.textContent=relBoard.rows.length?'Không có video phù hợp.':'Chưa có video.'
  $('planYoutube').setAttribute('aria-pressed',String(channel==='youtube'))
  $('planFacebook').setAttribute('aria-pressed',String(channel==='facebook'))
}

function normalizedTags(raw) {
  const seen=new Set(), result=[]
  for(const token of raw.normalize('NFC').split(/[\s,，]+/)) {
    const tag=token.replace(/^#+/,'')
    if(!tag || seen.has(tag.toLowerCase())) continue
    seen.add(tag.toLowerCase())
    result.push('#'+tag)
  }
  return result.join(' ')
}

function publicText(data) {
  return [data.title.trim(),data.description.trim(),normalizedTags(data.hashtags)].filter(Boolean).join('\n\n')
}

function suggestedTitle(v,data,channel) {
  const title=v.title.trim()||v.file.replace(/\.mp4$/i,'')
  const kind={video:'',mv:'Official Music Video',short:channel==='youtube'?'Shorts':'Reels',story:'Music Stories'}
  return [title,kind[data.kind],data.genre.trim()].filter(Boolean).join(channel==='youtube'?' | ':' · ')
}

function refreshActions() {
  if(!rel) return
  const dirty=releaseDirty(), data=planValues()
  const content=planFields.some(k=>k!=='url' && data[k]!==rel.data[k])
  const stage=rel.state
  $('planUndo').hidden=!dirty
  $('planSave').disabled=!dirty && rel.revision>0
  $('planSave').textContent=stage==='draft'?'Lưu nháp':'Lưu'
  $('planAction').textContent={draft:'Chuyển chờ duyệt',review:'Duyệt',approved:'Xác nhận đã đăng',posted:'Mở lại để sửa'}[stage]
  $('planAction').disabled=stage==='draft'?false:stage==='approved'?content:dirty
  $('planTitleLabel').textContent=(relChannel==='youtube'?'Tiêu đề YouTube':'Tiêu đề Facebook')+' · '+Array.from(data.title).length
  $('planLocalTime').textContent=data.schedule?'Giờ VN · '+dateVN(data.schedule):'Chưa đặt lịch'
  $('planText').textContent=publicText(data)
  $('planCopy').disabled=!$('planText').textContent
}
function updatePlan() {
  if(!rel) return
  refreshActions()
  if(!releaseDirty()) return releaseMessage(planHome)
  const willReset=rel.state==='posted' || (rel.state==='approved' &&
    planFields.some(k=>k!=='url' && planValues()[k]!==rel.data[k]))
  releaseMessage(willReset?'Lưu thay đổi sẽ chuyển hồ sơ này về Chờ duyệt.':'Có thay đổi chưa lưu.','warn')
}

function renderLog(info,offset=0) {
  const log=$('planLog'), controls=$('planPages')
  log.textContent=''
  controls.textContent=''
  $('planAuditTitle').textContent='Lịch sử chỉnh sửa và duyệt · '+info.revision
  for(const event of info.events) {
    const details=document.createElement('details'), label=document.createElement('summary')
    const text=document.createElement('pre'), d=event.data
    label.textContent='V'+event.revision+' · '+phases[event.state]+' · '+dateVN(event.saved)
    text.textContent=[publicText(d),d.kind+' · '+d.genre,dateVN(d.schedule),rights[d.rights],
      relField('disclosure').options[d.disclosure].textContent,d.evidence,d.url].filter(Boolean).join('\n')
    details.append(label,text)
    log.append(details)
  }
  if(!info.revision) log.textContent='Chưa lưu lần nào.'
  const page=n=>planTask(async()=>{
    const more=await rpc('releaseInfo',{key:rel.video.key,channel:relChannel,offset:n})
    renderLog(more,n)
    updatePlan()
  })
  if(offset) button(controls,'Mới hơn',()=>page(offset-10))
  if(info.more) button(controls,'Cũ hơn',()=>page(offset+10))
}

function setPlan(info,reset=true) {
  rel=info
  $('planEmpty').hidden=!!rel
  $('planScroll').hidden=$('planActions').hidden=!rel
  if(!info) return
  const v=rel.video
  relChannel=info.channel
  $('planVideo').textContent=v.file
  $('planVideo').title=v.path
  $('planInfo').textContent=[channelNames[relChannel],v.size.join(' × '),v.artist,v.version,info.revision?'V'+info.revision:''].filter(Boolean).join(' · ')
  $('planIdentity').textContent=[v.path||'Chưa kèm MP4 · Dùng Chọn lại tệp.','SHA-256 · '+v.digest,v.project,
    v.sourceId?'Mã bản thu · '+v.sourceId:'MP4 thêm từ máy'].filter(Boolean).join('\n')
  $('planState').textContent=phases[rel.state]
  $('planState').dataset.phase=rel.state
  $('planDescriptionLabel').textContent=relChannel==='youtube'?'Mô tả YouTube':'Nội dung Facebook'
  for(const k of planFields) {
    const el=relField(k)
    if(choiceField(k)) el.selectedIndex=rel.data[k]
    else el.value=rel.data[k]
  }
  renderLog(info)
  if(reset) {
    $('planScroll').scrollTop=0
    for(const k of ['planAudit','planPreview','planSource']) $(k).open=false
  }
  refreshActions()
}

async function chooseRelease(key,channel) {
  if(!canLeavePlan()) return
  return planTask(async()=>{
    const info=key?await rpc('releaseInfo',{key,channel}):null
    relChannel=channel
    setPlan(info)
    renderPlanList()
    releaseMessage(planHome)
  })
}

async function showReleases(exportId=null) {
  if(importing||busy||batchActive||projectBusy||relBusy) return
  stop()
  rel=null
  relChannel='youtube'
  $('planFilter').value=$('planSearch').value=''
  $('planList').textContent=''
  setPlan(null)
  plan.showModal()
  clearInterval(calendarTick)
  calendarTick=setInterval(()=>{if(!relBusy && plan.open) renderPlanList()},60000)
  await planTask(async()=>{
    await flushDraft()
    relBoard=await rpc('releaseBoard')
    const selected=exportId?relBoard.rows.find(v=>v.exportId===exportId):relBoard.rows[0]
    if(selected) setPlan(await rpc('releaseInfo',{key:selected.key,channel:relChannel}))
    renderPlanList()
    const current=$('planList').querySelector('[aria-current=true]')
    if(current) current.scrollIntoView({block:'nearest'})
    if(exportId&&!selected) releaseMessage('Chưa liên kết được lượt xuất này. Hãy dùng Thêm MP4.','warn')
    else releaseMessage(planHome)
  })
}

function saveRelease(action) {
  if(!rel || relBusy) return
  if(!relField('schedule').validity.valid) {
    releaseMessage('Nhập đủ ngày và giờ theo giờ Việt Nam hoặc xóa lịch.','warn')
    return
  }
  const data=planValues(), key=rel.video.key, previous=rel.state
  return planTask(async()=>{
    const info=await archive('releaseSave',{key,channel:relChannel,action,data,revision:rel.revision})
    setPlan(info,false)
    relBoard=await rpc('releaseBoard')
    renderPlanList()
    const changed=previous!==info.state
    const label={draft:'Đã lưu bản nháp.',review:'Đã chuyển sang Chờ duyệt.',
      approved:'Đã duyệt đúng tệp MP4.',posted:'Đã ghi nhận liên kết bài đăng.'}
    const saved=changed?label[info.state]:'Đã lưu trên máy.'
    releaseMessage(saved+(data.disclosure===1&&info.state!=='posted'?' Nhớ khai báo AI khi đăng.':''),'ok')
  },action==='approve'||action==='post'?'Đang đối chiếu tệp MP4…':'Đang lưu…')
}

function pickRelease(relink=false) {
  if(!canLeavePlan() || (relink && !rel)) return
  return planTask(async()=>{
    const key=await archive(relink?'releaseRelink':'releaseAdd',relink?{key:rel.video.key}:null)
    if(!key) return releaseMessage(planHome)
    relBoard=await rpc('releaseBoard')
    setPlan(await rpc('releaseInfo',{key,channel:relChannel}))
    $('planFilter').value=$('planSearch').value=''
    renderPlanList()
    $('planList').querySelector('[aria-current=true]').scrollIntoView({block:'nearest'})
    releaseMessage(relink?'Đã đối chiếu đúng tệp gốc.':'Đã mở video trong lịch phát hành.','ok')
  },'Đang kiểm tra video trên máy…')
}

function planChannel(channel) {
  if(channel!==relChannel) return chooseRelease(rel?rel.video.key:null,channel)
}
$('releases').onclick=()=>showReleases()
$('planYoutube').onclick=()=>planChannel('youtube')
$('planFacebook').onclick=()=>planChannel('facebook')
$('planFilter').onchange=renderPlanList
$('planSearch').oninput=renderPlanList
$('planImport').onclick=()=>pickRelease()
$('planLink').onclick=()=>pickRelease(true)
$('planFields').oninput=$('planFields').onchange=updatePlan
$('planUndo').onclick=()=>{setPlan(rel,false);releaseMessage(planHome)}
$('planSave').onclick=()=>saveRelease('save')
$('planAction').onclick=()=>saveRelease({draft:'review',review:'approve',approved:'post',posted:'draft'}[rel.state])
$('planClose').onclick=closePlan
plan.oncancel=e=>{e.preventDefault();closePlan()}
$('planSuggest').onclick=()=>{
  const title=suggestedTitle(rel.video,planValues(),relChannel)
  if(title.length>250) return releaseMessage('Tiêu đề gợi ý vượt 250 ký tự. Hãy rút gọn tên bài hoặc thể loại.','warn')
  relField('title').value=title
  updatePlan()
}
$('planCopy').onclick=()=>planTask(async()=>{
  await rpc('releaseCopy',publicText(planValues()))
  releaseMessage('Đã sao chép tiêu đề, nội dung và hashtag.','ok')
})
let calendarTick=null
plan.addEventListener('close',()=>clearInterval(calendarTick))
plan.onkeydown=e=>{
  if(e.ctrlKey&&e.code==='KeyS') {
    e.preventDefault()
    if(rel && !relBusy) saveRelease('save')
  }
}

// Exercised by --self-test on the two portrait MP4s in a disposable profile.
async function testPlans(exportKey) {
  await showReleases(exportKey)
  if(!rel || rel.video.exportId!==exportKey || rel.state!=='draft' || relBoard.rows.length!==2)
    throw Error('Export was not registered for publication')
  const key=rel.video.key
  relField('genre').value='Ballad / Soft Pop'
  relField('kind').value='mv'
  $('planSuggest').click()
  relField('description').value='Nội dung kiểm thử'
  relField('evidence').value='Thử cục bộ'
  relField('hashtags').value='Thử, #thử #Video'
  relField('schedule').value='2030-11-09T19:30'
  updatePlan()
  if(!releaseDirty() || !relField('title').value.endsWith(' | Official Music Video | Ballad / Soft Pop') ||
     !$('planLocalTime').textContent.includes('09/11/2030 · 19:30') ||
     publicText(planValues()).includes('Thử cục bộ')) throw Error('Release editor did not isolate public copy')
  await planChannel('facebook')
  if(relChannel!=='youtube') throw Error('Channel switch lost unsaved changes')
  await saveRelease('review')
  await saveRelease('approve')
  if(rel.state!=='review' || !$('planMessage').textContent.includes('quyền'))
    throw Error('Unconfirmed rights accepted for publication')
  relField('rights').selectedIndex=1
  relField('disclosure').selectedIndex=1
  updatePlan()
  await saveRelease('save')
  await saveRelease('approve')
  if(rel.state!=='approved' || rel.data.hashtags!=='#Thử #Video')
    throw Error('Approval failed: '+$('planMessage').textContent)
  await planChannel('facebook')
  if(rel.revision || rel.data.schedule || rel.data.rights || rel.data.description)
    throw Error('Decision leaked to another platform')
  relField('description').value='Bản Facebook'
  relField('schedule').value='2030-11-10T08:00'
  await saveRelease('save')
  await planChannel('youtube')
  relField('description').value='Bản chỉnh sửa'
  await saveRelease('save')
  if(rel.state!=='review' || rel.events[1].state!=='approved' || rel.revision!==4)
    throw Error('The amended copy inherited approval')
  closePlan()
  await showReleases(exportKey)
  if(!rel || rel.video.key!==key || rel.revision!==4 ||
     relBoard.rows.some(v=>v.key!==key && (v.youtube.revision || v.facebook.revision)))
    throw Error('Incorrect publication record after reopening')
  closePlan()
}
