// One transient index per visit. Leaving the dialog also releases all selected files.
const musicKey=value=>fold(value).trim().replace(/\s+/g,' ')
const musicDuration=n=>n>0&&n<1?'< 1 giây':clock(Math.round(n))
const musicRows=s=>s.versions.concat(s.videos)
const leadRecord=s=>s.versions[0]||s.videos[0]
const musicTabs={all:'Tất cả',sameFile:'Trùng tệp',sameTitle:'Trùng tên',multiple:'Nhiều bản',video:'Đã xuất',posted:'Đã đăng'}

function musicIndex(data) {
  const files=new Map(),titles=new Map(),byId=new Map()
  function index(map,key,group) {
    if(!key) return
    if(!map.has(key)) map.set(key,new Set())
    map.get(key).add(group)
  }
  for(const group of data.songs) {
    const rows=musicRows(group)
    byId.set(group.song,group)
    group.flags={all:true,sameFile:rows.some(r=>r.sameFile),sameTitle:rows.some(r=>r.sameTitle),
      multiple:group.count>1,video:!!group.videos.length,
      posted:group.videos.some(v=>Object.values(v.logs).some(l=>l.state==='posted'))}
    const words=new Set(), codes=new Set([group.song])
    for(const t of rows) {
      index(files,t.audio,group)
      index(titles,musicKey(t.title),group)
      codes.add(t.id)
      if(typeof t.key==='string') codes.add(t.key)
      for(const word of [t.title,t.artist,t.filename,t.project,t.file,t.label,t.master?'master':''])
        if(word) words.add(word)
      if(t.states) t.states.forEach(n=>words.add(labels[n]))
      if(t.logs) for(const [channel,entry] of Object.entries(t.logs))
        words.add(channel+' '+phases[entry.state])
    }
    group.search=[...words].map(musicKey).join('\n')
    group.codes=[...codes]
  }
  return {...data,files,titles,byId,tab:'all',query:'',page:0,selected:null}
}

function findMusic(songs,tab,query) {
  const term=musicKey(query)
  const possible=songs.filter(s=>s.flags[tab])
  if(!term) return possible
  // Numeric title fragments must not match the middle of unrelated UUIDs.
  const match=(s,q)=>s.search.includes(q)||(q.length>=8&&s.codes.some(id=>id.startsWith(q)))
  const direct=possible.filter(s=>match(s,term))
  if(direct.length||!term.includes(' ')) return direct
  const parts=term.split(' ')
  return possible.filter(s=>parts.every(word=>match(s,word)))
}

function musicDialog(title,html) {
  dialog(title,html)
  $('modal').classList.add('music')
}

function musicText(parent,tag,text,cls='') {
  const el=document.createElement(tag)
  el.textContent=text
  el.className=cls
  parent.append(el)
  return el
}

async function showMusic() {
  if(projectBusy||batchActive||busy||importing) return
  stop()
  projectBusy=true
  $('close').hidden=true
  dialog('Thư viện toàn kho','<p id="musicWait">Đang đối chiếu bản nháp và lịch sử xuất…</p>')
  try {
    await beforeSwitch()
    const state=musicIndex(await archive('musicScan'))
    musicHome(state)
    return state
  } catch(e) {
    dialog('Chưa đọc được thư viện','<p id="musicError"></p>')
    $('musicError').textContent=e.message
  } finally {
    projectBusy=false
    $('close').hidden=false
  }
}
$('allMusic').onclick=showMusic

function musicHome(state) {
  musicDialog('Thư viện toàn kho',
    '<div class="musicTools"><input type="search" id="musicSearch" placeholder="Tên bài, nghệ sĩ, mã bài, dự án hoặc tệp…" aria-label="Tìm trong kho">'+
    '<button id="musicHealth" class="outline">Kiểm tra kho</button><button id="musicImport" class="primary">Nhập hàng loạt</button>'+
    '<input type="file" hidden multiple id="musicFiles" accept=".wav,.mp3,.flac,.ogg"></div>'+
    '<div id="musicTabs"></div><div id="musicBody">'+
    '<div id="musicLeft"><div id="musicList" class="musicScroll"></div><div class="row spread" id="musicPages"></div></div>'+
    '<section id="musicDetail" class="musicScroll"></section></div>'+
    '<div id="musicSummary" class="sub" role="status"></div>')
  const input=$('musicSearch'), picker=$('musicFiles'), size=40
  input.value=state.query
  const warnings=[]
  if(state.skipped) warnings.push(state.skipped+' mục không đọc được')
  if(state.fallback) warnings.push(state.fallback+' nháp dùng bản dự phòng')
  if(state.historyWarning) warnings.push('Lịch sử chưa đầy đủ')
  const summary=$('musicSummary')
  summary.textContent=[workspaceKey?'Kho phục hồi · '+workspaceKey.slice(0,8):'Kho gốc',
    state.projects+' dự án',state.songs.length+' bài',...warnings].join('   ·   ')
  if(warnings.length) summary.classList.add('musicWarn')
  function choose(group=null) {
    picker.onchange=()=>{
      const files=Array.from(picker.files)
      picker.value=''
      if(files.length) previewMusic(state,files,group)
    }
    picker.click()
  }
  $('musicImport').onclick=()=>choose()
  $('musicHealth').onclick=()=>showHealth()
  function focus(group) {
    state.selected=group.song
    for(const item of all('#musicList button')) item.setAttribute('aria-current',String(item.dataset.song===group.song))
    musicDetail(state,group,choose,peer=>{
      state.query=input.value=''
      state.tab='all'
      state.page=Math.floor(state.songs.indexOf(peer)/size)
      state.selected=peer.song
      render()
      $('musicList').querySelector('[aria-current=true]').scrollIntoView({block:'nearest'})
    })
  }
  const tabs={}
  for(const [key,title] of Object.entries(musicTabs)) {
    const n=state.songs.filter(s=>s.flags[key]).length
    tabs[key]=button($('musicTabs'),title+'  '+n,()=>{
      state.tab=key
      state.page=0
      render()
    },'musicTab')
  }
  function render() {
    for(const [key,el] of Object.entries(tabs)) el.setAttribute('aria-pressed',String(state.tab===key))
    const found=findMusic(state.songs,state.tab,state.query)
    const start=state.page*size, page=found.slice(start,start+size)
    const list=$('musicList'), pages=$('musicPages')
    list.textContent=pages.textContent=$('musicDetail').textContent=''
    list.scrollTop=0
    for(const group of page) {
      const lead=leadRecord(group)
      const item=button(list,'',()=>focus(group),'musicItem')
      item.dataset.song=group.song
      musicText(item,'strong',lead.title,'name').title=lead.title
      const count=group.count+' bản · '+group.videos.length+' video'
      musicText(item,'small',[lead.artist,count].filter(Boolean).join(' · '),'name')
      const tags=['sameFile','sameTitle','posted'].filter(k=>group.flags[k]).map(k=>musicTabs[k])
      if(tags.length) musicText(item,'span',tags.join(' · '),group.flags.sameFile||group.flags.sameTitle?'musicWarn':'musicGood')
    }
    const prev=button(pages,'‹',()=>{state.page--;render()},'musicPage')
    prev.title='Trang trước'
    prev.disabled=!start
    musicText(pages,'span',found.length>size?(start+1)+'–'+(start+page.length)+' / '+found.length:found.length+' bài','sub')
    const next=button(pages,'›',()=>{state.page++;render()},'musicPage')
    next.title='Trang sau'
    next.disabled=start+size>=found.length
    if(page.length) focus(page.find(g=>g.song===state.selected)||page[0])
    else {
      musicText(list,'p',state.songs.length?'Không có bài phù hợp.':'Kho đang trống.','musicEmpty')
      musicText($('musicDetail'),'p',state.songs.length?'Thử bỏ bộ lọc hoặc tìm bằng tên tệp.':
        'Nhập hàng loạt để kiểm tra từng tệp trước khi thêm. Với dự án .triton, vào Dự án → Mở .triton.','musicEmpty')
    }
  }
  input.oninput=()=>{state.query=input.value;state.page=0;render()}
  render()
  input.focus()
}

function musicDetail(state,group,choose,jump) {
  const box=$('musicDetail'), lead=leadRecord(group)
  box.textContent=''
  box.scrollTop=0
  const heading=line(box,lead.title,[lead.artist,'Mã bài '+group.song.slice(0,8)].filter(Boolean).join(' · '))
  heading.classList.add('musicHeading')
  heading.querySelector('.sub').title=group.song
  const controls=musicText(heading,'div','','musicShortcuts')
  if(group.videos.length) button(controls,'Video ('+group.videos.length+')',()=>{
    $('musicVideos').scrollIntoView({block:'start'})
  },'outline')
  button(controls,'Thêm phiên bản',()=>choose(group),'outline musicVersion')
  const peers=new Map()
  for(const r of musicRows(group)) {
    for(const [matches,reason] of [[state.files.get(r.audio),'Trùng tệp'],[state.titles.get(musicKey(r.title)),'Trùng tên']]) {
      if(!matches||matches.size<2) continue
      for(const other of matches) if(other!==group) {
        if(!peers.has(other)) peers.set(other,new Set())
        peers.get(other).add(reason)
      }
    }
  }
  if(group.flags.sameFile||group.flags.sameTitle) {
    const panel=musicText(box,'div','','musicNotice')
    musicText(panel,'div',group.flags.sameFile?'Trùng tệp · Nhiều mã bản thu dùng cùng dữ liệu âm thanh.':
      'Trùng tên · Các bài có mã riêng. Kiểm tra trước khi thêm phiên bản.','musicWarn')
    if(peers.size) {
      const select=document.createElement('select')
      select.setAttribute('aria-label','Đối chiếu bài khác')
      select.add(new Option('Đối chiếu với '+peers.size+' bài khác…',''))
      for(const [peer,reasons] of peers) {
        const row=leadRecord(peer)
        select.add(new Option([[...reasons].join(' + '),row.title,row.artist,peer.song.slice(0,8)].filter(Boolean).join(' · '),peer.song))
      }
      select.onchange=()=>{if(select.value) jump(state.byId.get(select.value))}
      panel.append(select)
    }
  }
  musicText(box,'h3','Bản thu theo dự án','sectionTitle')
  if(!group.versions.length) musicText(box,'p','Bài chỉ còn trong lịch sử xuất. Có thể mở lại nếu đã giữ bản dựng.','sub')
  let key=''
  for(const t of group.versions) {
    if(t.key!==key) {
      key=t.key
      musicText(box,'div',t.project+' · '+key.slice(0,8)+(t.current?' · Đang mở':'')+(t.backup?' · Dự phòng':''),'musicProject')
    }
    const version=[t.label,t.master?'Bản chính':'',t.sameFile?'Trùng tệp':''].filter(Boolean).join(' · ')
    const row=line(box,version,[t.title!==lead.title?t.title:'',t.filename,t.id.slice(0,8)].filter(Boolean).join(' · '))
    button(row,'Mở',()=>openMusicRecord(t),'outline musicOpen').title='Mở đúng bản thu trong dự án'
    button(row,'Hồ sơ',()=>openMusicRecord(t,true),'outline musicProfile').title='Đổi tên phiên bản hoặc chọn bản chính'
  }
  musicText(box,'h3','Video và phát hành · '+group.videos.length,'sectionTitle').id='musicVideos'
  if(!group.videos.length) musicText(box,'p','Chưa có video đã xuất cho bài này.','sub')
  for(const v of group.videos) {
    const panel=musicText(box,'div','','musicVideo')
    const row=line(panel,v.file,[formats[v.aspect],v.label,v.id.slice(0,8),new Date(v.created).toLocaleDateString('vi-VN')].join(' · '))
    if(v.kept) button(row,'Mở bản sao',()=>openBuild(v.key))
    if(!v.linked) {
      musicText(panel,'span','Chưa có hồ sơ phát hành liên kết.','sub')
      continue
    }
    const actions=musicText(panel,'div','','musicChannels')
    for(const [channel,platform] of Object.entries(channelNames)) {
      const log=v.logs[channel], phase=log?phases[log.state]:'Chưa lưu'
      const b=button(actions,platform+' · '+phase+(log?' ('+log.revision+')':''),
        ()=>openMusicLog(v.key,channel),'musicChannel'+(log&&log.state==='posted'?' musicGood':''))
      b.title='Mở hồ sơ và lịch sử chỉnh sửa trên '+platform
    }
  }
}

async function openMusicLog(key,channel) {
  $('modal').close()
  await showReleases(key)
  if(!rel || rel.video.exportId!==key) return
  await planChannel(channel)
  if(rel && rel.video.exportId===key && relChannel===channel) {
    $('planAudit').open=true
    $('planAudit').scrollIntoView({block:'nearest'})
  }
}

async function openMusicRecord(track,profile=false) {
  let done=false
  await withProgress('Mở bản thu',async()=>{
    await beforeSwitch()
    const {key,song,id,audio}=track
    await restoreProject(await rpc('musicOpen',{key,song,id,audio}))
    done=true
  })
  if(done && profile) showProfile()
}

// Preview only reads the selected Files. The native media store is called after confirmation.
async function inspectMusic(file) {
  if(!/\.(wav|mp3|flac|ogg)$/i.test(file.name)) throw Error('Chọn WAV, MP3, FLAC hoặc OGG.')
  if(!file.size || file.size>120*1024*1024) throw Error('Tệp trống hoặc vượt 120 MB.')
  if(!crypto.subtle) throw Error('Không thể đối chiếu tệp trên thiết bị này.')
  const bytes=await file.arrayBuffer()
  const digest=await crypto.subtle.digest('SHA-256',bytes)
  const audio=Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,'0')).join('')
  const buffer=await audioContext().decodeAudioData(bytes)
  if(!buffer.duration || buffer.duration>1800 || buffer.numberOfChannels>2)
    throw Error('Cần âm thanh mono hoặc stereo, tối đa 30 phút.')
  return {audio,buffer}
}

async function previewMusic(state,files,target=null) {
  if(projectBusy||!files.length) return
  let cancelled=false
  projectBusy=true
  $('close').hidden=true
  const rows=[], seenFiles=new Map(), seenNames=new Map()
  dialog('Kiểm tra trước khi nhập','<p id="musicWait"></p><progress id="musicProgress"></progress><div class="actions" id="musicStop"></div>')
  const stopButton=button($('musicStop'),'Hủy kiểm tra',()=>{
    cancelled=true
    stopButton.disabled=true
    stopButton.textContent='Đang dừng…'
  })
  try {
    $('musicProgress').max=files.length
    for(const file of files) {
      $('musicWait').textContent=(rows.length+1)+' / '+files.length+' · '+file.name
      const title=file.name.replace(/\.[^.]+$/,'').trim()||file.name
      const item={file,title,selected:false,target:target?target.song:''}
      try {
        const {audio,buffer}=await inspectMusic(file)
        item.audio=audio
        item.duration=buffer.duration
        const key=musicKey(title)
        const matches=state.files.get(item.audio), names=state.titles.get(key)
        const found=matches||names
        item.candidates=new Set([...(matches||[]),...(names||[])])
        if(target) item.candidates.add(target)
        const info=found?leadRecord(found.values().next().value):null
        if(matches) item.warning='Trùng tệp · '+info.title+' · '+info.project
        else if(seenFiles.has(item.audio)) item.warning='Trùng tệp với dòng '+seenFiles.get(item.audio)
        else if(names) item.warning='Trùng tên · '+info.title+' · '+info.project
        else if(seenNames.has(key)) item.warning='Trùng tên với dòng '+seenNames.get(key)
        item.selected=!item.warning
        if(!seenFiles.has(item.audio)) seenFiles.set(item.audio,rows.length+1)
        if(!seenNames.has(key)) seenNames.set(key,rows.length+1)
      } catch(e) {
        item.error=e.name==='EncodingError'?'Không giải mã được âm thanh.':e.message
      }
      if(cancelled) break
      rows.push(item)
      $('musicProgress').value=rows.length
    }
  } finally {
    projectBusy=false
    $('close').hidden=false
  }
  if(cancelled) return musicHome(state)
  reviewMusic(state,rows,target)
  return rows
}

function musicBudget(rows,append) {
  const prior=append?projectTracks():[]
  const selected=rows.filter(r=>r.selected)
  const sizes=new Map()
  for(const t of prior) {
    sizes.set(t.audio,t.bytes)
    for(const m of Object.values(t.media)) sizes.set(m.ref,m.bytes)
    for(const [id,n] of Object.entries(t.sequenceSizes||{})) sizes.set(id,n)
  }
  for(const r of selected) sizes.set(r.audio,r.file.size)
  const seconds=selected.reduce((sum,r)=>sum+r.duration,append?projectLength():0)
  const mb=[...sizes.values()].reduce((sum,n)=>sum+n,0)/(1024*1024)
  const count=prior.length+selected.length
  const error=count>64?'Vượt 64 bản thu.':seconds>1800.001?'Vượt 30 phút.':mb>512?'Vượt 512 MB.':''
  return {count,seconds,mb,error,selected}
}

function reviewMusic(state,rows,target) {
  musicDialog('Xem trước khi nhập',
    '<div class="cols"><label class="field">Nhập vào<select id="musicMode"></select></label>'+
    field('Tên dự án','musicName',100)+'</div>'+
    '<div class="row spread"><span class="sub" id="musicChecks"></span><button id="musicSafe">Chỉ chọn tệp mới</button></div>'+
    '<div id="musicPreview" class="musicScroll"></div>'+
    '<div class="sub">Tệp trùng được bỏ chọn sẵn. Mỗi bản thêm vào cần xác nhận quyền và duyệt riêng. Bản đầu của mỗi bài trong dự án là bản chính.</div>'+
    '<div class="musicFooter"><div id="musicBudget" role="status"></div><button id="musicBack" class="outline">Hủy</button>'+
    '<button id="musicConfirm" class="primary"></button></div>')
  const mode=$('musicMode'), name=$('musicName'), confirm=$('musicConfirm')
  const current=projectTracks().filter(t=>t.master)
  if(current.length) mode.add(new Option('Dự án đang mở','append'))
  mode.add(new Option('Dự án mới','new'))
  if(target && !current.some(r=>r.song===target.song)) mode.value='new'
  const first=rows.find(r=>!r.error)
  let newName=Array.from(target?leadRecord(target).title:!current.length&&projectName!=='Dự án mới'?projectName:
    first?first.title:'Dự án mới').slice(0,100).join('')
  const checkCount=rows.filter(r=>r.warning).length, bad=rows.filter(r=>r.error).length
  $('musicChecks').textContent=rows.length+' tệp · '+checkCount+' cần đối chiếu · '+bad+' lỗi'
  function refresh() {
    const b=musicBudget(rows,mode.value==='append')
    const basic=b.count+' bản · '+musicDuration(b.seconds)+' · '+b.mb.toFixed(1)+' MB'
    const missing=!rows[0].selected && b.selected.some(r=>r.target==='first')
    const problem=b.error||(missing?'Chọn dòng 1 để ghép phiên bản.':!name.value.trim()?'Nhập tên dự án.':'')
    $('musicBudget').textContent=problem?problem+' '+basic:'Sau khi nhập · '+basic
    $('musicBudget').classList.toggle('musicWarn',!!problem)
    confirm.disabled=!b.selected.length||!!problem
    confirm.textContent='Nhập '+b.selected.length+' tệp'
  }
  const inputs=[]
  for(const [i,item] of rows.entries()) {
    const row=line($('musicPreview'),(i+1)+'. '+item.file.name,item.error||[
      musicDuration(item.duration), (item.file.size/1048576).toFixed(1)+' MB', item.warning||'Tệp mới'].join(' · '))
    if(item.warning||item.error) row.querySelector('.sub').classList.add('musicWarn')
    const box=document.createElement('input')
    box.type='checkbox'
    box.setAttribute('aria-label','Nhập '+item.file.name)
    box.checked=item.selected
    box.disabled=!!item.error
    box.onchange=()=>{item.selected=box.checked;refresh()}
    inputs.push(box)
    row.prepend(box)
    if(item.error) continue
    const sel=document.createElement('select')
    sel.setAttribute('aria-label','Xếp bài cho '+item.file.name)
    sel.add(new Option('Bài mới',''))
    const candidates=new Set(item.candidates)
    for(const r of current) if(state.byId.has(r.song)) candidates.add(state.byId.get(r.song))
    for(const group of candidates) {
      const t=leadRecord(group)
      sel.add(new Option('Bản của '+t.title+' · '+group.song.slice(0,8),group.song))
    }
    if(i && !rows[0].error) sel.add(new Option('Cùng bài với dòng 1','first'))
    sel.value=item.target
    sel.onchange=()=>{item.target=sel.value;refresh()}
    row.append(sel)
  }
  $('musicSafe').onclick=()=>{
    rows.forEach((r,i)=>{r.selected=inputs[i].checked=!r.warning&&!r.error})
    refresh()
  }
  mode.onchange=()=>{
    name.disabled=mode.value==='append'
    name.value=name.disabled?projectName:newName
    refresh()
  }
  name.oninput=()=>{newName=name.value;refresh()}
  $('musicBack').onclick=()=>musicHome(state)
  confirm.onclick=()=>{
    const append=mode.value==='append'
    const b=musicBudget(rows,append)
    if(confirm.disabled||b.error||!b.selected.length||!name.value.trim()) return
    return importMusic(state,b.selected,append,append?projectName:name.value.trim())
  }
  mode.onchange()
}

async function importMusic(state,selected,append,name) {
  return withProgress('Nhập bản thu',async()=>{
    const prior=append?projectTracks():[], next=[]
    const labelsBySong=new Map()
    try {
      for(const item of selected) {
        const {file,audio,title,target}=item
        $('loading').textContent='Đang nhập '+(next.length+1)+' / '+selected.length+' · '+file.name
        const {audio:actual,buffer}=await inspectMusic(file)
        if(actual!==audio||buffer.duration!==item.duration||await storeFile(file)!==audio)
          throw Error('Tệp đã thay đổi. Hãy kiểm tra lại trước khi nhập.')
        const id=target==='first'?next[0].song:target
        const group=state.byId.get(id)
        const parent=id&&prior.concat(next).find(t=>t.song===id&&t.master)
        const rec=newRecord(parent||null,audio,file.size)
        if(id) {
          rec.song=id
          if(!parent) {
            const base=leadRecord(group)
            rec.title=base.title
            rec.artist=base.artist
          }
          if(!labelsBySong.has(id)) {
            const rows=group?musicRows(group):next.filter(t=>t.song===id)
            labelsBySong.set(id,new Set(rows.map(t=>musicKey(t.label))))
          }
          const used=labelsBySong.get(id)
          let n=(group?group.count:1)+1
          while(used.has('v'+n)) n++
          rec.label='V'+n
          used.add('v'+n)
        }
        next.push({...rec,buffer,d:buffer.duration,filename:file.name,n:title,t:theme,
          type:file.name.split('.').pop().toUpperCase()})
      }
      const doc=manifest(prior.concat(next),next[0],name,0)
      await rpc('musicCommit',{active:state.active,append,doc})
    } catch(e) {
      await rpc('musicAbort').catch(()=>{})
      throw e
    }
    // Until autosave succeeds, the original editor, its selection and every review are untouched.
    restoring=true
    try {
      if(!append) releaseImages()
      tracks.splice(0,tracks.length-3,...prior,...next)
      projectName=name
      $('filter').value=''
      select(prior.length)
      revision=0
      lastDraftOK=true
      draftState('Đã lưu nháp')
    } finally {restoring=false}
    note('Đã nhập '+next.length+' bản thu vào '+name+'.')
  })
}

// Exercise the actual dialog and native bridge in the disposable second profile.
async function testMusicHistory() {
  const state=await showMusic()
  const song=state.songs[0]
  if(state.songs.length!==1 || song.count!==2 || song.videos.length!==3 ||
     !song.flags.posted || !song.flags.sameFile || song.flags.sameTitle)
    throw Error('Wrong grouping in the restored music library')
  $('musicSearch').value='BAI THU CO DAU'
  $('musicSearch').oninput()
  if(all('#musicList button').length!==1) throw Error('Vietnamese search failed')
  const probe=[
    {flags:{all:true},codes:['cccc0384eeee'],search:'nghe si\ndem mua ha 0231\ndu an 009'},
    {flags:{all:true},codes:['bbbb1234aaaa'],search:'nghe si\ndem mua ha 0384\ndu an 012'}
  ]
  if(findMusic(probe,'all','nghệ sĩ đêm mùa hạ 0384').length!==1 ||
     findMusic(probe,'all','cccc0384')[0]!==probe[0] ||
     findMusic([song],'all',song.song.slice(0,8))[0]!==song) throw Error('Unexpected ID or title match')
  const posted=song.videos.find(v=>v.logs.youtube)
  await openMusicLog(posted.key,'youtube')
  if(!plan.open || !$('planAudit').open || rel.video.exportId!==posted.key ||
     rel.state!=='posted'||all('#planLog details').length!==6) throw Error('Wrong publishing log')
  closePlan()
  const item=song.versions.find(t=>!t.master)
  await openMusicRecord(item,true)
  if(tr().id!==item.id || tr().master || !$('master') || $('master').checked)
    throw Error('Wrong draft or version selected')
}

async function testMusicImport() {
  const state=await showMusic()
  if(state.songs.length) throw Error('Library crossed workspace boundary')
  const a=silentTestFile('Đêm thử.wav'), b=silentTestFile('Dem thu.wav',32000)
  const files=[a,silentTestFile('Đổi tên.wav'),b,new File(['bad'],'Hỏng.wav')]
  let items=await previewMusic(state,files)
  if(!items[0].selected||items.slice(1).some(r=>r.selected)||!items[1].warning.includes('Trùng tệp')||
      !items[2].warning.includes('Trùng tên')||!items[3].error) throw Error('Unsafe import defaults')
  $('musicBack').click()
  if((await rpc('recent')).length||projectTracks().length) throw Error('Cancelled preview wrote a project')
  items=await previewMusic(state,files)
  const choice=all('#musicPreview select')[2]
  choice.value='first'
  choice.onchange()
  all('#musicPreview input')[2].click()
  $('musicName').value='Thư viện thử'
  await $('musicConfirm').onclick()
  if(projectTracks().length!==2 || !tr().master || tracks[1].master || tr().song!==tracks[1].song ||
     tracks[1].label!=='V2') throw Error('New batch failed: '+$('dialogbody').textContent)
  const home=await showMusic()
  const original=JSON.stringify(manifest())
  const changedFile=await previewMusic(home,[silentTestFile('Tệp mới.wav',22050)])
  // Same duration, different bytes. A time/size-only check would miss this.
  const altered=await changedFile[0].file.arrayBuffer()
  new DataView(altered).setUint32(28,44102,true)
  changedFile[0].file=new File([altered],'Tệp mới.wav')
  await $('musicConfirm').onclick()
  if(!$('problem') || !$('problem').textContent.includes('Tệp đã thay đổi') || JSON.stringify(manifest())!==original || (await rpc('recent'))[0].count!==2)
    throw Error('Changed file replaced the open project')
  const again=await showMusic()
  const batch=await previewMusic(again,[silentTestFile('Bản khác.wav',48000),silentTestFile('Dem thu.wav',22050)])
  if(!batch[0].selected||batch[1].selected||$('musicMode').value!=='append') throw Error('Catalog check failed')
  const version=all('#musicPreview select')[0]
  version.value=tr().song
  version.onchange()
  all('#musicPreview input')[1].click()
  await $('musicConfirm').onclick()
  const check=await showMusic()
  if(projectTracks().length!==4 || check.songs.length!==2 || !check.songs.every(s=>s.flags.sameTitle) ||
     tr().label!=='V3'||tr().master||!$('musicDetail').querySelector('select'))
    throw Error('Append or distinct same-title song failed')
  $('modal').close()
}
