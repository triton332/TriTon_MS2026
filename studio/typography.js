// S16 text styling and matched frame-domain animation. Text plates come from Qt Canvas.
const textMotions=[
 ['fade','Soft Fade'],['rise','Rise In'],['drop','Fall In'],['zoom_in','Zoom In'],['zoom_out','Zoom Out'],
 ['slide_left','Slide Left'],['slide_right','Slide Right'],['wide','Horizontal Expand'],['tall','Vertical Expand'],['drift','Cinematic Drift'],
 ['bounce','Bounce'],['pop','Pop In'],['overshoot','Overshoot'],['stretch','Squash & Stretch'],['shake','Shake'],
 ['pulse','Pulse'],['breathe','Breathe'],['sway','Sway'],['flicker','Flicker'],['wave','Wave Motion']
]
const textGroups=['Classic','Cinematic','Kinetic','Expressive']
const typePresets=[
 ['Ivory Serif',0,'#fff5dc','#d6b78a',false,'#121827',0,16,'original'],
 ['Gold Editorial',0,'#fff2b3','#d29c36',true,'#281d0e',1,16,'original'],
 ['Ice Neon',2,'#d5faff','#61bbff',true,'#132e5c',2,20,'upper'],
 ['Rose Cinema',0,'#ffe5e5','#e4a5cc',true,'#2b1d3b',1,18,'original'],
 ['Clean Subtitle',2,'#ffffff','#ffffff',false,'#070a12',3,7,'original'],
 ['Modern Mono',1,'#e5edf2','#a5bbc8',false,'#0e161c',0,8,'upper']
]
function typePreset(i){const p=typePresets[i];return {font:p[1],fill:p[2],second:p[3],gradient:p[4],outline:p[5],stroke:p[6],shadow:p[7],case:p[8],motion:'none',ms:600,strength:100}}
function typeTransform(kind,p,strength){
 p=Math.max(0,Math.min(1,p));const q=1-p,e=q*q*(1+2*p),s=strength/100;let dx=0,dy=0,sx=1,sy=1,alpha=1
 if(kind==='fade')alpha=1-s*e
 else if(kind==='rise'){dy=90*s*e;alpha=1-s*e}
 else if(kind==='drop'){dy=-90*s*e;alpha=1-s*e}
 else if(kind==='zoom_in'){sx=sy=1-.65*s*e;alpha=1-.7*s*e}
 else if(kind==='zoom_out'){sx=sy=1+.65*s*e;alpha=1-.7*s*e}
 else if(kind==='slide_left'){dx=-220*s*e;alpha=1-.65*s*e}
 else if(kind==='slide_right'){dx=220*s*e;alpha=1-.65*s*e}
 else if(kind==='wide'){sx=1-.85*s*e;alpha=1-.5*s*e}
 else if(kind==='tall'){sy=1-.85*s*e;alpha=1-.5*s*e}
 else if(kind==='drift'){dx=-100*s*e;dy=70*s*e;alpha=1-s*e}
 else if(kind==='bounce'){dy=-115*s*Math.abs(Math.cos(2.5*Math.PI*p))*q;alpha=1-.45*s*e}
 else if(kind==='pop'){sx=sy=1+s*(-.7*e+.25*Math.sin(Math.PI*p)*q);alpha=1-.55*s*e}
 else if(kind==='overshoot'){dx=150*s*q*Math.cos(1.5*Math.PI*p);alpha=1-.5*s*e}
 else if(kind==='stretch'){sx=1+.55*s*e;sy=1-.55*s*e;alpha=1-.35*s*e}
 else if(kind==='shake'){dx=50*s*q*Math.sin(7*Math.PI*p);alpha=1-.35*s*e}
 else if(kind==='pulse')sx=sy=1+.22*s*Math.sin(3*Math.PI*p)*q
 else if(kind==='breathe'){sx=sy=1+.35*s*Math.sin(Math.PI*p);alpha=1-.25*s*Math.sin(Math.PI*p)}
 else if(kind==='sway'){dx=70*s*Math.sin(2*Math.PI*p)*q;dy=20*s*Math.sin(Math.PI*p)}
 else if(kind==='flicker')alpha=1-s*q*(.25+.65*Math.abs(Math.cos(5*Math.PI*p)))
 else if(kind==='wave'){dx=45*s*Math.sin(4*Math.PI*p)*q;dy=45*s*Math.cos(3*Math.PI*p)*q;alpha=1-.3*s*e}
 return p>=1?[0,0,1,1,1]:[dx,dy,sx,sy,alpha]
}
function typeProgress(ms,start,end,duration){return Math.max(0,Math.min(1,(ms-start)/Math.max(1,Math.min(duration,Math.max(1,(end-start)/2)))))}
function typeAt(key,time,row){
 const layer=layerById(key),ms=time*1000;let start=layer.start,end=Math.min(layer.end===null?dur()*1000:layer.end,dur()*1000)
 if(key==='caption'){
   const cues=design().cues
   let i=cues.findIndex(c=>c[0]>ms);if(i<0)i=cues.length
   if(i>0)start=Math.max(start,cues[i-1][0])
   if(i<cues.length)end=Math.min(end,cues[i][0])
 }
 return typeTransform(row.motion,typeProgress(ms,start,end,row.ms),row.strength)
}
function typeRow(key){return design().typography?.layers[key]}
function advancedText(text,row){return row.case==='upper'?text.toUpperCase():row.case==='lower'?text.toLowerCase():text}
function advancedBox(a,style,text,H,row){
 a.save();a.font=fontFor({...style,font:row.font});const width=Math.min(1330,Math.max(80,a.measureText(text).width));a.restore()
 const height=style.size*1.4
 return {x:lim(style.x*1.44,42+width/2,1398-width/2),y:lim(style.y*H/1000,18+height/2,H-18-height/2),width,height}
}
function paintAdvancedWords(a,style,row,text,H,scale,transform=[0,0,1,1,1]){
 text=advancedText(text,row)
 const box=advancedBox(a,style,text,H,row),[dx,dy,sx,sy,alpha]=transform,ax=style.x*1.44,ay=style.y*H/1000
 a.save();a.globalAlpha*=alpha;a.translate(ax+dx,ay+dy);a.scale(sx,sy);a.translate(-ax,-ay)
 a.font=fontFor({...style,font:row.font});a.textAlign='center';a.textBaseline='middle'
 let fill=row.fill
 if(row.gradient){fill=a.createLinearGradient(0,box.y-style.size*.65,0,box.y+style.size*.65);fill.addColorStop(0,row.fill);fill.addColorStop(1,row.second)}
 a.fillStyle=fill;a.shadowColor='#010711d9';a.shadowBlur=row.shadow*scale;a.shadowOffsetY=row.shadow?2*scale:0
 if(row.stroke){a.lineWidth=row.stroke;a.lineJoin='round';a.strokeStyle=row.outline;a.strokeText(text,box.x,box.y,1330)}
 a.fillText(text,box.x,box.y,1330);a.restore()
 return box
}
function showTypography(){
 if(!tr().buffer||busy||importing||projectBusy)return
 stop();const key=designerOpen&&textLayer(designerSelected)?designerSelected:selectedLayer
 const target=tr(),sample=labelFor(key,pos)||({title:'Tên bài hát',artist:'Nghệ sĩ',caption:'Lời bài hát'}[key])
 let work=typeRow(key)?copyData(typeRow(key)):typePreset(key==='caption'?4:key==='artist'?5:0),group=Math.max(0,Math.floor(textMotions.findIndex(r=>r[0]===work.motion)/5)),alive=true,raf=0,started=performance.now()
 dialog('Typography Studio · S16 — '+layerInfo(key)[1],'<div class="typeEditor">'+
  '<div id="typePresets" class="typePresets"></div><div class="typePreview"><canvas id="typeDemo" width="720" height="176"></canvas><button id="typeReplay" class="outline">Phát lại hiệu ứng</button></div>'+
  '<div class="typeFields"><label>Phông chữ<select id="typeFont"><option value="0">Studio Serif</option><option value="1">Inter</option><option value="2">Inter Bold</option></select></label><label>Kiểu chữ<select id="typeCase"><option value="original">Nguyên bản</option><option value="upper">IN HOA</option><option value="lower">chữ thường</option></select></label><label>Màu chữ<input id="typeFill" type="color"></label><label>Màu phụ<input id="typeSecond" type="color"></label><label>Chuyển sắc<input id="typeGradient" type="checkbox"></label><label>Màu viền<input id="typeOutline" type="color"></label><label>Độ dày viền<input id="typeStroke" type="number" min="0" max="10"></label><label>Bóng đổ<input id="typeShadow" type="number" min="0" max="30"></label></div>'+
  '<div class="row spread"><strong>Text Animation</strong><button id="typeNone" class="outline">Không hiệu ứng</button></div><div id="typeTabs" class="typeTabs"></div><div id="typeMotions" class="typeMotions"></div>'+
  '<div class="typeFields"><label>Thời lượng (ms)<input id="typeMs" type="number" min="100" max="3000" step="100"></label><label>Cường độ (%)<input id="typeStrength" type="number" min="0" max="100"></label><small id="typeChosen" class="sub"></small></div>'+
  '<small class="sub">Hiệu ứng vào theo đầu lớp hoặc từng cue lyric; cue ngắn được rút thời lượng để còn thời gian đọc. Định vị trên MV sau Áp dụng.</small><div id="typeError" class="warning" role="status"></div>'+
  '<div class="actions lined"><button id="typeLegacy" class="remove">Dùng chữ cũ</button><button id="typeApply" class="primary">Áp dụng chữ</button></div></div>')
 const modalNode=$('modal'),canvas=$('typeDemo'),a=canvas.getContext('2d')
 modalNode.classList.add('typeWide')
 const keys=['font','case','fill','second','gradient','outline','stroke','shadow','ms','strength'],id=k=>'type'+k[0].toUpperCase()+k.slice(1)
 function fields(){for(const k of keys){const el=$(id(k));if(k==='gradient')el.checked=work[k];else el.value=work[k]}$('typeSecond').disabled=!work.gradient}
 function valid(){const ok=keys.every(k=>$(id(k)).type!=='number'||($(id(k)).value!==''&&$(id(k)).checkValidity()&&Number.isInteger(Number($(id(k)).value))));$('typeApply').disabled=!ok;$('typeError').textContent=ok?'':'Nhập thông số trong giới hạn.';return ok}
 function groups(){
   $('typeTabs').textContent='';$('typeMotions').textContent=''
   textGroups.forEach((g,i)=>{const b=button($('typeTabs'),g,()=>{group=i;groups()},'outline');b.setAttribute('aria-pressed',String(group===i))})
   for(const [kind,name] of textMotions.slice(group*5,group*5+5)){const b=button($('typeMotions'),name,()=>{work.motion=kind;started=performance.now();groups()},'outline');b.setAttribute('aria-pressed',String(kind===work.motion))}
   $('typeChosen').textContent=textMotions.find(r=>r[0]===work.motion)?.[1]||'Không hiệu ứng'
 }
 for(let i=0;i<typePresets.length;i++){
   const b=button($('typePresets'),typePresets[i][0],()=>{const {motion,ms,strength}=work;work={...typePreset(i),motion,ms,strength};fields();started=performance.now()},'typePreset')
   b.style.color=typePresets[i][2];b.style.fontFamily=typePresets[i][1]===0?'StudioSerif':'Inter';b.style.fontWeight=typePresets[i][1]===2?'700':'400'
 }
 for(const k of keys)$(id(k)).oninput=()=>{if(!valid())return;for(const n of keys){const el=$(id(n));work[n]=n==='gradient'?el.checked:n==='font'||el.type==='number'?Number(el.value):el.value}$('typeSecond').disabled=!work.gradient;started=performance.now()}
 function paint(now){
   if(!alive||!canvas.isConnected)return
   a.setTransform(1,0,0,1,0,0);a.fillStyle='#151d29';a.fillRect(0,0,720,176);a.scale(.5,.5)
   const p=Math.min(1,(now-started)/work.ms),sty={...layout()[key],x:500,y:500,size:Math.min(105,Math.max(52,layout()[key].size))}
   paintAdvancedWords(a,sty,work,sample,352,.5,typeTransform(work.motion,p,work.strength));raf=requestAnimationFrame(paint)
 }
 function close(){alive=false;cancelAnimationFrame(raf);modalNode.classList.remove('typeWide');modalNode.removeEventListener('close',onClose)}
 function onClose(){if(!modalNode.open)close()}
 modalNode.addEventListener('close',onClose)
 $('typeReplay').onclick=()=>started=performance.now()
 $('typeNone').onclick=()=>{work.motion='none';groups();started=performance.now()}
 $('typeLegacy').onclick=()=>{if(target!==tr())return;const t=design().typography;if(t){delete t.layers[key];if(!Object.keys(t.layers).length)delete design().typography}close();modalNode.close();syncMV();repaintMV()}
 $('typeApply').onclick=()=>{if(target!==tr()||!valid())return;ensureComposition();const t=design().typography||(design().typography={version:1,layers:{}});t.layers[key]=copyData(work);close();modalNode.close();syncMV();repaintMV()}
 fields();groups();valid();raf=requestAnimationFrame(paint)
}
function initTypography(){$('typeStudio').onclick=showTypography;$('designerTypography').onclick=showTypography}

async function testTypography(){
 openDesigner(true);designerSelect('title');$('designerTypography').click()
 if(all('#typePresets button').length!==6||all('#typeTabs button').length!==4)throw Error('Typography registry')
 const names=new Set()
 for(let i=0;i<4;i++){
  all('#typeTabs button')[i].click()
  for(let j=0;j<5;j++){all('#typeMotions button')[j].click();names.add($('typeChosen').textContent)}
 }
 if(names.size!==20)throw Error('Motion registry')
 $('typeApply').click()
 if(!typeRow('title')||manifest().format!=='TriTon/6')throw Error('Type not saved')
 $('designerTypography').click();$('typeLegacy').click()
 if(typeRow('title')||manifest().format!=='TriTon/5')throw Error('Reset typography')
 designerSelect('caption');$('designerTypography').click();all('#typePresets button')[4].click();$('typeApply').click()
 if(!typeRow('caption'))throw Error('Caption typography')
 $('designerTypography').click();$('typeLegacy').click()
 designerSelect('artist');$('designerTypography').click();all('#typePresets button')[2].click()
 all('#typeTabs button')[1].click();all('#typeMotions button')[0].click()
 for(const [id,value] of [['typeFill','#ff00ff'],['typeStroke','0'],['typeShadow','0'],['typeMs','400']]){$(id).value=value;$(id).dispatchEvent(new Event('input'))}
 $('typeGradient').checked=false;$('typeGradient').dispatchEvent(new Event('input'))
 $('typeApply').click()
 const saved=copyData(typeRow('artist'))
 if(saved.motion!=='slide_left'||saved.fill!=='#ff00ff'||saved.ms!==400||manifest().format!=='TriTon/6')throw Error('Artist typography not applied')
 if(!await flushDraft())throw Error('Typography draft save')
 $('designerTypography').click()
 if($('typeChosen').textContent!=='Slide Left'||$('typeFill').value!=='#ff00ff')throw Error('Typography reopen')
 $('typeApply').click()
 if(JSON.stringify(typeRow('artist'))!==JSON.stringify(saved))throw Error('Typography changed on reopen')
 openDesigner(false)
}
