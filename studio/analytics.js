// View counts and growth targets are local observations, never fetched from a platform.
const statsDialog=$('statsModal')
const statFormats={mv:'MV',short:'Video ngắn',story:'Music Stories',video:'Video'}
const statAges={'48h':'48 giờ','7d':'7 ngày','28d':'28 ngày'}
const statHome='Nhập thủ công trên máy. Dấu — là chưa có số liệu. Xuất Excel gồm mọi kênh, định dạng và mốc.'
let statsData=null, statsBusy=false, statEdit=null, statsOnlyDue=false, rankMode='posts'
const statText=n=>n==null?'—':n.toLocaleString('vi-VN',{maximumFractionDigits:1})
const statFilters=()=>statsData?{kind:statsData.kind,window:statsData.window,channel:statsData.channel}:{}
const statDate=s=>s.slice(8,10)+'/'+s.slice(5,7)+'/'+s.slice(0,4)
function statNode(container,tag,value='',cls='') {
  const el=document.createElement(tag)
  el.textContent=value
  el.className=cls
  container.append(el)
  return el
}
function statNotice(value=statHome,category='') {
  $('statsMessage').textContent=value
  $('statsMessage').className=category
}
function statsDirty() {
  return !!statEdit && all('#statInputs input').some(el=>el.validity.badInput || el.value!==el.defaultValue)
}
function canLeaveStats() {
  if(statsBusy) return false
  if(!statsDirty()) return true
  statNotice('Có thay đổi chưa lưu. Chọn Lưu số liệu hoặc Hoàn tác trước khi chuyển.','warn')
  return false
}
function closeStats() {
  if(!canLeaveStats()) return
  statEdit=null
  statsDialog.close()
}
async function statTask(task) {
  if(statsBusy) return
  statsBusy=true
  statsDialog.setAttribute('aria-busy','true')
  const active=all('#statsModal button:enabled,#statsModal input:enabled,#statsModal select:enabled')
  active.forEach(el=>el.disabled=true)
  statNotice('Đang xử lý trên máy…')
  try {
    await task()
  } catch(e) {
    statNotice(e.message||String(e),'warn')
  } finally {
    statsBusy=false
    statsDialog.setAttribute('aria-busy','false')
    active.forEach(el=>el.disabled=false)
    $('statsKind').disabled=$('statsExcel').disabled=!statsData
    if(statsData) $('statsKind').value=statsData.kind
    $('statDue').setAttribute('aria-pressed',String(statsOnlyDue))
  }
}
function loadStats(filters={},reset=true) {
  if(!canLeaveStats()) {
    if(statsData) $('statsKind').value=statsData.kind
    return
  }
  return statTask(async()=>{
    await flushDraft()
    const data=await archive('stats',{filters})
    if(reset) statsOnlyDue=false
    showStats(data)
    statNotice()
  })
}
function openStats() {
  if(busy||batchActive||importing||projectBusy||statsBusy||statsDialog.open) return
  stop()
  statsData=statEdit=null
  rankMode='posts'
  $('statsViewport').hidden=true
  statsDialog.showModal()
  return loadStats()
}
function showStats(data) {
  statsData=data
  statEdit=null
  $('statsViewport').hidden=false
  $('statsKind').textContent=''
  for(const [k,title] of Object.entries(statFormats)) {
    const el=statNode($('statsKind'),'option',title+' · '+data.counts[k])
    el.value=k
  }
  $('statsKind').value=data.kind
  all('#statWindows button').forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.window===data.window)))
  const next=$('statNext'), queue=data.queue
  next.hidden=!queue
  if(queue) {
    next.textContent=queue.count?'Ghi tiếp · '+queue.count+' mốc đến hạn':'Mốc tới · '+dateVN(queue.due)
    next.title=channelNames[queue.filters.channel]+' · '+statAges[queue.filters.window]+' · '+dateVN(queue.due)+' VN'
  }
  $('statCards').textContent=''
  const maxAvg=Math.max(...Object.values(data.stats).map(s=>s.average||0))
  for(const c of Object.keys(channelNames)) renderStatCard(c,maxAvg)
  $('statScope').textContent=channelNames[data.channel]+' · '+statFormats[data.kind]
  $('statDue').textContent='Đến hạn · '+data.stats[data.channel].due
  renderStatList()
  renderRanks()
}
function renderStatCard(c,maxAvg) {
  const data=statsData, stats=data.stats[c], goal=data.goals[c], name=channelNames[c]
  const root=statNode($('statCards'),'div','','statCard')
  root.dataset.channel=c
  root.dataset.selected=String(c===data.channel)
  const choose=button(root,'',()=>loadStats({...statFilters(),channel:c}),'statChoose')
  choose.setAttribute('aria-pressed',root.dataset.selected)
  choose.title='Xem và ghi số cho '+name
  const intro=statNode(choose,'div','','row spread')
  statNode(intro,'strong',name)
  statNode(intro,'small','Đã đo '+stats.measured+' / '+stats.count+' bài')
  const main=statNode(choose,'div','','row spread statScore')
  const total=statNode(main,'div')
  statNode(total,'strong',statText(stats.total))
  statNode(total,'small','lượt xem')
  statNode(main,'small','TB '+statText(stats.average)+' / bài đã đo')
  const bar=statNode(choose,'div','','statMeter')
  bar.title='Trung bình lượt xem mỗi bài so với kênh cao hơn'
  statNode(bar,'div').style.width=(maxAvg?100*(stats.average||0)/maxAvg:0)+'%'
  const audience=button(root,'',()=>editStats('goal',goal||{revision:0,channel:c}),'statGoal')
  const unit=c==='youtube'?'đăng ký':'theo dõi'
  audience.title='Cập nhật mục tiêu '+name
  if(goal) {
    const status=goal.current>=goal.target?'Đạt':goal.deadline<data.now.slice(0,10)?'Quá hạn':statDate(goal.deadline)
    statNode(audience,'span',statText(goal.current)+' / '+statText(goal.target)+' '+unit)
    statNode(audience,'span',status+' · '+statText(goal.progress*100)+'%')
  } else {
    statNode(audience,'span','+ Đặt mục tiêu '+unit)
  }
}
function renderStatList() {
  const data=statsData, age=data.window, list=$('statList')
  const due=(r,w)=>r.views[w]===null && r.due[w]<=data.now
  const shown=data.rows.filter(r=>!statsOnlyDue||due(r,age))
  shown.sort((a,b)=>Number(due(b,age))-Number(due(a,age)))
  $('statDue').setAttribute('aria-pressed',String(statsOnlyDue))
  all('.statLabels span').forEach((el,i)=>el.classList.toggle('chosenAge',Object.keys(statAges)[i-1]===age))
  list.textContent=''
  if(!shown.length) {
    const empty=statNode(list,'div','','statEmpty')
    if(statsOnlyDue) {
      statNode(empty,'div','Đã ghi đủ các bài đến hạn ở mốc này.')
      button(empty,'Xem tất cả',()=>{ statsOnlyDue=false;renderStatList() })
    } else if(Object.values(data.counts).some(Boolean)) {
      statNode(empty,'div','Chưa có bài cho kênh và định dạng này. Hãy chọn kênh hoặc định dạng khác.')
    } else {
      statNode(empty,'div','Sau khi đăng, vào Phát hành, dán liên kết rồi chọn Xác nhận đã đăng. Bài sẽ xuất hiện ở đây.')
      button(empty,'Mở Phát hành',()=>{
        if(canLeaveStats()) { closeStats();showReleases() }
      })
    }
  }
  for(const r of shown) {
    const el=button(list,'',()=>editStats('views',r),'statTable statRecord')
    el.title=r.title+'\n'+r.url
    const title=statNode(el,'span')
    statNode(title,'span',r.title,'name')
    statNode(title,'small',dateVN(r.posted)+(r.revision?'':' · Tạm tính'))
    for(const w of Object.keys(statAges)) {
      const cell=statNode(el,'span',due(r,w)?'Ghi số':statText(r.views[w]),due(r,w)?'dueView':'')
      cell.title=statAges[w]+' · '+dateVN(r.due[w])+' VN · '+statText(r.views[w])
      if(w===age) cell.classList.add('chosenAge')
    }
  }
}
function renderRanks() {
  $('statEditor').hidden=true
  $('statRanking').hidden=false
  all('#rankModes button').forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.rank===rankMode)))
  const list=$('statRanks'), data=statsData, songs=rankMode==='songs'
  const scope=channelNames[data.channel]+' · '+statFormats[data.kind]+' · '+statAges[data.window]
  $('statRankInfo').textContent=scope+(songs?' · Gộp theo mã bài':' · Lượt xem')
  list.textContent=''
  if(!data[rankMode].length) statNode(list,'div',songs?'Cần số liệu từ video có mã bài trong dự án.':'Ghi số cho mốc này để xem thứ hạng.','statEmpty')
  for(const item of data[rankMode]) {
    const row=statNode(list,'div','','statRank')
    statNode(row,'span',String(item.rank).padStart(2,'0'))
    const middle=statNode(row,'div')
    statNode(middle,'span',item.title,'name').title=item.title+'\n'+item.id
    if(songs) statNode(middle,'small',item.count+' bài đăng · '+item.id.slice(0,8))
    statNode(row,'strong',statText(item.total))
  }
}
function statField(key,label,initial,type='text') {
  const field=statNode($('statInputs'),'label',label,'field')
  const input=statNode(field,'input')
  input.id='stat-'+key
  input.type=type
  if(type==='text') {
    input.inputMode='numeric'
    input.maxLength=12
    input.placeholder='Chưa ghi'
  }
  input.defaultValue=initial==null?'':String(initial)
  input.value=input.defaultValue
  return input
}
function editStats(type,row) {
  if(!canLeaveStats()) return
  statEdit={type,row}
  const views=type==='views'
  $('statRanking').hidden=true
  $('statEditor').hidden=false
  $('statEditHeading').textContent=(views?'Lượt xem':'Mục tiêu')+' · '+channelNames[row.channel]
  $('statInputs').textContent=''
  const info=$('statEditInfo')
  info.textContent=''
  if(views) {
    statNode(info,'div',row.title,'name').title=row.title
    statNode(info,'small',row.url,'statUrl').title=row.url
    statField('posted','Giờ đăng thực tế · VN',row.posted,'datetime-local')
    for(const [key,label] of Object.entries(statAges)) statField(key,label,row.views[key])
    statNotice((row.revision?'Cập nhật '+dateVN(row.updated)+'. ':'Giờ tạm tính theo lúc xác nhận. ')+
      'Kiểm tra giờ đăng trước khi lưu. Để trống nếu chưa có số liệu.')
  } else {
    info.textContent=row.channel==='youtube'?'Người đăng ký YouTube':'Người theo dõi Facebook'
    statField('baseline','Ban đầu',row.baseline)
    statField('current','Hiện tại',row.current)
    statField('target','Mục tiêu',row.target)
    statField('deadline','Ngày kết thúc',row.deadline,'date')
    statNotice((row.revision?'Cập nhật '+dateVN(row.updated)+'. ':'')+'Tiến độ tính theo số tăng kể từ ban đầu. Mỗi kênh lưu một mục tiêu hiện tại.')
  }
  if(views) {
    const input=$('stat-posted')
    input.oninput=()=>{
      if(input.value) statNotice('Giờ đăng theo giờ Việt Nam · '+dateVN(input.value)+'. Chỉ nhập số lũy kế cho các mốc đã đến hạn.')
    }
  }
  $('statEditor').scrollIntoView({block:'nearest'})
}
function endStatEdit() {
  statEdit=null
  renderRanks()
  statNotice()
}
function saveStats() {
  if(!statEdit || statsBusy) return
  const {type,row}=statEdit
  const numeric=k=>{
    const value=$('stat-'+k).value.trim()
    if(!value) return null
    if(!/^[0-9]{1,12}$/.test(value)) throw Error('Chỉ nhập số nguyên từ 0 đến 999.999.999.999, không dùng dấu phân cách.')
    return Number(value)
  }
  return statTask(async()=>{
    const entry={channel:row.channel,revision:row.revision}
    if(type==='views') {
      entry.url=row.url
      entry.posted=$('stat-posted').value
      entry.views={}
      for(const w of Object.keys(statAges)) entry.views[w]=numeric(w)
    } else {
      entry.deadline=$('stat-deadline').value
      for(const k of ['baseline','current','target']) entry[k]=numeric(k)
    }
    const data=await archive(type==='views'?'saveViews':'saveGoal',{entry,filters:statFilters()})
    showStats(data)
    statNotice('Đã lưu trên máy.','ok')
  })
}
function exportStats() {
  if(!canLeaveStats()) return
  return statTask(async()=>{
    const name=await archive('exportStats')
    if(name) statNotice('Đã xuất toàn bộ thống kê · '+name,'ok')
    else statNotice()
  })
}
async function nextStat() {
  if(!canLeaveStats() || !statsData || !statsData.queue) return
  const item=statsData.queue
  await loadStats(item.filters)
  const row=statsData.rows.find(r=>r.url===item.url)
  if(row && statsData.window===item.filters.window) {
    editStats('views',row)
    const field=$('stat-'+statsData.window)
    field.focus()
    statNotice(statAges[statsData.window]+' · '+dateVN(item.due)+' VN. Kiểm tra giờ đăng và chỉ nhập số tại mốc này khi đã có dữ liệu.')
  }
}
$('statNext').onclick=nextStat
$('stats').onclick=openStats
$('statsClose').onclick=closeStats
$('statsExcel').onclick=exportStats
$('statsRefresh').onclick=()=>loadStats(statFilters(),false)
$('statsKind').onchange=()=>loadStats({...statFilters(),kind:$('statsKind').value,channel:null})
$('statDue').onclick=()=>{
  if(!canLeaveStats()) return
  statsOnlyDue=!statsOnlyDue
  endStatEdit()
  renderStatList()
}
all('#statWindows button').forEach(el=>el.onclick=()=>loadStats({...statFilters(),window:el.dataset.window}))
all('#rankModes button').forEach(el=>el.onclick=()=>{rankMode=el.dataset.rank;renderRanks()})
$('statBack').onclick=()=>{if(canLeaveStats()) endStatEdit()}
$('statReset').onclick=endStatEdit
$('statSave').onclick=saveStats
statsDialog.oncancel=e=>{ e.preventDefault();closeStats() }
statsDialog.onkeydown=e=>{
  if(e.ctrlKey && e.code==='KeyS') { e.preventDefault();saveStats() }
}

// Runs only in the disposable --self-test profile. No network requests.
async function testAnalytics(exportKey) {
  await openStats()
  if(!statsData || statsData.rows.length || statsData.stats.youtube.total!==null)
    throw Error('Unpublished rows in analytics')
  closeStats()
  await showReleases(exportKey)
  await saveRelease('approve')
  relField('url').value='https://youtu.be/fixture'
  await saveRelease('post')
  if(!rel || rel.state!=='posted') throw Error('Missing publication fixture')
  closePlan()
  await openStats()
  if(!statsData || statsData.rows.length!==1 || statsData.stats.facebook.count)
    throw Error('Unexpected analytics population')
  $('statList').querySelector('button').click()
  $('stat-posted').value='2020-01-02T09:30'
  $('stat-48h').value='0'
  $('stat-7d').value='125'
  closeStats()
  if(!statsDialog.open || onExit()!=='stats') throw Error('Unsaved counts lost')
  await saveStats()
  if(statsData.stats.youtube.total!==125 || statsData.songs.length!==1 ||
     statsData.posts[0].total!==125) throw Error('Bad report: '+$('statsMessage').textContent)
  await loadStats({...statFilters(),window:'48h'})
  if(statsData.stats.youtube.total!==0 || statsData.stats.youtube.measured!==1)
    throw Error('Zero was lost')
  await loadStats({...statFilters(),window:'28d'})
  if(statsData.stats.youtube.due!==1 || statsData.posts.length || statsData.queue.count!==1)
    throw Error('Missing counts treated as zero')
  await nextStat()
  if(!statEdit || statEdit.row.views['28d']!==null) throw Error('Queue did not open pending post')
  endStatEdit()
  $('statCards').querySelector('.statGoal').click()
  $('stat-baseline').value='100'
  $('stat-current').value='125'
  $('stat-target').value='200'
  $('stat-deadline').value='2030-01-01'
  await saveStats()
  if(!statsData.goals.youtube || statsData.goals.youtube.progress!==.25)
    throw Error('Goal progress failed')
  await exportStats()
  if(!$('statsMessage').textContent.includes('.xlsx')) throw Error('Report: '+$('statsMessage').textContent)
  closeStats()
}
