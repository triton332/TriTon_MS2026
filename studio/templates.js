// S17: templates are visual-only recipes, never project or media records.
const tplGenres=[
 ['Ballad · Ivory Night','Ballad',1,'silk',0,'rise','#fff5dc','#d6b78a',0,0],
 ['Bolero · Golden Memory','Bolero',0,'smooth',1,'fade','#fff2b3','#d29c36',0,1],
 ['Pop · Rose Lights','Pop',2,'particle',3,'pop','#ffe5e5','#e4a5cc',1,3],
 ['EDM · Neon Pulse','EDM',1,'mirror',2,'wide','#65f4ef','#9e71ff',2,4],
 ['Acoustic · Warm Grain','Acoustic',0,'minimal',5,'breathe','#fff8e8','#b2d0b4',1,2],
 ['Cinematic · Silver Horizon','Cinematic',1,'aurora',0,'drift','#e9eaf5','#a9adce',3,1],
 ['LYRAVONA · Signature','Brand',1,'orbital',0,'fade','#f4f4f9','#7664db',3,1],
 ['Reels · Modern Focus','Social',2,'dual',2,'pop','#e5edf2','#c1f57c',2,3]
]
const tplKeys=['title','artist','caption']
function templateBuiltins(){
 return tplGenres.map(([name,genre,theme,viz,style,motion,primary,secondary,arrangement,legacy])=>{
  const d=defaultDesign(legacy), v={...vizDefault(viz),primary,secondary}
  const coords=[
   [[500,480,500,355,500,885],[500,465,500,389,500,840],[500,440,500,389,500,800]],
   [[340,420,340,300,500,880],[500,415,500,330,500,835],[500,380,500,300,500,790]],
   [[500,320,500,205,500,895],[500,325,500,240,500,835],[500,300,500,228,500,790]],
   [[500,580,500,460,500,900],[500,575,500,490,500,850],[500,550,500,480,500,790]]
  ][arrangement]
  d.layouts.forEach((layout,i)=>{
   for(let j=0;j<3;j++){
    const k=tplKeys[j];Object.assign(layout[k],{x:coords[i][j*2],y:coords[i][j*2+1],size:k==='title'?(i?94:82):k==='artist'?(i?32:26):(i?52:37)})
   }
  })
  v.y=arrangement===3?30:arrangement===2?63:70
  v.size=arrangement===3?35:arrangement===2?72:62
  v.height=arrangement===2?90:65
  v.glow=genre==='EDM'?65:genre==='Brand'?25:12
  const title={...typePreset(style),fill:primary,second:secondary,gradient:genre!=='Acoustic',motion,ms:genre==='EDM'?330:800,strength:75}
  const artist={...typePreset(5),fill:secondary,motion:'fade',ms:550,strength:80}
  const caption={...typePreset(4),motion:'fade',ms:250,strength:45}
  return {genre,doc:{format:'TriTonTemplate/1',name,look:{preset:legacy,motion:genre==='EDM'?3:genre==='Acoustic'?0:1,logo:0,layouts:d.layouts,typography:{version:1,layers:{title,artist,caption}},visualizer:v},settings:{theme,tint:0,mode:v.source==='wave'?0:1,amp:65}}}
 })
}
function currentTemplate(name){
 const d=design(),o=options()
 return copyData({format:'TriTonTemplate/1',name,look:{preset:d.preset,motion:d.motion,logo:d.logo,layouts:d.layouts,typography:d.typography||null,visualizer:d.visualizer||null},settings:{theme:o.theme,tint:o.tint,mode:o.mode,amp:o.amp}})
}
function brandedTemplate(doc,primary,secondary){
 const t=copyData(doc),l=t.look
 if(!l.typography)l.typography={version:1,layers:{}}
 for(const [k,p] of [['title',0],['artist',5],['caption',4]])if(!l.typography.layers[k])l.typography.layers[k]=typePreset(p)
 Object.assign(l.typography.layers.title,{fill:primary,second:secondary,gradient:true})
 Object.assign(l.typography.layers.artist,{fill:secondary,gradient:false})
 if(!l.visualizer)l.visualizer=vizDefault('minimal')
 Object.assign(l.visualizer,{primary,secondary,gradient:true})
 return t
}
function mergeTemplate(old,doc){
 const next=copyData(old),l=doc.look
 for(const key of ['preset','motion','logo','layouts'])next[key]=copyData(l[key])
 for(const key of ['typography','visualizer']){
  if(l[key])next[key]=copyData(l[key]);else delete next[key]
 }
 if((next.typography||next.visualizer)&&!next.composition)next.composition=defaultComposition()
 return next
}
function applyTemplate(doc,aspect=null){
 // Only styling fields are replaced. Cues, media, sequence, layer trims,
 // animation keyframes, output quality, song metadata and rights are untouched.
 stop()
 tr().design=mergeTemplate(design(),doc)
 const s=doc.settings
 setTheme(s.theme);tint=s.tint;mode=s.mode;$('amp').value=s.amp
 if(aspect!==null)$('aspect').selectedIndex=aspect
 list();settings();syncMV();changed()
 note('Đã áp dụng mẫu. Giữ nguyên media, lyric và timeline.')
}
function paintTemplate(canvas,doc,aspect){
 const H=heightsMV[aspect],W=1440,a=canvas.getContext('2d'),sc=canvas.width/W
 canvas.height=Math.round(H*sc);a.setTransform(sc,0,0,sc,0,0)
 const img=scenes[doc.settings.theme],iw=img.width||1440,ih=img.height||810
 const z=Math.max(W/iw,H/ih),w=iw*z,h=ih*z
 a.fillStyle='#141826';a.fillRect(0,0,W,H);a.drawImage(img,(W-w)/2,(H-h)/2,w,h)
 a.fillStyle='rgba(9,11,22,.28)';a.fillRect(0,0,W,H)
 const l=doc.look,sty=l.layouts[aspect]
 if(l.visualizer)drawAdvancedVisualizer(a,l.visualizer,vizSample(),H)
 for(const [k,text] of [['title','Ánh sáng lặng lẽ'],['artist','LYRAVONA STORIES'],['caption','Lời minh họa tiếng Việt']]){
  const row=l.typography?.layers[k]||{...typePreset(k==='caption'?4:0),fill:inks[sty[k].ink],font:sty[k].font}
  paintAdvancedWords(a,sty[k],row,text,H,sc)
 }
}
async function showTemplates(){
 if(!tr().buffer||busy||importing||projectBusy)return
 stop();const target=tr(), built=templateBuiltins()
 dialog('MV Template Library · S17',
  '<div class="tplEditor"><div class="tplToolbar"><label>Thể loại<select id="tplFilter"><option value="all">Tất cả mẫu</option><option value="mine">Mẫu của Anh</option></select></label><label>Tỷ lệ xem trước<select id="tplAspect"><option>16:9 · YouTube</option><option>4:5 · Facebook</option><option>9:16 · Reels</option></select></label><button id="tplImport" class="outline">Nhập mẫu</button></div>'+
  '<div class="tplBody"><div id="tplGrid" class="tplGrid"></div><div class="tplDetail"><div class="tplPreview"><canvas id="tplPreview" width="460"></canvas></div><strong id="tplName"></strong><small id="tplInfo" class="sub"></small>'+
  '<div class="tplBrand"><strong>Brand Kit · LYRAVONA Stories</strong><label class="row"><input id="tplBrand" type="checkbox"> Phối màu thương hiệu</label><div class="row"><label>Màu chính <span id="tplPrimaryHex">#f4f4f9</span><input id="tplPrimary" type="color" value="#f4f4f9"></label><label>Accent <span id="tplSecondaryHex">#7664db</span><input id="tplSecondary" type="color" value="#7664db"></label></div><small class="sub">Giữ logo và tên nghệ sĩ hiện tại. Chỉ phối màu chữ và visualizer.</small></div>'+
  '<label class="row"><input type="checkbox" id="tplSetAspect"> Đổi tỷ lệ dự án theo mẫu xem trước</label><button id="tplApply" class="primary">Áp dụng mẫu</button><div class="row"><button id="tplExport" class="outline">Xuất mẫu</button><button id="tplDelete" class="remove" hidden>Xóa mẫu</button></div></div></div>'+
  '<div class="tplSave"><label>Lưu thiết kế hiện tại<input id="tplSaveName" maxlength="60" placeholder="Tên mẫu cá nhân"></label><button id="tplSave" class="outline">Lưu mẫu riêng</button></div><small class="sub">Chỉ thay bố cục chữ, typography, visualizer và phong cách nền mặc định. Giữ media, cue, lớp, keyframe và chất lượng xuất. Thumbnail minh họa; xem MV thật sau áp dụng.</small><div id="tplStatus" role="status" class="warning"></div></div>')
 const modalNode=$('modal');modalNode.classList.add('tplWide')
 const gridNode=$('tplGrid'),alive=()=>$('tplGrid')===gridNode&&modalNode.open&&target===tr()
 let mine=[],selected=built[0],pending=false
 for(const {genre} of built)$('tplFilter').add(new Option(genre,genre))
 $('tplAspect').selectedIndex=aspectNo()
 function effective(){return $('tplBrand').checked?brandedTemplate(selected.doc,$('tplPrimary').value,$('tplSecondary').value):copyData(selected.doc)}
 function preview(){
  const d=effective(),l=d.look
  $('tplPrimaryHex').textContent=$('tplPrimary').value;$('tplSecondaryHex').textContent=$('tplSecondary').value
  $('tplName').textContent=d.name
  $('tplInfo').textContent=(l.visualizer?vizRegistry.find(v=>v[0]===l.visualizer.style)[1]:'Visualizer cũ')+' · '+formats[$('tplAspect').selectedIndex]
  $('tplDelete').hidden=selected.genre!=='mine'
  paintTemplate($('tplPreview'),d,$('tplAspect').selectedIndex)
 }
 function grid(){
  const f=$('tplFilter').value,rows=built.concat(mine.map(doc=>({genre:'mine',doc}))).filter(r=>f==='all'||r.genre===f)
  if(!rows.some(r=>r.genre===selected.genre&&r.doc.name===selected.doc.name)&&rows.length)selected=rows[0]
  const box=$('tplGrid');box.textContent=''
  if(!rows.length){box.textContent='Chưa có mẫu riêng. Lưu thiết kế bên dưới hoặc nhập tệp mẫu.';selected=built[0]}
  for(const row of rows){
   const b=button(box,'',()=>{selected=row;grid()},'tplCard')
   b.setAttribute('aria-pressed',String(row.genre===selected.genre&&row.doc.name===selected.doc.name))
   const c=document.createElement('canvas');c.width=250;paintTemplate(c,row.doc,0)
   const label=document.createElement('span');label.textContent=row.doc.name;b.append(c,label)
  }
  preview()
 }
 async function task(fn){
  if(pending||!alive())return
  pending=true;for(const id of ['tplApply','tplImport','tplSave','tplExport','tplDelete'])$(id).disabled=true
  try{await fn()}catch(e){if(alive())$('tplStatus').textContent=e.message}
  finally{pending=false;if(alive())for(const id of ['tplApply','tplImport','tplSave','tplExport','tplDelete'])$(id).disabled=false}
 }
 $('tplFilter').onchange=grid;$('tplAspect').onchange=preview
 for(const id of ['tplBrand','tplPrimary','tplSecondary'])$(id).oninput=preview
 $('tplApply').onclick=()=>task(async()=>{
  const d=effective(),a=$('tplSetAspect').checked?$('tplAspect').selectedIndex:null
  await rpc('templateValidate',d);if(!alive())return
  modalNode.close();applyTemplate(d,a)
 })
 $('tplSave').onclick=()=>task(async()=>{
  const doc=currentTemplate($('tplSaveName').value.trim());const rows=await rpc('templateSave',doc)
  if(!alive())return;mine=rows;selected={genre:'mine',doc};$('tplFilter').value='mine';$('tplSaveName').value='';grid();$('tplStatus').textContent='Đã lưu mẫu riêng.'
 })
 $('tplDelete').onclick=()=>task(async()=>{
  const rows=await rpc('templateDelete',selected.doc.name);if(!alive()||!rows)return
  mine=rows;selected=built[0];grid();$('tplStatus').textContent='Đã xóa mẫu (không ảnh hưởng dự án).'
 })
 $('tplImport').onclick=()=>task(async()=>{
  const rows=await rpc('templateImport');if(!alive()||!rows)return
  mine=rows;selected={genre:'mine',doc:rows[rows.length-1]};$('tplFilter').value='mine';grid();$('tplStatus').textContent='Đã nhập mẫu.'
 })
 $('tplExport').onclick=()=>task(async()=>{
  const ok=await rpc('templateExport',effective());if(alive()&&ok)$('tplStatus').textContent='Đã xuất tệp mẫu.'
 })
 grid()
 await task(async()=>{mine=await rpc('templateList');if(alive())grid()})
}
function initTemplates(){$('templateStudio').onclick=showTemplates}
async function testTemplates(){
 const target=tr(),before=copyData(design()),opts=options(),identity=target.audio,media=target.media,t=templateBuiltins()
 for(const {doc} of t)await rpc('templateValidate',doc)
 const branded=brandedTemplate(t[3].doc,'#f4f4f9','#7664db');await rpc('templateValidate',branded)
 const merged=mergeTemplate(before,branded)
 for(const key of ['cues','composition','sequence','animation'])if(JSON.stringify(merged[key])!==JSON.stringify(before[key]))throw Error('Template changed protected '+key)
 await showTemplates()
 if(all('#tplGrid button').length!==8)throw Error('Template registry')
 $('tplFilter').value='EDM';$('tplFilter').dispatchEvent(new Event('change'))
 $('tplBrand').checked=true;$('tplBrand').dispatchEvent(new Event('input'))
 $('tplApply').click()
 for(let i=0;i<80&&$('modal').open;i++)await new Promise(r=>setTimeout(r,25))
 if($('modal').open||target!==tr()||target.audio!==identity||target.media!==media||design().visualizer.style!=='mirror'||typeRow('title').fill!=='#f4f4f9')throw Error('Template failed to apply')
 for(const key of ['cues','composition','sequence','animation'])if(JSON.stringify(design()[key])!==JSON.stringify(before[key]))throw Error('Template altered '+key)
 if(options().aspect!==opts.aspect||options().res!==opts.res||options().fps!==opts.fps||options().rate!==opts.rate)throw Error('Template changed output')
 for(let i=0;i<3;i++){
  $('aspect').selectedIndex=i;const cfg=options();movieConfig(cfg);
  if(JSON.stringify(cfg.mv.typography)!==JSON.stringify(design().typography)||cfg.mv.visualizer.style!=='mirror'||cfg.mv.textAnchors.title[1]!==design().layouts[i].title.y)throw Error('Template export configuration');
 }
 $('aspect').selectedIndex=opts.aspect
 const saved=currentTemplate('Mẫu QA tiếng Việt')
 const rows=await rpc('templateSave',saved);if(rows.length!==1)throw Error('Template save')
 const reopened=await rpc('templateList');if(JSON.stringify(reopened[0])!==JSON.stringify(saved))throw Error('Template reopen')
 const again=await rpc('templateExport',saved);if(!again)throw Error('Template export')
 await rpc('templateDelete',saved.name)
 const imported=await rpc('templateImport');if(imported.length!==1||JSON.stringify(imported[0])!==JSON.stringify(saved))throw Error('Template import')
 await rpc('templateDelete',saved.name)
 // Restore pre-template S16 fixture for pixel-regression exports.
 target.design=before;apply(opts);settings();syncMV();changed()
}

// Separate disposable profile: actual S17 renderer output, while the original
// regression self-test remains unchanged and can verify its 3 reference films.
async function testTemplateExport(){
 await ready;await fontsReady
 await openFiles([silentTestFile('Mẫu MV im lặng.wav')])
 tr().title='KIỂM THỬ MẪU';tr().artist='LYRAVONA STORIES'
 design().cues=[[200,'Lời minh họa'],[800,'']]
 const doc=brandedTemplate(templateBuiltins()[3].doc,'#ff00ff','#00ffff')
 await rpc('templateValidate',doc)
 applyTemplate(doc,0);fps=30;$('res').selectedIndex=3;$('renderQuality').value='high';settings();changed()
 if(!await flushDraft())throw Error('Template draft failed')
 $('export').click();$('keepBuild').click();await exportVideo()
}
