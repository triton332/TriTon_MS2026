// Whole-library operations run off the GUI thread. Paths stay in native file choosers.
let workspaceKey='', workspacePrefs=null
const backupDefaults={theme:0,tint:0,mode:0,amp:65,res:1,rate:6,fps:30,aspect:0}

function savedPreferences() {
  try {return JSON.parse(localStorage.getItem(settingsKey))||workspacePrefs}
  catch {return workspacePrefs}
}
function applyWorkspace(meta,reset=false) {
  workspaceKey=meta.key
  settingsKey=workspaceKey?'triton_s08_'+workspaceKey:'triton_s06'
  workspacePrefs=meta.preferences
  if((reset || workspaceKey) && !projectTracks().length) {
    apply(savedPreferences()||backupDefaults)
    settings()
  }
  $('projects').title=workspaceKey?'Kho phục hồi · '+meta.name:'Quản lý dự án (Ctrl+O)'
  $('projects').classList.toggle('copyActive',!!workspaceKey)
  $('version').textContent=workspaceKey?'S12 · Bản sao':'S12'
}
async function initWorkspace() {
  projectApi.backupProgress.connect((phase,pct)=>{
    const progress=$('vaultProgress')
    if(!progress) return
    progress.value=pct
    $('vaultStatus').textContent=phase+' · '+pct+'%'
  })
  const data=await rpc('workspace')
  applyWorkspace(data.rows.find(item=>item.key===data.current))
  if(data.warning) note(data.warning,true)
}

function vaultMessage(title,description) {
  dialog(title,'<p id="vaultMessage" class="sub" role="status"></p><div class="actions" id="vaultActions"></div>')
  $('vaultMessage').textContent=description
  button($('vaultActions'),'Về quản lý kho',showBackup)
}

async function showBackup() {
  if(projectBusy||batchActive||busy||importing) return
  stop()
  dialog('Sao lưu và phục hồi','<div class="sub" id="vaultLoad">Đang đọc danh sách kho…</div>')
  try {
    const data=await rpc('workspace')
    if(!$('vaultLoad') || !$('modal').open) return
    const active=data.rows.find(item=>item.key===data.current)
    dialog('Sao lưu và phục hồi',
      '<div class="vaultBox"><div class="row"><i id="vaultIcon"></i><div class="grow"><small>Kho đang dùng</small><div id="vaultName" class="name"></div></div></div>'+
      '<p class="sub">Gói .tritonbak gồm các bản nháp, âm thanh và ảnh đã dùng, bản dựng đã giữ, lịch sử xuất, hồ sơ phát hành và thống kê.</p>'+
      '<label class="vaultCheck"><input type="checkbox" checked id="vaultMovies">Kèm MP4 đã liên kết</label>'+
      '<span class="sub" id="vaultOption"></span>'+
      '<div class="vaultBtns"><button id="vaultCreate" class="primary">Tạo bản sao…</button>'+
      '<button id="vaultInspect" class="outline">Kiểm tra tệp…</button></div></div>'+
      '<p class="sub">Tệp có thể chứa nhạc, thông tin quyền và URL riêng. Bản sao không mã hóa. Chỉ phục hồi tệp tin cậy.</p>'+
      '<div class="row spread lined"><span class="sectionTitle">Kho trên máy</span><button id="vaultBack">Về dự án</button></div>'+
      '<div id="vaultCopies" class="scroller"></div>')
    $('vaultName').textContent=active.name+(active.key?' · '+active.key.slice(0,8):'')
    $('vaultIcon').innerHTML=icon('folder')
    const flag=$('vaultMovies')
    flag.onchange=()=>{
      $('vaultOption').textContent=flag.checked?
        'Đối chiếu từng video với bản đã lưu. Tệp lớn sẽ cần thêm dung lượng.':
        'Giữ nguyên hồ sơ và lịch sử. Khi cần MP4, vào Phát hành → Chọn lại tệp.'
    }
    flag.onchange()
    $('vaultCreate').onclick=()=>runBackup('backupCreate',{videos:flag.checked,prefs:savedPreferences()})
    $('vaultInspect').onclick=()=>runBackup('backupInspect')
    $('vaultBack').onclick=showProjects
    const list=$('vaultCopies')
    for(const item of data.rows) {
      const detail=item.key?'Phục hồi '+dateVN(item.restored)+' · '+item.key.slice(0,8):'Dùng chung với S06 và S07'
      const row=line(list,item.name,detail)
      if(item.key===data.current) button(row,'Đang mở',null,'badge').disabled=true
      else button(row,'Mở kho',()=>runBackup('workspaceSelect',{key:item.key}))
    }
    if(data.warning) note(data.warning,true)
  } catch(e) {vaultMessage('Không mở được danh sách kho',e.message)}
}

function vaultSummary(action,result) {
  const check=action==='backupInspect', restored=action==='backupRestore'
  const heading=check?'Bản sao hợp lệ':restored?'Đã phục hồi vào kho mới':'Đã sao lưu và kiểm tra'
  dialog(heading,
    '<div class="vaultBox"><span class="name" id="vaultFile"></span><small id="vaultDate"></small>'+
    '<div id="vaultGrid"></div></div><p class="sub" id="vaultNote"></p>'+
    '<div class="actions" id="vaultActions"></div>')
  $('vaultFile').textContent=result.name
  $('vaultFile').title=result.name
  $('vaultDate').textContent=dateVN(result.created)+' VN · '+statText(Math.max(.1,result.size/1048576))+' MiB'
  const c=result.counts
  for(const [label,n] of [
    ['Bản nháp',c.drafts],['Tệp nguồn',c.media],['MP4 đi kèm',c.videos+' / '+c.linked],
    ['Lượt xuất',c.exports],['Bản dựng',c.snapshots],['Lần lưu hồ sơ',c.release_log],
    ['Hồ sơ video',c.release_videos],['Bài đã cập nhật',c.view_counts],['Mục tiêu',c.audience_goals]
  ]) {
    const tile=document.createElement('div'), count=document.createElement('strong'), text=document.createElement('small')
    count.textContent=typeof n==='string'?n:n.toLocaleString('vi-VN')
    text.textContent=label
    tile.append(count,text)
    $('vaultGrid').append(tile)
  }
  const tip=c.videos<c.linked?'Không kèm MP4. Có thể liên kết lại trong Phát hành. ':''
  $('vaultNote').textContent=tip+(check?'Phục hồi tạo một kho riêng trên máy. Kho đang dùng sẽ được giữ nguyên.':
    restored?'Kho mới sẵn sàng. Mở kho rồi chọn bản nháp trong Dự án. Kho trước vẫn có trong danh sách.':
    'Bản sao đã được đọc lại và đối chiếu. Nên giữ thêm một bản ở ổ đĩa khác.')
  const actions=$('vaultActions')
  button(actions,'Quản lý kho',showBackup)
  if(check) button(actions,'Phục hồi vào kho mới',()=>runBackup('backupRestore',{token:result.token}),'primary').id='vaultRestore'
  if(restored) button(actions,'Mở kho vừa phục hồi',()=>runBackup('workspaceSelect',{key:result.key}),'primary').id='vaultOpen'
}

async function runBackup(action,data={}) {
  if(projectBusy||batchActive||busy||importing) return
  const switching=action==='workspaceSelect'
  stop()
  projectBusy=true
  $('close').hidden=true
  dialog(switching?'Đổi kho':'Sao lưu và phục hồi',
    '<div id="vaultStatus" class="sub" role="status">Đang chuẩn bị…</div>'+
    '<progress id="vaultProgress" max="100"></progress><div class="actions" id="vaultCancel"></div>')
  try {
    await beforeSwitch()
    if(!switching) {
      const cancel=button($('vaultCancel'),'Hủy',()=>{
        cancel.disabled=true
        cancel.textContent='Đang hủy…'
        projectApi.cancelBackup()
      })
    }
    const result=await archive(action,data)
    if(!result) {
      projectBusy=false
      return await showBackup()
    }
    if(!switching) {
      vaultSummary(action,result)
      return result
    }
    // Python changes the pointer first. No old project may autosave into the new store.
    clearTimeout(autosaveTimer)
    releaseImages()
    tracks.splice(0,tracks.length-3)
    projectName='Dự án mới'
    revision=0
    lastDraftOK=true
    $('filter').value=''
    select(0)
    if(designerOpen) openDesigner(false)
    else setEditing(false)
    applyWorkspace(result,true)
    draftState('Chưa mở nháp')
    statsData=rel=null
    relBoard={rows:[],now:''}
    projectBusy=false
    await showProjects()
    note(result.key?'Đã mở kho phục hồi. Chọn một bản nháp để tiếp tục.':'Đã về kho gốc.')
    return result
  } catch(e) {
    vaultMessage('Chưa hoàn tất',e.message||String(e))
  } finally {
    projectBusy=false
    $('close').hidden=false
    syncExport()
  }
}

// Either after the final export, or in a second clean profile given only the archive.
async function testBackup(incoming=false) {
  await ready
  if(busy) throw Error('Unexpected render in progress')
  await showProjects()
  await showBackup()
  if(!$('vaultMovies') || !$('vaultMovies').checked) throw Error('Backup panel missing')
  const expected=JSON.stringify(manifest())
  if(incoming && ((await rpc('recent')).length || (await rpc('history',0)).rows.length))
    throw Error('Second profile is not empty')
  const saved=incoming?null:await runBackup('backupCreate',{videos:true,prefs:options()})
  if(!incoming && !saved) throw Error('Backup failed: '+$('dialogbody').textContent)
  const info=await runBackup('backupInspect')
  if(!info || (saved && info.token!==saved.token) || !$('vaultRestore') || info.counts.exports!==3 ||
     info.counts.snapshots!==3 || info.counts.videos!==3) throw Error('Preview mismatch')
  const copy=await runBackup('backupRestore',{token:info.token})
  if(!copy || !$('vaultOpen') || (await rpc('workspace')).current || JSON.stringify(manifest())!==expected)
    throw Error('Restore failed or touched current workspace: '+$('dialogbody').textContent)
  await runBackup('workspaceSelect',{key:copy.key})
  if(workspaceKey!==copy.key || projectTracks().length) throw Error('Workspace switch failed')
  const drafts=await rpc('recent')
  const history=await rpc('keptHistory',0)
  if(drafts.length!==info.counts.drafts || history.rows.length!==3) throw Error('Missing projects')
  const stats=await archive('stats',{})
  if(!stats.goals.youtube || stats.goals.youtube.progress!==.25 || stats.stats.youtube.total!==125)
    throw Error('Restored statistics mismatch')
  await loadProject(drafts[0].key)
  if(!projectTracks().length || !lastDraftOK) throw Error('Restored project could not be opened')
  if(incoming) {
    await openBuild(history.rows[0].key)
    if(!projectTracks().length || !lastDraftOK || aspectNo()!==history.rows[0].aspect)
      throw Error('Restored snapshot could not be reopened')
    if(!design().composition||layerById('title').start!==100||layerById('title').end!==600) throw Error('Composition restore failed')
    if(!design().sequence||design().sequence.clips.length!==2||design().sequence.repeat)throw Error('Background restore failed')
    await testMusicHistory()
  }
  await runBackup('workspaceSelect',{key:''})
  if(workspaceKey || projectTracks().length || (await rpc('history',0)).rows.length!==(incoming?0:3))
    throw Error('Failed to return to original library')
  if(incoming) {
    await testMusicImport()
    await testHealth()
  }
  await rpc('backupPassed')
}

ready.then(async()=>{
  await initWorkspace()
  const recent=await rpc('recent')
  if(recent.length && !projectTracks().length) {
    draftState(recent.length+' bản nháp')
    note('Mở Dự án để khôi phục bản nháp gần nhất.')
  }
}).catch(()=>draftState('Không đọc được nháp',true))

