// S14 registry and matching design-space geometry. No audio is synthesized.
const vizRegistry=[
  ['minimal','Minimal Wave','wave'],['smooth','Smooth Wave','wave'],['silk','Silk Wave','wave'],['piano','Piano Bars','wave'],
  ['frequency','Frequency Bars','spectrum'],['dual','Dual Spectrum','spectrum'],['neon','Neon Spectrum','spectrum'],['digital','Digital Pulse','spectrum'],
  ['circular','Circular Wave','wave'],['orbital','Orbital Spectrum','spectrum'],['aurora','Aurora Wave','wave'],['particle','Particle Wave','wave'],
  ['bass','Bass Pulse','spectrum'],['radial','Radial Bars','spectrum'],['energy','Energy Ring','spectrum'],['mirror','Mirror Spectrum','spectrum']
]
const vizGroups=['Classic & Elegant','Modern & Digital','Cinematic & Artistic','EDM & Dance']
const radialStyles=['circular','orbital','bass','radial','energy']
function vizDefault(style='minimal'){
  const row=vizRegistry.find(r=>r[0]===style), group=Math.floor(vizRegistry.indexOf(row)/4), radial=radialStyles.includes(style)
  const palette=[['#fff4d8','#d4d9ff'],['#65f4ef','#7d6cff'],['#c3b5ff','#ffb9d8'],['#d5ff74','#6de9ff']][group]
  return {version:1,style,source:row[2],primary:palette[0],secondary:palette[1],gradient:true,size:radial?48:70,height:100,x:50,y:radial?68:76,sensitivity:100,stroke:style==='minimal'?3:4,opacity:100,glow:group===0?0:group===1?55:35}
}
function vizGeometry(v,levels,H){
  const out=[],cx=1440*v.x/100,cy=H*v.y/100,W=1440*v.size/100,A=125*v.height/100*v.size/70,S=v.stroke*v.size/70,style=v.style
  const val=t=>{const k=Math.max(0,Math.min(153,t*153)),i=Math.floor(k),p=k-i;return Math.min(1,(levels[i]*(1-p)+levels[Math.min(153,i+1)]*p)/255*v.sensitivity/100)}
  const sm=t=>(val(t)*2+val(t-.018)+val(t+.018))/4,x=t=>cx+(t-.5)*W
  const add=(kind,coords,width,t,a=1)=>out.push([kind,coords,width,Math.max(0,Math.min(1,t)),a])
  const line=(points,width,t,a=1)=>add('line',points,Math.max(.6,width),t,a)
  const dot=(px,py,r,t,a=1)=>add('circle',[px,py,Math.max(.6,r)],0,t,a)
  const poly=(points,t,a)=>add('poly',points,0,t,a)
  const ring=(px,py,r,width,t,a=1)=>add('circle',[px,py,Math.max(.6,r)],Math.max(.6,width),t,a)
  const path=(n,fn,width,t,a=1)=>line(Array.from({length:n},(_,i)=>fn(i/(n-1))),width,t,a)
  const segmentPath=(pts,width,a=1)=>{for(let i=0;i<pts.length-1;i++)line(pts.slice(i,i+2),width,i/Math.max(1,pts.length-2),a)}
  const R=Math.min(W/2,Math.min(1440,H)*v.size/100*.50),r=R*.58
  const polar=(t,rr)=>{const z=t*2*Math.PI-Math.PI/2;return [cx+Math.cos(z)*rr,cy+Math.sin(z)*rr]}
  if(style==='minimal'){
    for(let i=0;i<77;i++){const t=i/76,h=2+val(t)*A;line([[x(t),cy-h/2],[x(t),cy+h/2]],S*.65,t)}
  } else if(style==='smooth'){
    segmentPath(Array.from({length:77},(_,i)=>[x(i/76),cy-(sm(i/76)-.12)*A]),S)
  } else if(style==='silk'){
    for(let j=0;j<3;j++)path(77,t=>[x(t),cy+Math.sin(t*Math.PI*4+j*.85)*sm(t)*A*.7+(j-1)*S*2],S*.65,j/2,.65+j*.12)
  } else if(['piano','frequency','dual','neon'].includes(style)){
    const n=style==='piano'?32:56
    for(let i=0;i<n;i++){
      const t=i/(n-1),h=2+val(t)*A,width=style!=='neon'?Math.max(S,W/(n-1)*(style==='piano'?.62:.30)):S*.72
      if(style==='dual'){line([[x(t),cy-3],[x(t),cy-3-h]],width,t);line([[x(t),cy+3],[x(t),cy+3+h*.64]],width,1-t,.76)}
      else if(style==='neon'){line([[x(t),cy+h*.25],[x(t),cy-h*.75]],width,t);dot(x(t),cy-h*.75,Math.max(S*.8,1),t)}
      else {line([[x(t),cy],[x(t),cy-h]],width,t);if(style==='piano')dot(x(t),cy-h,width*.5,t)}
    }
  } else if(style==='digital'){
    for(let i=0;i<40;i++){
      const t=i/39,count=1+Math.floor(val(t)*8),step=Math.max(3,A/9)
      for(let j=0;j<count;j++){const yy=cy-j*step,width=Math.max(S,W/39*.65);line([[x(t)-width/2,yy],[x(t)+width/2,yy]],step*.55,t,.55+.45*j/8)}
    }
  } else if(style==='circular'){
    segmentPath(Array.from({length:65},(_,i)=>polar(i/64,r+R*.35*val((i%64)/64)*v.height/100)),S)
  } else if(style==='orbital'){
    ring(cx,cy,r,S*.75,0,.7)
    for(let i=0;i<60;i++){const t=i/60,rr=r+R*.34*val(t)*v.height/100,p=polar(t,rr);dot(p[0],p[1],Math.max(1,S*.55+val(t)*S),t)}
  } else if(style==='aurora'){
    for(let j=0;j<3;j++){
      const top=Array.from({length:65},(_,i)=>[x(i/64),cy-sm(i/64)*A*(.55+j*.2)-S*(j+1)])
      const bottom=top.map((p,i)=>[p[0],cy+S*(j+1)+sm(i/64)*A*.22])
      poly(top.concat(bottom.reverse()),j/2,.16+.08*j);line(top,S*.6,j/2,.82)
    }
  } else if(style==='particle'){
    for(let i=0;i<54;i++){
      const t=i/53,h=val(t)*A
      for(const j of [-1,0,1])dot(x(t),cy+j*h*.65+Math.sin(t*Math.PI*6+j)*h*.20,S*(.45+val(t)*.65),t,j?.48:.95)
    }
  } else if(style==='bass'){
    let energy=0;for(let i=0;i<24;i++)energy+=val(i/154)/24
    for(let j=0;j<4;j++)ring(cx,cy,R*(.27+j*.16)+R*.19*energy*v.height/100,S*(1.3-j*.18),j/3,.94-j*.16)
  } else if(style==='radial'){
    for(let i=0;i<72;i++){const t=i/72;line([polar(t,r),polar(t,r+2+R*.38*val(t)*v.height/100)],S,t)}
  } else if(style==='energy'){
    ring(cx,cy,r*.77,S*.55,0,.45)
    for(let i=0;i<48;i++){const t=i/48,rr=r+R*.22*val(t)*v.height/100;line([polar(t,rr),polar(t+.014,rr)],S*2.1,t);const p=polar(t,rr);dot(p[0],p[1],S*.6,t)}
  } else if(style==='mirror'){
    const top=Array.from({length:77},(_,i)=>[x(i/76),cy-2-sm(i/76)*A])
    const bottom=Array.from({length:77},(_,i)=>[x(i/76),cy+2+sm(i/76)*A])
    poly(top.concat(bottom.slice().reverse()),.5,.18);segmentPath(top,S);segmentPath(bottom,S,.82)
  }
  return out
}
function drawAdvancedVisualizer(a,v,levels,H){
  const g=vizGeometry(v,levels,H), [c1,c2]=[v.primary,v.secondary].map(c=>[1,3,5].map(i=>parseInt(c.slice(i,i+2),16)))
  const alpha=a.globalAlpha*v.opacity/100
  a.save();a.lineCap='butt';a.lineJoin='round'
  function render(cmd,halo=false){
    const [kind,coords,width,mix,opacity]=cmd
    if(halo&&kind==='poly')return
    const t=v.gradient?mix:0,color='rgb('+c1.map((c,i)=>Math.round(c+(c2[i]-c)*t)).join(',')+')'
    const widen=halo?3+v.glow*.14:0
    a.globalAlpha=alpha*opacity*(halo?v.glow/100*.22:1)
    a.strokeStyle=a.fillStyle=color;a.lineWidth=Math.max(.6,width+widen)
    a.beginPath()
    if(kind==='circle'){
      a.arc(coords[0],coords[1],coords[2]+(halo&&!width?widen/2:0),0,2*Math.PI)
      if(width)a.stroke();else a.fill()
    }else{
      a.moveTo(coords[0][0],coords[0][1]);for(const p of coords.slice(1))a.lineTo(p[0],p[1])
      if(kind==='poly'){a.closePath();a.fill()}else a.stroke()
    }
  }
  if(v.glow)for(const cmd of g)render(cmd,true)
  for(const cmd of g)render(cmd)
  a.restore()
}
// Static illustration data for gallery thumbnails, independent of audio.
function vizSample(){
  return Array.from({length:154},(_,i)=>Math.round(255*(.12+.66*Math.sin(i*.093)**2)*(.55+.45*Math.cos(i*.35)**2)*(1-.3*i/153)))
}
function showVisualizer(){
  if(!tr().buffer||busy||importing||projectBusy)return
  stop()
  const target=tr(), saved=design().visualizer
  let work=saved?copyData(saved):vizDefault(), group=Math.floor(vizRegistry.findIndex(r=>r[0]===work.style)/4)
  let actual=false
  dialog('Audio Visualizer',
    '<div class="vizEditor"><div id="vizTabs" class="vizTabs"></div><div id="vizCards" class="vizCards"></div>'+
    '<small class="sub">Mẫu dùng dữ liệu hình minh họa, không phải âm thanh. Vị trí X/Y xem trên MV sau Áp dụng.</small>'+
    '<div class="vizPreview"><div class="row spread"><strong id="vizName"></strong><button id="vizPreviewMode" class="outline">Xem tại playhead</button></div><canvas id="vizPreviewCanvas" width="480" height="150"></canvas></div>'+
    '<div class="vizFields"><label>Nguồn đo<select id="vizSource"><option value="wave">Waveform · biên độ</option><option value="spectrum">Spectrum · tần số</option></select></label><label class="vizCheck">Hai màu chuyển sắc<input type="checkbox" id="vizGradient"></label>'+
    '<label>Màu chính<input type="color" id="vizPrimary"></label><label>Màu phụ<input type="color" id="vizSecondary"></label>'+
    '<label>Kích thước (%)<input type="number" min="10" max="100" id="vizSize"></label><label>Biên độ hình (%)<input type="number" min="10" max="200" id="vizHeight"></label>'+
    '<label>Vị trí X (%)<input type="number" min="0" max="100" id="vizX"></label><label>Vị trí Y (%)<input type="number" min="0" max="100" id="vizY"></label>'+
    '<label>Độ nhạy (%)<input type="number" min="25" max="200" id="vizSensitivity"></label><label>Độ dày nét<input type="number" min="1" max="12" id="vizStroke"></label>'+
    '<label>Độ rõ riêng (%)<input type="number" min="0" max="100" id="vizOpacity"></label><label>Ánh sáng viền (%)<input type="number" min="0" max="100" id="vizGlow"></label></div>'+
    '<div class="row spread"><button id="vizReset" class="outline">Mặc định kiểu</button><small class="sub">Có thể chỉnh thời gian và Fade trên timeline.</small></div>'+
    '<div id="vizMessage" class="warning" role="status"></div><div class="actions lined"><button id="vizLegacy" class="remove">Dùng sóng cũ</button><button id="vizApply" class="primary">Áp dụng</button></div></div>')
  const fieldKeys=['source','primary','secondary','gradient','size','height','x','y','sensitivity','stroke','opacity','glow']
  const id=k=>'viz'+k[0].toUpperCase()+k.slice(1)
  function setFields(){
    for(const k of fieldKeys){const el=$(id(k));if(k==='gradient')el.checked=work[k];else el.value=work[k]}
  }
  function valid(){
    let ok=true
    for(const k of fieldKeys){const el=$(id(k));if(el.type==='number'&&(el.value===''||!el.checkValidity()||!Number.isInteger(Number(el.value))))ok=false}
    $('vizApply').disabled=!ok
    $('vizMessage').textContent=ok?'':'Kiểm tra giá trị nằm trong giới hạn.'
    return ok
  }
  function paintThumbnail(canvas,v){
    const a=canvas.getContext('2d'),scale=canvas.width/1440,H=canvas.height/scale
    a.clearRect(0,0,canvas.width,canvas.height);a.save();a.scale(scale,scale)
    a.fillStyle='#151b26';a.fillRect(0,0,1440,H)
    const thumb={...v,x:50,y:radialStyles.includes(v.style)?50:62,size:radialStyles.includes(v.style)?78:84,height:radialStyles.includes(v.style)?95:125,opacity:100}
    drawAdvancedVisualizer(a,thumb,vizSample(),H);a.restore()
  }
  function paint(){
    if(!valid())return
    const canvas=$('vizPreviewCanvas'),a=canvas.getContext('2d'),scale=canvas.width/1440,H=canvas.height/scale
    a.clearRect(0,0,canvas.width,canvas.height);a.save();a.scale(scale,scale)
    a.fillStyle='#151b26';a.fillRect(0,0,1440,H)
    // Sample focus zoom of actual geometry, not a misleading full-frame preview.
    const shown={...work,x:50,y:radialStyles.includes(work.style)?50:62,size:Math.min(work.size,radialStyles.includes(work.style)?95:100)}
    drawAdvancedVisualizer(a,shown,actual?measureAdvanced(pos,work):vizSample(),H);a.restore()
    $('vizName').textContent=vizRegistry.find(r=>r[0]===work.style)[1]+(actual?' · dữ liệu tại '+sec(pos*1000)+' s':' · mẫu')
    $('vizPreviewMode').textContent=actual?'Xem mẫu':'Xem tại playhead'
    $('vizSecondary').disabled=!work.gradient
  }
  function renderCards(){
    const tabs=$('vizTabs'),cards=$('vizCards');tabs.textContent='';cards.textContent=''
    vizGroups.forEach((n,i)=>{
      const b=button(tabs,n,()=>{group=i;renderCards()},'outline');b.setAttribute('aria-pressed',String(group===i))
    })
    for(const [style,name] of vizRegistry.slice(group*4,group*4+4)){
      const b=button(cards,'',()=>{
        work=vizDefault(style);setFields();renderCards();paint()
      },'vizCard')
      b.setAttribute('aria-label',name);b.setAttribute('aria-pressed',String(work.style===style))
      const canvas=document.createElement('canvas');canvas.width=256;canvas.height=118
      const label=document.createElement('span');label.textContent=name
      b.append(canvas,label);paintThumbnail(canvas,vizDefault(style))
    }
  }
  for(const k of fieldKeys)$(id(k)).oninput=()=>{
    if(!valid())return
    for(const name of fieldKeys){const el=$(id(name));work[name]=name==='gradient'?el.checked:el.type==='number'?Number(el.value):el.value}
    paint()
  }
  $('vizPreviewMode').onclick=()=>{actual=!actual;paint()}
  $('vizReset').onclick=()=>{work=vizDefault(work.style);setFields();paint()}
  $('vizLegacy').onclick=()=>{if(tr()!==target)return;delete design().visualizer;changed();settings();syncDesigner();visual();$('modal').close()}
  $('vizApply').onclick=()=>{
    if(tr()!==target||!valid())return
    ensureComposition();design().visualizer=copyData(work)
    changed();settings();syncDesigner();visual();$('modal').close()
  }
  setFields();renderCards();paint()
}
function initVisualizer(){
  $('visualizerLibrary').onclick=showVisualizer
  $('designerWave').onclick=showVisualizer
}

async function testVisualizer(){
  openDesigner(true);designerSelect('visualizer');seek(.5)
  $('designerWave').click()
  if(vizRegistry.length!==16||all('#vizTabs button').length!==4)throw Error('Visualizer registry')
  const kinds=new Set()
  for(let i=0;i<4;i++){
    all('#vizTabs button')[i].click()
    for(let j=0;j<4;j++){
      all('.vizCard')[j].click()
      kinds.add($('vizName').textContent.split(' · ')[0])
      if($('vizApply').disabled)throw Error('Visualizer UI choice')
    }
  }
  if(kinds.size!==16)throw Error('Duplicate style')
  all('.vizCard')[0].click()
  for(const [id,value] of [['vizPrimary','#ff00ff'],['vizSecondary','#ff00ff'],['vizX',20],['vizY',22],['vizSize',34],['vizGlow',0],['vizStroke',8]]){
    $(id).value=value;$(id).dispatchEvent(new Event('input'))
  }
  $('vizPreviewMode').click()
  if(!$('vizName').textContent.includes('dữ liệu tại')||!measureAdvanced(.5,vizDefault('bass')).every(v=>v===0)||!measureAdvanced(.5,vizDefault('minimal')).every(v=>v===0))throw Error('Silent levels')
  $('vizApply').click()
  if(design().visualizer.style!=='bass'||manifest().format!=='TriTon/5')throw Error('Visualizer not saved')
  seek(.5)
  const a=$('visual').getContext('2d'),pixel=a.getImageData(100,0,400,400).data
  let count=0
  for(let i=0;i<pixel.length;i+=4)if(pixel[i]>180&&pixel[i+1]<90&&pixel[i+2]>180&&pixel[i+3]>150)count++
  if(count<100)throw Error('Visualizer canvas not rendered '+count)
  if(!await flushDraft())throw Error('Visualizer draft save')
  // Reopen retained settings through a draft to verify exact round-trip.
  const saved=copyData(design().visualizer)
  $('designerWave').click()
  if($('vizPrimary').value!=='#ff00ff'||Number($('vizX').value)!==20)throw Error('Visualizer editor reopen')
  $('vizApply').click()
  if(JSON.stringify(saved)!==JSON.stringify(design().visualizer))throw Error('Visualizer editor changed saved values')
  openDesigner(false)
}
