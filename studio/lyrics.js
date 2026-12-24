// S15 editor operates on an isolated cue draft. Existing playback and renderer
// share the same absolute master milliseconds; no audio or lyrics synthesized.
function lyricLimit(seconds){return Math.min(1800000,Math.round(seconds*1000))}
function lyricRows(raw,seconds){
  const input=raw.replace(/^\uFEFF/,'').replace(/\r\n?/g,'\n')
  if(!input.trim())return []
  if(input.split('\n').some(r=>/^\s*\[(?:\d+[:.]|(?:offset|ar|al|ti|au|length|by|re|ve|tool|id|language):)/i.test(r)))
    return parseLRC(input,seconds).map(([time,text])=>({time,text}))
  const lines=input.split('\n').map(s=>s.trim()).filter(Boolean)
  if(lines.length>1000||lines.some(s=>s.length>300))throw Error('Tối đa 1.000 dòng, 300 ký tự mỗi dòng.')
  return lines.map(text=>({time:null,text}))
}
function lyricValidate(rows,max){
  if(rows.length>1000)throw Error('Tối đa 1.000 dòng.')
  let previous=-1
  return rows.map((r,i)=>{
    if(typeof r.text!=='string'||r.text.length>300||/[\r\n]/.test(r.text))throw Error('Dòng '+(i+1)+' vượt 300 ký tự hoặc có xuống dòng.')
    if(!Number.isInteger(r.time)||r.time<0||r.time>max)throw Error('Dòng '+(i+1)+' chưa có mốc hợp lệ.')
    if(r.time<=previous)throw Error('Dòng '+(i+1)+' phải sau dòng trước, không trùng mốc.')
    previous=r.time
    return [r.time,r.text]
  })
}
function lyricShift(rows,delta,max,start=0){
  if(!Number.isInteger(delta))throw Error('Độ dịch phải là số mili giây.')
  const shifted=rows.map((r,i)=>({...r,time:i>=start&&r.time!==null?r.time+delta:r.time}))
  let prev=-1
  for(const r of shifted){
    if(r.time===null)continue
    if(r.time<0||r.time>max||r.time<=prev)throw Error('Dịch mốc sẽ vượt thời lượng hoặc làm trùng/đảo mốc.')
    prev=r.time
  }
  return shifted
}
function lyricAt(rows,ms){
  let active=-1,best=-1
  rows.forEach((r,i)=>{if(r.time!==null&&r.time<=ms&&r.time>=best){active=i;best=r.time}})
  return active
}
function lyricClamp(rows,i,time,max){
  // Bound marker by nearest timed neighbors, leaving untimed rows intact.
  let lo=0,hi=max
  for(let j=i-1;j>=0;j--)if(rows[j].time!==null){lo=rows[j].time+1;break}
  for(let j=i+1;j<rows.length;j++)if(rows[j].time!==null){hi=rows[j].time-1;break}
  if(hi<lo)throw Error('Không còn khoảng trống giữa hai mốc.')
  return Math.max(lo,Math.min(hi,Math.round(time)))
}
function lyricDistribute(rows,max){
  return rows.map((r,i)=>({...r,time:Math.floor(i*max/rows.length)}))
}
function showLyricsEditor(){
  if(!tr().buffer||busy||importing||projectBusy)return
  stop()
  const target=tr(), max=lyricLimit(dur())
  let rows=design().cues.map(([time,text])=>({time,text})),selected=rows.length?0:-1,active=-2,alive=true,anim=0,drag=null,starting=false
  const history=[]
  dialog('Lyrics Studio · S15',
    '<div class="lyrEditor"><div class="lyrTransport"><button id="lyrPlay" class="primary">Phát</button><button id="lyrBack" class="outline">− 1s</button><button id="lyrForward" class="outline">+ 1s</button><span id="lyrClock"></span><button id="lyrTap" class="primary">Tap-to-Sync · T</button></div>'+
    '<div class="lyrMonitor"><small id="lyrNow">Chưa có lời tại playhead</small><div id="lyrPreview"></div><small id="lyrNext"></small></div>'+
    '<div id="lyrTimeline" class="lyrTimeline" tabindex="0" aria-label="Timeline lời; bấm để tua, kéo mốc để chỉnh"><canvas id="lyrWave" width="1600" height="54"></canvas><div id="lyrMarkers"></div><div id="lyrHead"></div></div>'+
    '<div class="lyrScale"><span>00:00</span><span id="lyrEnd"></span></div>'+
    '<div class="lyrToolbar"><button id="lyrImport" class="outline">Nhập LRC / TXT</button><button id="lyrPasteToggle" class="outline">Dán lời</button><button id="lyrAdd" class="outline">+ Dòng</button><button id="lyrBlank" class="outline">+ Mốc ẩn</button><button id="lyrUndo" class="outline">Hoàn tác</button><input id="lyrFile" type="file" accept=".txt,.lrc" hidden></div>'+
    '<div id="lyrPasteBox" hidden><textarea id="lyrPaste" aria-label="Dán văn bản hoặc LRC" placeholder="Dán lời dạng văn bản hoặc [00:12.500] Nội dung"></textarea><div class="actions"><button id="lyrReplace" class="outline">Thay nội dung nháp</button><button id="lyrAppend" class="outline">Thêm cuối</button></div></div>'+
    '<div class="lyrTableHead"><span>Mốc (giây)</span><span>Lời / phụ đề</span><span></span></div><div id="lyrRows" class="lyrRows"></div>'+
    '<div class="lyrTools"><button id="lyrDistribute" class="outline">Chia đều (chỉ lời chưa sync)</button><label>Dịch (ms)<input type="number" step="10" id="lyrShiftValue" value="100"></label><button id="lyrShiftAll" class="outline">Toàn bộ</button><button id="lyrShiftFrom" class="outline">Từ dòng chọn</button><button id="lyrClear" class="remove">Xóa tất cả</button></div>'+
    '<div class="row spread"><small class="sub" id="lyrCount"></small><small class="sub">T: gắn mốc & chọn dòng tiếp · kéo mốc để sửa</small></div><div id="lyrMessage" class="warning" role="status"></div>'+
    '<div class="actions lined"><button id="lyrCancel" class="outline">Hủy</button><button id="lyrApply" class="primary">Áp dụng lời</button></div></div>')
  const modalNode=$('modal');modalNode.classList.add('lyricsWide')
  const root=$('lyrTimeline'), listNode=$('lyrRows'), marks=$('lyrMarkers')
  const current=()=>Math.round(Math.max(0,Math.min(dur(),playing&&ctx?ctx.currentTime-stamp:pos))*1000)
  const msg=t=>$('lyrMessage').textContent=t
  const snapshot=()=>{history.push({rows:copyData(rows),selected});if(history.length>50)history.shift();$('lyrUndo').disabled=false}
  function safe(fn){try{fn();refresh()}catch(e){msg(e.message)}}
  function validate(){
    $('lyrCount').textContent=rows.length+' dòng · '+rows.filter(r=>r.time!==null).length+' đã gắn mốc'
    $('lyrUndo').disabled=!history.length
    $('lyrTap').disabled=selected<0||selected>=rows.length
    try{lyricValidate(rows,max);$('lyrApply').disabled=false;msg('')}catch(e){$('lyrApply').disabled=true;msg(e.message)}
  }
  function renderMarks(){
    marks.textContent=''
    rows.forEach((r,i)=>{
      if(r.time===null||!Number.isFinite(r.time)||r.time<0||r.time>max)return
      const m=document.createElement('button');m.className='lyrMark'+(i===selected?' selected':'')+(r.text?'':' blank')
      m.dataset.row=i;m.style.left=(r.time/Math.max(1,max)*100)+'%';m.title=sec(r.time)+'s · '+(r.text||'Ẩn dòng');m.setAttribute('aria-label',m.title)
      m.onclick=e=>{e.stopPropagation()}
      marks.append(m)
    })
  }
  function paintSelection(scroll=false){
    all('#lyrRows .lyrRow').forEach((el,i)=>el.classList.toggle('selected',i===selected))
    if(scroll&&selected>=0){const el=listNode.children[selected];if(el)el.scrollIntoView({block:'nearest'})}
    renderMarks();validate();active=-2;drawEditor()
  }
  function refresh(scroll=false){
    listNode.textContent=''
    rows.forEach((r,i)=>{
      const row=document.createElement('div');row.className='lyrRow';row.dataset.row=i
      const time=document.createElement('input');time.type='number';time.min='0';time.max=sec(max);time.step='.001';time.value=r.time===null?'':sec(r.time);time.placeholder='—';time.setAttribute('aria-label','Mốc giây dòng '+(i+1))
      const words=document.createElement('input');words.value=r.text;words.maxLength=300;words.placeholder='Ẩn dòng trước';words.setAttribute('aria-label','Nội dung dòng '+(i+1))
      const actions=document.createElement('div');actions.className='lyrRowActions'
      button(actions,'Tua',()=>{selected=i;stop();if(r.time!==null)seek(r.time/1000);paintSelection(true)},'outline').title='Tua tới dòng'
      button(actions,'×',()=>{snapshot();rows.splice(i,1);selected=Math.min(i,rows.length-1);refresh(true)},'remove').title='Xóa dòng'
      for(const el of [time,words]){
        el.onfocus=()=>{selected=i;paintSelection()}
        el.onchange=()=>{snapshot();if(el===time){r.time=time.value===''?null:Math.round(Number(time.value)*1000);if(!Number.isFinite(r.time))r.time=null}else r.text=words.value;time.value=r.time===null?'':sec(r.time);paintSelection()}
      }
      row.append(time,words,actions);listNode.append(row)
    })
    paintSelection(scroll)
  }
  function drawEditor(){
    if(!alive||!root.isConnected)return
    const ms=current(),idx=lyricAt(rows,ms)
    $('lyrHead').style.left=(ms/Math.max(1,max)*100)+'%'
    $('lyrClock').textContent=sec(ms)+' / '+sec(max)+' s'
    $('lyrPlay').textContent=playing?'Tạm dừng':'Phát'
    if(idx!==active){
      active=idx
      $('lyrNow').textContent=idx<0?'Chưa có lời tại playhead':'Dòng '+(idx+1)+(rows[idx].text?'':' · ẩn')
      $('lyrPreview').textContent=idx<0?'':rows[idx].text
      $('lyrNext').textContent=idx+1<rows.length?'Kế tiếp: '+(rows[idx+1].text||'Ẩn lời'):'Hết lời'
      all('#lyrRows .lyrRow').forEach((r,i)=>r.classList.toggle('active',i===idx))
    }
  }
  function step(){if(!alive||!root.isConnected)return;drawEditor();anim=requestAnimationFrame(step)}
  function tap(){
    if(selected<0||selected>=rows.length)return
    try{const now=current();const clamped=lyricClamp(rows,selected,now,max)
      if(clamped!==now)throw Error('Playhead phải ở giữa mốc trước và sau.')
      snapshot();rows[selected].time=now;selected=Math.min(selected+1,rows.length-1);refresh(true)
    }catch(e){msg(e.message)}
  }
  function add(blank){
    if(rows.length>=1000){msg('Đã đủ 1.000 dòng.');return}
    const i=selected<0?rows.length:selected+1
    snapshot();rows.splice(i,0,{time:null,text:blank?'':'Lời mới'});selected=i;refresh(true)
    if(blank)tap()
    else listNode.children[selected].children[1].select()
  }
  function importRaw(raw,append=false){
    const next=lyricRows(raw,dur()),result=append?rows.concat(next):next
    if(result.length>1000)throw Error('Tối đa 1.000 dòng.')
    snapshot();selected=append?rows.length:0;rows=result;selected=Math.min(selected,rows.length-1);$('lyrPasteBox').hidden=true;refresh(true)
  }
  $('lyrPlay').onclick=async()=>{if(playing){stop();draw();drawEditor();return}
    if(starting)return;starting=true;try{await startPlay();if(!alive)stop()}finally{starting=false}}
  $('lyrBack').onclick=()=>{seek(pos-1);drawEditor()}
  $('lyrForward').onclick=()=>{seek(pos+1);drawEditor()}
  $('lyrTap').onclick=tap
  $('lyrAdd').onclick=()=>add(false);$('lyrBlank').onclick=()=>add(true)
  $('lyrUndo').onclick=()=>{if(history.length){({rows,selected}=history.pop());refresh(true)}}
  $('lyrPasteToggle').onclick=()=>{$('lyrPasteBox').hidden=!$('lyrPasteBox').hidden;if(!$('lyrPasteBox').hidden)$('lyrPaste').focus()}
  $('lyrReplace').onclick=()=>{try{importRaw($('lyrPaste').value)}catch(e){msg(e.message)}}
  $('lyrAppend').onclick=()=>{try{importRaw($('lyrPaste').value,true)}catch(e){msg(e.message)}}
  $('lyrImport').onclick=()=>$('lyrFile').click()
  $('lyrFile').onchange=async e=>{const f=e.target.files[0];e.target.value='';if(!f)return
    try{if(f.size>1024*1024)throw Error('Tệp tối đa 1 MB.');const raw=new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer());if(alive&&root.isConnected)importRaw(raw)}
    catch(err){if(alive&&root.isConnected)msg(err.message)}}
  $('lyrDistribute').onclick=()=>safe(()=>{if(rows.some(r=>r.time!==null))throw Error('Chia đều chỉ dùng khi tất cả dòng chưa có mốc.');if(rows.length>max+1)throw Error('Bản thu quá ngắn.');snapshot();rows=lyricDistribute(rows,max)})
  function shift(start){try{const field=$('lyrShiftValue');if(field.value.trim()===''||!Number.isInteger(Number(field.value)))throw Error('Nhập số mili giây nguyên.');const next=lyricShift(rows,Number(field.value),max,start);snapshot();rows=next;refresh(true)}catch(e){msg(e.message)}}
  $('lyrShiftAll').onclick=()=>shift(0);$('lyrShiftFrom').onclick=()=>{if(selected>=0)shift(selected)}
  $('lyrClear').onclick=()=>{snapshot();rows=[];selected=-1;refresh()}
  const timelineMs=e=>Math.round(Math.max(0,Math.min(1,(e.clientX-root.getBoundingClientRect().left)/root.getBoundingClientRect().width))*max)
  root.onpointerdown=e=>{
    if(e.button!==0)return
    stop();const marker=e.target.closest('.lyrMark')
    if(!marker){seek(timelineMs(e)/1000);drawEditor();return}
    selected=Number(marker.dataset.row);drag={i:selected,old:rows[selected].time,id:e.pointerId,x:e.clientX,moved:false};root.setPointerCapture(e.pointerId)
    paintSelection(true);e.preventDefault()
  }
  root.onpointermove=e=>{
    if(!drag||drag.id!==e.pointerId||(!drag.moved&&Math.abs(e.clientX-drag.x)<2))return
    try{const proposed=lyricClamp(rows,drag.i,timelineMs(e),max);if(!drag.moved){snapshot();drag.moved=true}
      rows[drag.i].time=proposed;listNode.children[drag.i].children[0].value=sec(proposed);seek(proposed/1000);paintSelection()
    }catch(err){msg(err.message)}
  }
  root.onpointerup=root.onpointercancel=root.onlostpointercapture=e=>{
    if(!drag||drag.id!==e.pointerId)return
    const d=drag;drag=null
    if(e.type!=='pointerup'){rows[d.i].time=d.old;if(d.moved)history.pop();refresh(true)}
    else {seek(rows[d.i].time/1000);paintSelection(true)}
  }
  function keys(e){if(!alive||!root.isConnected)return;if(e.code==='KeyT'&&!['INPUT','TEXTAREA','SELECT'].includes(e.target.tagName)){e.preventDefault();e.stopPropagation();tap()}}
  function finish(){if(!alive)return;alive=false;cancelAnimationFrame(anim);stop();document.removeEventListener('keydown',keys,true);modalNode.removeEventListener('close',onClose);modalNode.classList.remove('lyricsWide');draw()}
  function onClose(){if(!modalNode.open)finish()}
  modalNode.addEventListener('close',onClose);document.addEventListener('keydown',keys,true)
  $('lyrCancel').onclick=()=>{finish();modalNode.close()}
  $('lyrApply').onclick=()=>{try{if(tr()!==target)throw Error('Bản thu đã thay đổi.');const cues=lyricValidate(rows,max);design().cues=cues;selectedLayer='caption';finish();modalNode.close();syncMV();repaintMV()}catch(e){msg(e.message)}}
  const a=$('lyrWave').getContext('2d');a.fillStyle='#607b95'
  for(let i=0;i<1600;i++){const h=Math.max(1,Math.round(46*Math.max(peaks[i*2]||0,peaks[i*2+1]||0)));a.fillRect(i,(54-h)/2,1,h)}
  $('lyrEnd').textContent=clock(max/1000);refresh();step()
}
function initLyricsEditor(){
  $('editLyrics').onclick=showLyricsEditor
  $('designerLyrics').onclick=showLyricsEditor
}

// Executed in the packaged EXE with the existing one-second PCM silence fixture.
async function testLyricsEditor(){
  const saved=JSON.stringify(design().cues)
  openDesigner(true);designerSelect('caption');$('designerLyrics').click()
  $('lyrPasteToggle').click();$('lyrPaste').value='Kiểm thử có dấu\nDòng thử';$('lyrReplace').click()
  if(!$('lyrApply').disabled||all('.lyrRow').length!==2)throw Error('Untimed lyrics draft')
  seek(.213);$('lyrTap').click();seek(.713);$('lyrTap').click()
  const words=all('.lyrRow')[1].children[1];words.value='';words.dispatchEvent(new Event('change'))
  $('lyrShiftValue').value='20';$('lyrShiftAll').click()
  if(all('.lyrRow')[0].children[0].value!=='0.233'||all('.lyrRow')[1].children[0].value!=='0.733'||$('lyrApply').disabled)throw Error('Tap/shift mismatch')
  $('lyrShiftValue').value='1000';$('lyrShiftAll').click()
  if(all('.lyrRow')[0].children[0].value!=='0.233')throw Error('Invalid shift modified draft')
  const field=all('.lyrRow')[1].children[0];field.value='.233';field.dispatchEvent(new Event('change'))
  if(!$('lyrApply').disabled)throw Error('Duplicate cue accepted')
  $('lyrUndo').click()
  if($('lyrApply').disabled)throw Error('Undo failed')
  if(JSON.stringify(design().cues)!==saved)throw Error('Draft leaked to project')
  $('lyrCancel').click()
  if(JSON.stringify(design().cues)!==saved)throw Error('Cancel changed project')
  // Import UTF-8 LRC with offset and blank cue, then shift using the real editor.
  $('designerLyrics').click()
  await $('lyrFile').onchange({target:{files:[new File(['\uFEFF[offset:+20]\r\n[00:00.193] Kiểm thử có dấu\r\n[00:00.693]'],'Lời kiểm thử.lrc',{type:'text/plain'})],value:''}})
  if(all('.lyrRow')[0].children[0].value!=='0.213')throw Error('LRC file offset '+all('.lyrRow')[0].children[0].value+' '+$('lyrMessage').textContent)
  $('lyrShiftValue').value='20';$('lyrShiftAll').click()
  seek(.5);await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))
  if($('lyrPreview').textContent!=='Kiểm thử có dấu'||all('.lyrMark').length!==2)throw Error('Draft live preview')
  seek(.8);await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))
  if($('lyrPreview').textContent!=='')throw Error('Blank cue not previewed')
  $('lyrApply').click()
  if(JSON.stringify(design().cues)!==JSON.stringify([[233,'Kiểm thử có dấu'],[733,'']])||labelFor('caption',.232)!==''||labelFor('caption',.233)!=='Kiểm thử có dấu'||labelFor('caption',.733)!=='')throw Error('Applied cue timing')
  if(!await flushDraft())throw Error('Lyrics draft save')
  $('designerLyrics').click()
  if(all('.lyrRow')[0].children[0].value!=='0.233')throw Error('Lyrics reopen')
  $('lyrCancel').click();openDesigner(false)
}
