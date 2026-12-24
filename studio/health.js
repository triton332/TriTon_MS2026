// The native worker owns the paths and one-use repair plan. No paths come back from the page.
const healthLabels={missing:'Thiếu tệp',changed:'Sai nội dung',detached:'Chưa liên kết',
  unreadable:'Không đọc được',unverified:'Thiếu mã gốc',unknown:'Chưa xác định',
  ok:'Đúng tệp',unused:'Chưa dùng'}
const healthProblem=r=>!['ok','unused'].includes(r.status)
function healthSize(n) {
  if(n<1024) return n+' B'
  const power=Math.min(4,Math.floor(Math.log(n)/Math.log(1024)))
  return (n/Math.pow(1024,power)).toLocaleString('vi-VN',{maximumFractionDigits:1})+
    [' B',' KiB',' MiB',' GiB',' TiB'][power]
}

function healthDialog(title,body) {
  musicDialog(title,body)
  $('modal').classList.add('health')
}

async function healthTask(title,action,data={},previous=null) {
  if(projectBusy||importing||batchActive||busy) return
  stop()
  projectBusy=true
  $('close').hidden=true
  dialog(title,'<div id="vaultStatus" role="status">Đang chuẩn bị…</div>'+
    '<progress id="vaultProgress" max="100"></progress><div class="actions" id="healthStop"></div>')
  try {
    if(action!=='healthApply') {
      const cancel=button($('healthStop'),'Hủy kiểm tra',()=>{
        cancel.disabled=true
        cancel.textContent='Đang dừng…'
        projectApi.cancelBackup()
      })
    }
    // A missing active source can prevent autosave. Keep diagnostics reachable in that case.
    await writeChain
    return await archive(action,data)
  } catch(e) {
    dialog('Chưa hoàn tất','<p id="healthError"></p><div class="actions" id="healthRetry"></div>')
    $('healthError').textContent=e.message
    if(previous) button($('healthRetry'),'Về kết quả',()=>healthHome(previous))
    button($('healthRetry'),'Kiểm tra lại',()=>showHealth(),'primary')
    return null
  } finally {
    projectBusy=false
    $('close').hidden=false
    syncExport()
  }
}

async function showHealth(message='') {
  const report=await healthTask('Kiểm tra sức khỏe kho','healthScan')
  if(!report) return
  const rows=report.assets.concat(report.videos)
  const problems=rows.filter(healthProblem)
  const state={...report,rows,problems,repairable:rows.filter(r=>r.repair),
    lookup:new Map(rows.map(r=>[r.key,r])),query:'',page:0,project:null,message,
    tab:problems.length||report.notes.length?'issues':'projects'}
  healthHome(state)
  return state
}

function healthHome(state) {
  const {counts:c,problems,notes,projects,assets,videos}=state
  const unused=state.rows.filter(r=>r.status==='unused')
  const tabs={issues:['Cần xem',problems.length+notes.length],projects:['Dự án',projects.length],
    assets:['Tệp nguồn',assets.length],videos:['MP4',videos.length],unused:['Chưa dùng',unused.length]}
  healthDialog('Sức khỏe kho',
    '<div class="healthBar"><div id="healthScope" class="sub"></div><button id="healthAgain" class="outline">Quét lại</button>'+
    '<button id="healthFolder" class="primary">Tìm trong thư mục…</button></div>'+
    '<div id="healthStats"></div><div id="healthMessage" role="status" hidden></div>'+
    '<div class="healthNav"><div id="healthTabs"></div><input type="search" id="healthSearch" aria-label="Lọc kết quả" placeholder="Tìm dự án, tệp, mã…"></div>'+
    '<div id="healthFilter" hidden></div><div id="healthList" class="musicScroll"></div>'+
    '<div class="row spread"><span id="healthHint" class="sub"></span><div id="healthPages" class="row"></div></div>')
  $('healthScope').textContent=[workspaceKey?'Kho phục hồi · '+workspaceKey.slice(0,8):'Kho gốc',
    c.drafts+' nháp',c.backups+' dự phòng',c.snapshots+' bản dựng'].join(' · ')
  $('healthAgain').onclick=()=>showHealth()
  $('healthFolder').disabled=!state.repairable.length
  $('healthFolder').title='Tìm cả trong thư mục con và xem trước các tệp có nội dung khớp'
  $('healthFolder').onclick=()=>findHealth(state)
  function card(label,value,sub,tone='') {
    const tile=musicText($('healthStats'),'div','','healthTile')
    musicText(tile,'small',label)
    musicText(tile,'strong',value,tone)
    musicText(tile,'small',sub)
  }
  card('Cần xem',String(problems.length+notes.length),state.repairable.length?state.repairable.length+' tệp có thể tìm lại':problems.length||notes.length?'Xem chi tiết bên dưới':'Đã kiểm tra',
    problems.length||notes.length?'musicWarn':'musicGood')
  card('Nguồn trong kho',healthSize(c.mediaBytes),assets.filter(r=>r.size>0).length+' tệp đã đọc')
  card('Video đã đọc',healthSize(c.videoBytes),videos.length+' mục MP4')
  card('Chưa dùng',state.uncertain?'Chưa rõ':healthSize(c.unusedBytes),
    state.uncertain?'Có dữ liệu lỗi':unused.length+' tệp được giữ lại')
  const warnings=[state.message,!lastDraftOK?'Nháp chưa lưu. Kết quả dựa trên dữ liệu trên ổ đĩa.':'',
    state.uncertain?'Thiếu thông tin tham chiếu. Chưa kết luận tệp nào không dùng.':'',
    c.recoveryCount?'Recovery giữ '+c.recoveryCount+' bản hỏng · '+healthSize(c.recoveryBytes)+'.':''].filter(Boolean)
  $('healthMessage').hidden=!warnings.length
  $('healthMessage').textContent=warnings.join(' ')
  const nav={}, input=$('healthSearch')
  input.value=state.query
  function go(tab,project=null) {
    state.tab=tab
    state.project=project
    state.page=0
    state.query=input.value=''
    render()
  }
  for(const [key,[name,count]] of Object.entries(tabs))
    nav[key]=button($('healthTabs'),name+'  '+count,()=>go(key),'musicTab')
  function render() {
    const list=$('healthList'), pages=$('healthPages'), filter=$('healthFilter'), project=state.project
    list.textContent=pages.textContent=filter.textContent=''
    list.scrollTop=0
    filter.hidden=!project
    if(project) {
      musicText(filter,'span',project.name+' · '+project.key.slice(0,8),'name')
      button(filter,'Về dự án',()=>go('projects'))
    }
    for(const [key,el] of Object.entries(nav)) el.setAttribute('aria-pressed',String(key===state.tab))
    const sets={issues:notes.concat(problems),projects,assets:project?project.refs.map(ref=>state.lookup.get(ref)):assets,
      videos,unused}
    const terms=musicKey(state.query).split(' ')
    const items=sets[state.tab].filter(r=>{
      const words=musicKey([r.label,r.reason,r.name,r.kind,r.key,r.digest,healthLabels[r.status],
        ...(r.names||[]),...(r.uses||[])].join(' '))
      return terms.every(t=>words.includes(t))
    })
    const limit=25,start=state.page*limit
    for(const r of items.slice(start,start+limit)) {
      if(r.reason) {
        const item=line(list,r.label,r.reason)
        item.classList.add('healthRow')
        musicText(item,'span','Kiểm tra dữ liệu','musicWarn')
      } else if(r.refs) {
        const item=line(list,r.name+' · '+r.key.slice(0,8),r.tracks+' bản thu · '+r.refs.length+' tệp · '+
          healthSize(r.shared)+' dùng chung'+(r.issues?' · '+r.issues+' cần xem':''))
        item.classList.add('healthRow')
        musicText(item,'strong',healthSize(r.size),r.issues?'musicWarn':'')
        button(item,'Xem tệp',()=>go('assets',r))
      } else {
        const info=r.uses.length?r.uses[0]+(r.uses.length>1?'  +'+(r.uses.length-1)+' nơi khác':''):r.digest.slice(0,16)
        const item=line(list,r.name,[r.kind,info].join(' · '))
        item.classList.add('healthRow')
        const status=musicText(item,'div','','healthStatus')
        musicText(status,'span',healthLabels[r.status],healthProblem(r)?'musicWarn':r.status==='ok'?'musicGood':'')
        if(r.size) musicText(status,'small',healthSize(r.size))
        const actions=musicText(item,'div','','healthActions')
        button(actions,'Chi tiết',()=>healthDetail(state,r))
        if(r.repair) button(actions,'Chọn tệp…',()=>findHealth(state,r.key),'outline healthPick')
      }
    }
    if(!items.length) {
      const empty={issues:'Không phát hiện vấn đề trong các mục đã kiểm tra.',
        projects:'Chưa có dự án đọc được.',assets:'Chưa có nguồn trong kho.',videos:'Chưa có hồ sơ MP4.',
        unused:state.uncertain?'Cần kiểm tra lại dữ liệu trước khi phân loại.':'Không phát hiện tệp chưa dùng.'}
      musicText(list,'p',state.query?'Không tìm thấy kết quả phù hợp.':empty[state.tab],'musicEmpty')
    }
    $('healthHint').textContent={
      issues:'Chỉ khôi phục khi SHA-256 khớp. Tìm trong thư mục gồm cả thư mục con.',
      projects:'Mỗi dự án tính một lần cho mỗi nguồn đã đọc. Dự án có thể dùng chung tệp.',
      assets:'Nguồn dùng chung chỉ tính một lần trong kho. Không gồm MP4 và dữ liệu mô tả.',
      videos:'Tính dung lượng MP4 đã đọc, kể cả tệp ở ngoài kho. Tệp cũ có thể thiếu mã gốc.',
      unused:'Chưa thấy nháp, dự phòng, bản dựng hoặc lịch sử MP4 tham chiếu. Không tự xóa.'}[state.tab]
    const back=button(pages,'‹',()=>{state.page--;render()})
    back.title='Trang trước'
    back.disabled=!start
    musicText(pages,'span',items.length>limit?(start+1)+'–'+Math.min(items.length,start+limit)+' / '+items.length:
      items.length+' mục','sub')
    const next=button(pages,'›',()=>{state.page++;render()})
    next.title='Trang sau'
    next.disabled=start+limit>=items.length
  }
  input.oninput=()=>{state.query=input.value;state.page=0;render()}
  render()
}

function healthDetail(state,r) {
  dialog('Chi tiết tài nguyên','<div id="healthInfo"></div><div class="sectionTitle lined">Nơi sử dụng</div>'+
    '<div id="healthUses" class="scroller"></div><div class="actions" id="healthDetailActions"></div>')
  const box=$('healthInfo')
  musicText(box,'strong',r.name)
  musicText(box,'p',[r.kind,healthLabels[r.status],r.size?healthSize(r.size):''].filter(Boolean).join(' · '))
  if(r.digest) musicText(box,'div','SHA-256 gốc · '+r.digest,'healthHash')
  if(r.names.length>1) musicText(box,'p',r.names.slice(1).join(' · '),'sub')
  if(r.repair) musicText(box,'p',r.video?'Liên kết lại MP4 đúng nội dung. Tệp video ở vị trí đã chọn được giữ nguyên.':
    r.status==='changed'?'Giữ riêng bản hỏng trong Recovery trước khi thay bằng bản đúng.':
    'Chọn tệp gốc để chép vào kho cho tất cả nơi cùng sử dụng.','sub')
  if(r.status==='unreadable') musicText(box,'p','Kiểm tra quyền đọc, ổ đĩa hoặc liên kết tệp rồi quét lại.','sub')
  if(r.status==='unverified') musicText(box,'p','Không có mã gốc để so sánh. Kiểm tra video trong Lịch sử.','sub')
  for(const name of r.uses) musicText($('healthUses'),'div',name,'sub')
  if(!r.uses.length) $('healthUses').textContent=state.uncertain?'Chưa xác định.':'Chưa có tham chiếu.'
  button($('healthDetailActions'),'Về kết quả',()=>healthHome(state))
  if(r.repair) button($('healthDetailActions'),'Chọn tệp…',()=>findHealth(state,r.key),'primary')
}

async function findHealth(state,key=null) {
  const result=await healthTask('Tìm lại tài nguyên','healthPreview',{token:state.token,key},state)
  if(result===undefined) return healthHome(state)
  if(!result) return
  healthDialog('Xem trước khi phục hồi','<div id="healthMatch"></div>'+
    '<div class="sub">Nguồn đúng sẽ được chép vào kho. Bản hỏng được giữ trong Recovery. Với MP4, ứng dụng chỉ cập nhật liên kết và giữ nguyên lịch sử duyệt.</div>'+
    '<div class="musicScroll" id="healthMatches"></div><div class="actions" id="healthChoices"></div>')
  const text=result.matches.length+' / '+result.requested+' tệp khớp SHA-256'
  $('healthMatch').textContent=text+(result.skipped?' · Bỏ qua '+result.skipped+' mục không đọc được.':'')
  const boxes=[]
  for(const match of result.matches) {
    const item=state.lookup.get(match.key)
    const row=line($('healthMatches'),match.file,[item.name,healthLabels[item.status],
      item.digest.slice(0,12),item.uses.length+' nơi sử dụng'].join(' · '))
    const box=document.createElement('input')
    box.type='checkbox'
    box.checked=true
    box.setAttribute('aria-label',match.file)
    row.prepend(box)
    musicText(row,'span',healthSize(match.size),'sub')
    boxes.push({box,key:match.key})
  }
  button($('healthChoices'),'Hủy',()=>healthHome(state)).id='healthBack'
  if(boxes.length) {
    const selected=()=>boxes.filter(b=>b.box.checked).map(b=>b.key)
    const apply=button($('healthChoices'),'',()=>applyHealth(state,result.plan,selected()),'primary')
    apply.id='healthConfirm'
    function refresh() {
      const n=selected().length
      apply.textContent='Xác nhận '+n+' tệp'
      apply.disabled=!n
    }
    boxes.forEach(b=>b.box.onchange=refresh)
    refresh()
  } else {
    $('healthMatches').textContent='Không tìm được bản trùng nội dung. Hãy chọn thư mục khác hoặc kiểm tra bản sao lưu.'
    button($('healthChoices'),'Thử lại',()=>findHealth(state,key),'primary')
  }
  return result
}

async function applyHealth(state,plan,keys) {
  const result=await healthTask('Phục hồi tài nguyên','healthApply',{token:state.token,plan,keys})
  if(!result) return
  const note='Đã xử lý '+result.done.length+' / '+keys.length+' tệp.'
  if(!result.errors.length) return showHealth(note)
  dialog('Kết quả phục hồi','<div id="healthDone"></div><div class="scroller" id="healthFailed"></div>'+
    '<div class="actions" id="healthFinish"></div>')
  $('healthDone').textContent=note+' Các mục dưới đây chưa được phục hồi.'
  for(const issue of result.errors) line($('healthFailed'),state.lookup.get(issue.key).name,issue.reason)
  button($('healthFinish'),'Quét lại',()=>showHealth(),'primary')
}

// Only invoked after the packaged application's isolated restore and music tests.
async function testHealth() {
  await rpc('healthFixture')
  const first=await showHealth()
  if(!first||first.projects.length!==1||first.repairable.length!==3||first.problems.length!==3||
     first.counts.unusedBytes!==14||first.projects[0].issues!==2||all('#healthList .healthPick').length!==3)
    throw Error('Unexpected resource inventory: '+$('dialogbody').innerText)
  const damaged=first.assets.find(r=>r.status==='changed')
  if(!damaged||!first.videos.some(r=>r.status==='missing')) throw Error('Missing damaged source or MP4')
  await findHealth(first,damaged.key)
  if(!$('healthError')||!$('healthError').textContent.includes('khác bản gốc'))
    throw Error('An unrelated file was accepted')
  const plan=await findHealth(first)
  if(!plan||plan.matches.length!==3||!$('healthConfirm')) throw Error('Folder preview failed')
  $('healthBack').click()
  const unchanged=await showHealth()
  if(!unchanged||unchanged.problems.length!==3||unchanged.counts.recoveryCount!==0)
    throw Error('Preview modified the store')
  await findHealth(unchanged)
  const checks=all('#healthMatches input')
  for(const box of checks) box.click()
  if(!$('healthConfirm').disabled) throw Error('Empty selection accepted')
  for(const box of checks) box.click()
  const after=await $('healthConfirm').onclick()
  if(!after||after.problems.length||after.notes.length||after.counts.unusedBytes!==14||
     after.counts.recoveryCount!==1||after.videos[0].status!=='ok'||!after.counts.videoBytes)
    throw Error('Repair failed: '+$('dialogbody').innerText)
  all('#healthTabs button')[1].click()
  $('healthList').querySelector('button').click()
  if(all('#healthList .healthRow').length!==4) throw Error('Wrong project usage')
  $('modal').close()
}
