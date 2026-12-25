// Some Qt 5.15 distributions ship Chromium without flex gap support.
const gapTest = document.createElement('div')
gapTest.style.cssText = 'display:flex;flex-direction:column;row-gap:1px'
gapTest.append(document.createElement('div'),document.createElement('div'))
document.body.append(gapTest)
if (gapTest.scrollHeight !== 1) document.body.classList.add('legacy-flex')
gapTest.remove()
const $ = s => document.getElementById(s),
  all = s => [...document.querySelectorAll(s)],
  paths = {
    logo: 'M2 11v3M6 6v12M10 2v20M14 7v10M18 4v15M22 10v4',
    wave: 'M2 12h3l2-6 4 13 3-16 3 13 2-4h3',
    waves: 'M2 9v6M6 5v14M10 8v8M14 3v18M18 7v10M22 10v4',
    trend: 'M3 3v18h18M6 15l5-6 4 3 6-8m-5 0h5v5',
    bars: 'M4 19V9m5 10V3m5 16V7m5 12v-6',
    folder: 'M3 20h17a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-9L9 4H4a2 2 0 0 0-2 2v12q0 2 1 2M2 10h20',
    play: 'M6 3L21 12 6 21Z',
    pause: 'M5 4h5v16H5zM14 4h5v16h-5z',
    start: 'M5 5v14M19 5L8 12l11 7z',
    plus: 'M5 12h14M12 5v14',
    minus: 'M5 12h14',
    x: 'M6 6l12 12M18 6L6 18',
    calendar: 'M5 5h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2M7 3v4m10-4v4M3 10h18M8 15l3 3 5-5',
    undo: 'M3 10a9 9 0 1 1 2 8M3 4v6h6',
    repeat: 'M18 2l4 4-4 4m4-4H7a4 4 0 0 0-4 4v2m3 10-4-4 4-4m-4 4h15a4 4 0 0 0 4-4v-2',
    speaker: 'M3 9h4l5-4v14l-5-4H3zM16 8q4 4 0 8M19 4q8 8 0 16',
    silent: 'M3 9h4l5-4v14l-5-4H3zM16 9l6 6m0-6-6 6',
    tune: 'M3 6h6m4 0h8M3 18h11m4 0h3M9 3h4v6H9zM14 15h4v6h-4z',
    out: 'M12 15V3m-5 5 5-5 5 5M4 14v6h16v-6',
    save: 'M4 3h12l5 5v13H3V3zM7 3v6h9V3M7 21v-7h10v7',
    help: 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M9 9a3 3 0 1 1 4 3q-1 1-1 2m0 3h.01',
    info: 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 11v5m0-9v.2',
    full: 'M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6',
    back: 'M3 10a9 9 0 1 1 1 8M3 4v6h6',
    forward: 'M21 10a9 9 0 1 0-1 8M21 4v6h-6'
  }

function icon(k) {
  return '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + paths[k] + '" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="' + (k == 'logo' ? 2.65 : 1.75) + '" fill="' + (['play', 'pause'].includes(k) ? 'currentColor' : 'none') + '"/>' + (['back', 'forward'].includes(k) ? '<text x="12" y="16.1" text-anchor="middle" fill="currentColor" font-size="9.5" font-weight="700">10</text>' : '') + '</svg>'
}
all('[data-i]').forEach(x => {
  x.insertAdjacentHTML('afterbegin', icon(x.dataset.i));
  if (x.title) x.setAttribute('aria-label', x.title)
})
const tracks = [{
    n: 'Đồi thông lúc bình minh',
    d: 228,
    t: 0
  }, {
    n: 'Đêm tím',
    d: 254,
    t: 1
  }, {
    n: 'Chiều cuối hạ',
    d: 216,
    t: 2
  }],
  colors = ['#fff6d6', '#c1f57c', '#6fe4df', '#ffad77', '#e5b2ff'],
  titles = ['Đồi thông', 'Trăng tím', 'Hoàng hôn']
let importing = false, needsReselect = false
let native = null,
  busy = false,
  cancelled = false;
let index = 0,
  pos = 72,
  theme = 0,
  tint = 0,
  mode = 0,
  fps = 30,
  loop = false,
  playing = false,
  stamp = 0,
  muted = false,
  source = null,
  ctx = null,
  gain, token = 0,
  timer, peaks = [],
  zoomStart = 0,
  zoomSpan = 1,
  drag = false
const tr = () => tracks[index],
  dur = () => tr().d,
  clock = s => Math.floor(s / 60).toString().padStart(2, '0') + ':' + Math.floor(s % 60).toString().padStart(2, '0'),
  lim = (a, b, c) => Math.max(b, Math.min(c, a))

function note(t) {
  clearTimeout(timer);
  $('toast').textContent = t;
  timer = setTimeout(() => $('toast').textContent = '', 3800)
}

function rng(seed) {
  return () => ((seed = Math.imul(seed, 1664525) + 1013904223 >>> 0) / 4294967296)
}

function landscape(k, width = 1440) {
  const c = document.createElement('canvas');
  c.width = width;
  c.height = width * 9 / 16;
  let a = c.getContext('2d'),
    r = rng(700 + k * 333),
    P = [
      ['#648386', '#ffe1a3', '#fff4be', '#e3c07d', '#b8a878', '#708674', '#46675c', '#264b46', '#122e2d', '#071819'],
      ['#161739', '#b997d1', '#e6dafa', '#bd9bb9', '#917da9', '#5c5c96', '#41396b', '#322d50', '#251d3b', '#100f20'],
      ['#a75250', '#ffbc88', '#ffe1a2', '#efa16e', '#cb7e5c', '#a45c4b', '#804043', '#552c3b', '#341d30', '#1e1626']
    ][k]
  a.scale(width / 1440, width / 1440)
  let sky = a.createLinearGradient(0, 0, 0, 490);
  sky.addColorStop(0, P[0]);
  sky.addColorStop(.78, P[1]);
  sky.addColorStop(1, P[3]);
  a.fillStyle = sky;
  a.fillRect(0, 0, 1440, 810)
  let sunX = 1020,
    sunY = 239;
  let halo = a.createRadialGradient(sunX, sunY, 15, sunX, sunY, 500);
  halo.addColorStop(0, P[2]);
  halo.addColorStop(.29, P[1] + 'aa');
  halo.addColorStop(1, P[1] + '00');
  a.fillStyle = halo;
  a.fillRect(0, 0, 1440, 650)
  a.fillStyle = P[2];
  a.beginPath();
  a.arc(sunX, sunY, 93, 0, 7);
  a.fill()
  for (let i = 0; i < 450; i++) {
    a.fillStyle = P[2] + '0b';
    a.beginPath();
    a.ellipse(1440 * r(), 100 + 250 * r(), r() * 230, r() * 6, 0, 0, 7);
    a.fill()
  }
  if (k == 1)
    for (let i = 0; i < 400; i++) {
      a.fillStyle = '#ffffff80';
      a.fillRect(1440 * r(), 280 * r(), r() * 3, 2)
    }

  function pine(x, y, h) {
    a.fillRect(x - h * .016, y - h, h * .032, h);
    a.beginPath();
    for (let j = 0; j < 15; j++) {
      let t = j / 15,
        w = h * (.02 + .156 * t) * (.5 + r() * .8),
        b = y - h + h * t * .9;
      a.moveTo(x, b - .08 * h);
      a.lineTo(x - w, b + .12 * h);
      a.lineTo(x, b + .08 * h);
      a.lineTo(x + w, b + .12 * h);
      a.closePath()
    }
    a.fill()
  }
  for (let j = 0; j < 7; j++) {
    let offset = r() * 9,
      off2 = r() * 9,
      noise = 0,
      ys = [],
      line = x => 280 + 71 * j + Math.sin(x / 221 + offset) * 65 + Math.cos(x / 105 + off2) * 26 + Math.sin(x / 34 + j) * 5 + Math.sin(x / 20) * 2
    for (let x = 0; x <= 1440; x++) {
      noise = .96 * noise + (r() - .5) * 3;
      ys.push(line(x) + noise)
    }
    a.beginPath();
    a.moveTo(0, 810);
    ys.forEach((h, x) => a.lineTo(x, h));
    a.lineTo(1440, 810);
    a.closePath();
    a.fillStyle = P[j + 3];
    a.fill()
    if (j >= 2)
      for (let x = 0; x < 1440; x += 1 + r() * (j + 1)) pine(x, ys[Math.floor(x)] + 3, (3 + r() * 6) * Math.pow(1.74, j - 2))
    let mist = a.createLinearGradient(0, 225 + j * 71, 0, 460 + j * 71);
    mist.addColorStop(0, '#fff0cd00');
    mist.addColorStop(1, j < 5 ? P[1] + '55' : '#00000000');
    a.fillStyle = mist;
    a.fillRect(0, 0, 1440, 810)
  }
  a.fillStyle = P[9];
  for (let i = 0; i < 55; i++) {
    let x = r() * 260;
    pine(x, 810, (265 - x) * (.4 + r() * 1.25));
    pine(1440 - x, 810, (300 - x) * (.5 + r() * 1.25))
  }
  let dark = a.createLinearGradient(0, 0, 0, 810);
  dark.addColorStop(0, '#01091010');
  dark.addColorStop(.35, '#03161b00');
  dark.addColorStop(.94, '#020e17cc');
  a.fillStyle = dark;
  a.fillRect(0, 0, 1440, 810)
  for (let i = 0; i < 7; i++) {
    let x = 530 + r() * 315,
      y = 118 + r() * 87,
      w = 6 + r() * 15;
    a.beginPath();
    a.moveTo(x - w, y - 4);
    a.quadraticCurveTo(x - w * .25, y - 5, x, y + 3);
    a.quadraticCurveTo(x + w * .32, y - 6, x + w, y - 6);
    a.lineWidth = 2;
    a.strokeStyle = '#292d2baf';
    a.stroke()
  }
  let img = a.getImageData(0, 0, c.width, c.height),
    d = img.data
  for (let i = 0; i < d.length; i += 4) {
    let z = (r() - .5) * 19;
    for (let j = 0; j < 3; j++) d[i + j] += z
  }
  a.putImageData(img, 0, 0);
  return c
}
const scenes = titles.map((_, k) => landscape(k))
const thumbs = scenes.map(c => {
  let p = document.createElement('canvas');
  p.width = 268;
  p.height = 180;
  p.getContext('2d').drawImage(c, 0, 0, 268, 180);
  return p.toDataURL('image/jpeg', .91)
})

function dimensions(o = options()) {
  const w = [1280,1920,2560,3840][o.res], h = w * 9 / 16
  return [[w,h],[h,h*5/4],[h,w]][o.aspect]
}

function updateSizes() {
  const labels = ['720p','1080p','2K','4K']
  for(let i=0; i<4; i++) {
    const dims = dimensions({res:i,aspect:$('aspect').selectedIndex})
    $('res').options[i].textContent = labels[i] + ' · ' + dims.join(' × ')
  }
}

function coverImage(a,image,x,y,width,height) {
  const scale = Math.max(width/image.width,height/image.height)
  const w = width/scale, h = height/scale
  a.drawImage(image,(image.width-w)/2,(image.height-h)/2,w,h,x,y,width,height)
}

function poster() {
  const aspect=aspectNo()
  $('stage').dataset.aspect=String(aspect)
  for(const layer of [$('art'),$('visual')]) {
    if(layer.height!==heightsMV[aspect]) layer.height=heightsMV[aspect]
  }
  updateSizes()
  syncMV()
  paintBase($('art'),pos)
}

function demo(x, k) {
  let t = 2 * Math.PI * x;
  return (.21 + .6 * Math.abs(Math.sin(8.2 * t + k) * Math.cos(4.85 * t)) + .19 * Math.sin(t * 22 + k)) * (.24 + .76 * Math.abs(Math.sin(135 * t + Math.sin(38 * t) * 6))) * Math.min(1, x * 20, (1 - x) * 24)
}

function makePeaks() {
  let b = tr().buffer;
  peaks = new Float32Array(3200)
  if (b) {
    let m = 0;
    for (let c = 0; c < Math.min(b.numberOfChannels, 2); c++) {
      let arr = b.getChannelData(c);
      for (let i = 0; i < arr.length; i++) {
        let j = Math.floor(i * 3200 / arr.length);
        peaks[j] = Math.max(peaks[j], Math.abs(arr[i]));
        m = Math.max(m, peaks[j])
      }
    }
    if (m) peaks = peaks.map(x => x / m)
  } else peaks = peaks.map((_, i) => demo(i / 3200, index))
}
// Qt 5 embeds Chromium versions that predate Canvas.roundRect.
if (!CanvasRenderingContext2D.prototype.roundRect) {
  CanvasRenderingContext2D.prototype.roundRect = function(x, y, w, h, r) {
    r = Math.min(r, w / 2, h / 2);
    this.moveTo(x + r, y);
    this.arcTo(x + w, y, x + w, y + h, r);
    this.arcTo(x + w, y + h, x, y + h, r);
    this.arcTo(x, y + h, x, y, r);
    this.arcTo(x, y, x + w, y, r);
    this.closePath()
  }
}
const N = 2048,
  re = new Float32Array(N),
  im = new Float32Array(N)
const W = Float32Array.from({
  length: N
}, (_, i) => .5 - .5 * Math.cos(2 * Math.PI * i / N))
const cosines = Float32Array.from({
  length: N / 2
}, (_, i) => Math.cos(2 * Math.PI * i / N))
const sines = Float32Array.from({
  length: N / 2
}, (_, i) => -Math.sin(2 * Math.PI * i / N))
const order = Uint16Array.from({
  length: N
}, (_, i) => parseInt(i.toString(2).padStart(11, '0').split('').reverse().join(''), 2))

function spectrum(a, b, at, sr) {
  // Hann window and radix-2 FFT. The 154 columns use logarithmic frequency spacing.
  for (let j = 0; j < N; j++) {
    const t = at + j - N / 2,
      u = order[j]
    re[u] = W[j] * ((a[t] || 0) + (b[t] || 0)) / 2
    im[u] = 0
  }
  for (let step = 2; step <= N; step *= 2) {
    const half = step >> 1
    for (let start = 0; start < N; start += step) {
      for (let j = 0; j < half; j++) {
        let x = start + j,
          y = x + half,
          k = j * N / step
        let r = cosines[k] * re[y] - sines[k] * im[y],
          v = cosines[k] * im[y] + sines[k] * re[y]
        re[y] = re[x] - r;
        im[y] = im[x] - v;
        re[x] += r;
        im[x] += v
      }
    }
  }
  return i => {
    const bin = lim(Math.round(40 * Math.pow(340, i / 153) * N / sr), 1, N / 2 - 1)
    return lim((20 * Math.log10(Math.hypot(re[bin], im[bin]) / (N / 4) + 1e-7) + 75) / 75, 0, 1)
  }
}

function measure(t,peakIndex=null) {
  const buf = tr().buffer,
    levels = new Uint8Array(154),
    amp = +$('amp').value
  let f
  if (buf) {
    const a = buf.getChannelData(0),
      b = buf.numberOfChannels === 2 ? buf.getChannelData(1) : a
    const sr = buf.sampleRate,
      at = Math.floor(t * sr),
      width = sr * .8 / 154
    f = mode ? spectrum(a, b, at, sr) : i => {
      const start = at + Math.floor((i - 77) * width),
        end = Math.min(a.length, at + Math.floor((i - 76) * width))
      let peak = peakIndex?peakIndex(start,end):0
      if(!peakIndex)for (let j = Math.max(0, start); j < end; j++) peak = Math.max(peak, Math.abs(a[j]), Math.abs(b[j]))
      return Math.min(1, peak)
    }
  } else f = i => mode ? (.4 + .5 * Math.sin(13 * i / 153 + t) ** 2) * (.55 + .45 * Math.sin(i * 2.1 + t) ** 2) * (1 - .63 * i / 153) : demo((i / 153 * .65 + .16 + t / dur() * .24) % 1, index)
  for (let i = 0; i < 154; i++) levels[i] = Math.round(4 + f(i) * amp * (mode ? 2.3 : 2) * Math.sin(.02 + i / 153 * 3.1) ** .45)
  return levels
}

// Raw normalized measurements for S14, no aesthetic taper/amplification.
function measureAdvanced(t,v,peakIndex=null) {
  const buf=tr().buffer,levels=new Uint8Array(154)
  if(!buf)return levels
  const a=buf.getChannelData(0),b=buf.numberOfChannels===2?buf.getChannelData(1):a
  const sr=buf.sampleRate,at=Math.floor(t*sr),width=sr*.8/154
  if(v.source==='spectrum'){
    // Analyze each channel independently so opposite phases cannot cancel.
    let f=spectrum(a,a,at,sr)
    for(let i=0;i<154;i++)levels[i]=Math.round(f(i)*255)
    if(b!==a){f=spectrum(b,b,at,sr);for(let i=0;i<154;i++)levels[i]=Math.max(levels[i],Math.round(f(i)*255))}
  } else for(let i=0;i<154;i++){
    const start=Math.max(0,at+Math.floor((i-77)*width)),end=Math.min(a.length,at+Math.floor((i-76)*width))
    let peak=peakIndex?peakIndex(start,end):0
    if(!peakIndex)for(let j=start;j<end;j++)peak=Math.max(peak,Math.abs(a[j]),Math.abs(b[j]))
    levels[i]=Math.round(Math.min(1,peak)*255)
  }
  return levels
}
function drawBars(a,time) {
  const v=design().visualizer
  if(v){drawAdvancedVisualizer(a,v,measureAdvanced(time,v),a.canvas.height);return}
  a.save(); a.translate(0,(a.canvas.height-810)/2)
  a.fillStyle = colors[tint]
  measure(time).forEach((h, i) => {
    a.beginPath();
    a.roundRect(212 + i * 6.6, mode ? 678 - h : 614 - h / 2, 3.5, h, 2);
    a.fill()
  })
  a.restore()
}
function visual() {
  if(design().sequence || design().animation || design().motion || backgroundAlphaPreview!==(design().composition?layerOpacity(layerById('background'),pos):1)) paintBase($('art'),pos)
  let a = $('visual').getContext('2d')
  a.clearRect(0, 0, 1440, a.canvas.height)
  if(design().composition) {
    for(const row of design().composition.layers.slice(1)) {
      const alpha=layerOpacity(row,pos)
      if(!alpha) continue
      a.save()
      a.globalAlpha=alpha
      const H=a.canvas.height
      if(row.id==='visualizer') drawBars(a,pos)
      else if(row.id==='logo') drawLogo(a,pos)
      else if(row.id==='cover') drawCover(a,H)
      else paintWords(a,row.id,labelFor(row.id,pos),H,1,
         editing && row.id===selectedLayer && (!designerOpen || designerSelected===row.id),pos)
      a.restore()
    }
  } else {
    drawBars(a,pos)
    showLayers(a)
  }
  if(typeof designerCursor==='function') designerCursor()
}

function ruler() {
  let c = $('ruler'),
    w = c.clientWidth,
    h = c.clientHeight,
    a = c.getContext('2d'),
    d = Math.min(2, devicePixelRatio || 1)
  if (!w) return
  if (c.width != Math.round(w * d) || c.height != Math.round(h * d)) {
    c.width = w * d;
    c.height = h * d
  }
  a.setTransform(d, 0, 0, d, 0, 0);
  a.clearRect(0, 0, w, h)
  let t = pos / dur();
  if (!drag) {
    zoomSpan = 1 / Number($('zoom').value);
    zoomStart = lim(t - zoomSpan / 2, 0, 1 - zoomSpan)
  }
  let x = (t - zoomStart) * w / zoomSpan,
    top = 29,
    bot = h - 6,
    mid = (top + bot) / 2
  a.fillStyle = '#23262b';
  a.beginPath();
  a.roundRect(0, top, w, bot - top, 6);
  a.fill()
  a.save();
  a.clip();
  a.fillStyle = '#2d392b';
  a.fillRect(0, top, x, bot - top)
  for (let i = 0; i < w; i += 2.65) {
    let l = Math.floor((zoomStart + zoomSpan * i / w) * peaks.length),
      m = Math.max(1, Math.ceil(zoomSpan * 2.65 * peaks.length / w)),
      v = 0
    for (let n = l; n < l + m; n++) v = Math.max(v, peaks[n] || 0)
    let length = lim((bot - top - 7) * v * (tr().buffer ? 1 : 1.04), 1, bot - top - 4);
    a.fillStyle = i < x ? '#b9f27a' : '#8d949d';
    a.fillRect(i, mid - length / 2, 1.7, length)
  }
  a.restore()
  let step = [.25, .5, 1, 2, 5, 10, 15, 20, 30, 45, 60, 90, 120, 180, 300, 600, 1200].find(n => n * w / (dur() * zoomSpan) > 78) || 3600
  let start = zoomStart * dur(),
    end = start + zoomSpan * dur();
  a.font = '11px Inter'
  for (let i = Math.ceil(start * 5 / step); i <= end * 5 / step; i++) {
    let time = i * step / 5,
      px = (time - start) / (end - start) * w;
    a.fillStyle = '#50545b';
    a.fillRect(px, 21, 1, i % 5 ? 4 : 8);
    if (i % 5 == 0 && px < w - 16 && Math.abs(x - px) > 44) {
      a.fillStyle = '#a5abb3';
      a.textAlign = px < 20 ? 'left' : 'center';
      a.fillText(step < 1 ? time.toFixed(2) : clock(time), px, 14)
    }
  }
  a.fillStyle = '#c1f57c';
  a.fillRect(x - 1, 18, 2, bot - 15);
  a.beginPath();
  a.moveTo(x - 5, 18);
  a.lineTo(x + 5, 18);
  a.lineTo(x, 25);
  a.fill()
  let q = lim(x, 27, w - 27);
  a.beginPath();
  a.roundRect(q - 26, 0, 52, 19, 4);
  a.fill();
  a.fillStyle = '#132212';
  a.font = '700 11px Inter';
  a.textAlign = 'center';
  a.fillText(clock(pos), q, 14)
  c.setAttribute('aria-valuenow', Math.floor(pos));
  c.setAttribute('aria-valuemax', Math.ceil(dur()))
}

function draw() {
  visual();
  ruler();
  $('clock').innerHTML = clock(pos) + ' <span> / ' + clock(dur()) + '</span>'
}

function setGroup(id, idx) {
  all('#' + id + ' button').forEach((b, i) => b.setAttribute('aria-pressed', idx == i))
}

function group(id, items, fn) {
  items.forEach((b, i) => b.onclick = () => {
    fn(i, b);
    settings(); changed()
  })
}

function renderPolicy(){return {backend:$('renderBackend').value,quality:$('renderQuality').value}}
function renderChoices(){return '<div class="stack" id="renderChoices"><label>Chất lượng<select id="exportQuality"><option value="standard">Chuẩn · bitrate đã chọn</option><option value="high">High quality · bitrate thích ứng</option></select></label><label>Bộ mã hóa<select id="exportBackend"><option value="cpu">CPU (tương thích)</option><option value="auto">Auto GPU / CPU</option></select></label><small class="sub" id="exportPolicyNote"></small></div>'}
function bindRenderChoices(batch=false){
 for(const [id,source] of [['exportQuality','renderQuality'],['exportBackend','renderBackend']]){
  $(id).value=$(source).value
  $(id).onchange=()=>{$(source).value=$(id).value;settings();update()}
 }
 function update(){
  $('exportPolicyNote').textContent=(batch?'Áp dụng chung cho các bản trong hàng đợi.':'Mục tiêu '+effectiveRate()+' Mbps · '+size())+' · '+($('renderBackend').value==='auto'?'Thử GPU trước; CPU dự phòng.':'CPU libx264.')
  if($('exportTarget'))$('exportTarget').textContent=effectiveRate()+' Mbps'
 }
 update()
}
function effectiveRate(){const [w,h]=dimensions();return renderTargetRate(Number($('rate').value),w,h,fps,$('renderQuality').value)}
function size() {
  return '≈ ' + ((effectiveRate() + ($('renderQuality').value==='high'?.192:.128)) * dur() / 8).toLocaleString('vi-VN', {
    maximumFractionDigits: 1
  }) + ' MB'
}

function paintControls() {
  for (const el of [$('amp'),$('vol'),$('zoom')]){
    const value = el === $('vol') && muted ? 0 : Number(el.value)
    el.style.setProperty('--fill', 100*(value-Number(el.min))/(Number(el.max)-Number(el.min))+'%')
  }
}

function settings() {
  paintControls()
  setGroup('fps', [24, 30, 60].indexOf(fps));
  const activeViz=design().visualizer
  setGroup('modes', activeViz?(activeViz.source==='spectrum'?1:0):mode);
  for(const b of all('#modes button')){b.disabled=!!activeViz;b.title=activeViz?'Chọn nguồn đo trong Audio Visualizer':' '}
  setGroup('swatches', tint);
  setGroup('themes', design().sequence || tr().media && tr().media.background ? -1 : theme)
  $('backgroundMedia').textContent=design().sequence?sequenceLabel(design().sequence):'Video nền / Slideshow'
  const v=design().visualizer
  $('visualizerLibrary').textContent=v?'Visualizer · '+vizRegistry.find(r=>r[0]===v.style)[1]:'Thư viện 16 Visualizer'
  $('legacyWaveControls').hidden=!!v
  $('level').textContent = $('amp').value + '%';
  $('size').textContent = size();
  $('renderPolicyNote').textContent='Mục tiêu '+effectiveRate()+' Mbps · '+($('renderBackend').value==='auto'?'Thử GPU trước; nếu không khả dụng dùng CPU.':'CPU tương thích. Cấu hình theo phiên.')
  poster();
  draw()
}

function syncExport() {
  $('export').disabled = importing || needsReselect || !native || !tr().buffer
  $('batch').disabled = importing || needsReselect || !native || !tracks.some(s=>s.buffer)
  $('saveProject').disabled = importing || !native || !tracks.some(s=>s.buffer)
  $('projects').disabled = importing || !native
  $('profile').disabled = importing
  $('editLyrics').disabled = importing || !tr().buffer
  $('images').disabled = importing || !tr().buffer
  $('backgroundMedia').disabled=importing||!tr().buffer
  $('backgroundAnimation').disabled=importing||!tr().buffer
  $('visualizerLibrary').disabled=importing||!tr().buffer
  $('images').title = tr().buffer ? 'Hình nền, logo, ảnh bìa' : 'Nhập âm thanh để thêm ảnh'
}

function list() {
  $('tracks').textContent = '';
  const count=tracks.filter(s=>s.buffer).length
  $('count').textContent = count || tracks.length
  document.querySelector('aside').classList.toggle('hasMedia',!!count)
  $('filter').hidden = !count
  $('profile').hidden = !tr().buffer
  if(!count) $('filter').value=''
  tracks.forEach((song, i) => {
    let b = document.createElement('button');
    b.className = 'track' + (index == i ? ' active' : '');
    b.innerHTML = '<img alt="" class="art"><span class="body"><span class="name"></span><small></small></span>' + icon('waves')
    b.querySelector('img').src = song.media && (song.media.cover || song.media.background) ?
        (song.media.cover || song.media.background).img.src : thumbs[song.t]
    b.querySelector('.name').textContent = song.title || song.n;
    b.querySelector('small').textContent = song.buffer ?
      (song.master?'★ ':'') + song.label + ' · ' + song.type + ' · ' + clock(song.d) : 'MẪU · ' + clock(song.d)
    b.hidden = !song.buffer && !!count
    if (song.buffer && $('filter').value) b.hidden = !matches(song)
    b.onclick = () => select(i);
    b.title = song.filename || song.n;
    $('tracks').append(b)
  })
  $('song').value = tr().title === undefined ? tr().n : tr().title
  $('artist').value = tr().artist === undefined ? 'TriTon Studio' : tr().artist
  syncExport()
  $('trackname').textContent = tr().n
  $('infotitle').textContent = tr().buffer ? 'Tệp trên thiết bị' : 'Bản mẫu im lặng'
  $('hint').textContent = tr().buffer ? tr().type + ' · ' + tr().buffer.sampleRate + ' Hz · ' + tr().buffer.numberOfChannels + ' kênh.' : 'Nhập tệp để nghe và xuất MP4. Nháp tự lưu trên máy.'
  $('remove').hidden = !tr().buffer
  if (index === 0) { $('tracks').scrollTop = 0; $('tracks').scrollLeft = 0 }
}
$('remove').onclick = () => {
  if (!tr().buffer || busy || importing) return
  stop()
  dialog('Gỡ bản thu','<p id="removeWhat"></p><div class="actions"><button class="outline" id="keepTrack">Giữ lại</button><button class="outline remove" id="dropTrack">Gỡ bản thu</button></div>')
  const last=projectTracks().length===1
  $('removeWhat').textContent=tr().filename+' · '+tr().label+'. Tệp gốc vẫn được giữ.'+
    (last?' Bản nháp cuối vẫn có trong Dự án.':' Bản thu sẽ được gỡ khỏi bản nháp.')
  $('keepTrack').onclick=()=>$('modal').close()
  $('dropTrack').onclick=removeCurrent
}

async function removeCurrent() {
  $('modal').close()
  if(projectTracks().length===1) {
    await newProject()
    return
  }
  const removed = tracks.splice(index,1)[0]
  freePictures(removed.media)
  const remaining = tracks.find(s=>s.song===removed.song)
  if(remaining && removed.master) remaining.master=true
  $('filter').value=''
  select(Math.max(0,Math.min(index, tracks.filter(s=>s.buffer).length-1)))
  note('Đã gỡ khỏi dự án. Tệp gốc vẫn ở trên máy.')
}

function select(i) {
  stop();
  needsReselect = false
  index = i;
  pos = 0;
  theme = tr().t;
  if(tr().settings) apply(tr().settings)
  $('zoom').value = 1;
  makePeaks();
  list();
  settings(); changed(false)
}

function audioContext() {
  if (!ctx) {
    ctx = new AudioContext({
      sampleRate: 44100
    });
    gain = ctx.createGain();
    gain.connect(ctx.destination);
    volume()
  }
  return ctx
}

function volume() {
  paintControls()
  if (gain) gain.gain.value = muted ? 0 : $('vol').value / 100;
  $('mute').innerHTML = icon(muted || !Number($('vol').value) ? 'silent' : 'speaker')
}
async function openFiles(files, parent=null) {
  if (!files.length || busy || importing || $('planModal').open || $('statsModal').open || $('modal').open || projectBusy) return
  if(!native) await ready
  let issue=''
  let id = ++token,
    ok = 0,
    err = 0;
  stop();
  importing = true
  syncExport()
  note('Đang đọc âm thanh trên thiết bị…')
  try {
    const engine = audioContext()
    for (let f of files) {
      if (id !== token || busy) return
      if (f.size > 120 * 1024 * 1024) {
        err++;
        continue
      }
      try {
        let buf = await engine.decodeAudioData(await f.arrayBuffer());
        if (id !== token || busy) return;
        if (!buf.duration || buf.duration > 1800 || buf.numberOfChannels > 2) {
          err++;
          continue
        };
        if (tracks.length-3 >= 64 || projectLength()+buf.duration > 1800) {
          note('Dự án hỗ trợ tối đa 64 bản thu và tổng cộng 30 phút.')
          return
        }
        const audio = await storeFile(f)
        if (id !== token || busy) return
        if(!fitsProject(audio,f.size)) throw Error('Dự án quá lớn.')
        $('filter').value=''
        if(!projectTracks().length && projectName==='Dự án mới') {
          const title=f.name.replace(/\.[^.]+$/,'').trim()
          if(title) projectName=Array.from(title).slice(0,80).join('')
        }
        tracks.unshift({
          ...newRecord(parent,audio,f.size),
          filename: f.name,
          n: f.name.replace(/\.[^.]+$/, '') || f.name,
          d: buf.duration,
          buffer: buf,
          type: f.name.split('.').pop().toUpperCase().slice(0, 8),
          t: theme
        });
        ok++;
        select(0)
        await flushDraft()
      } catch (e) {
        if(e.name!=='EncodingError') issue=e.message
        err++
      }
    }
    note((ok ? 'Đã nhập ' + ok + ' tệp. ' : '') + (err ? 'Không đọc được ' + err + ' tệp. '+(issue||'Hỗ trợ mono/stereo, tối đa 120 MB mỗi tệp và tổng cộng 30 phút.') : ''))
  } catch (e) {
    note('Không thể đọc âm thanh. Hãy kiểm tra thiết bị phát.')
  } finally {
    // An older decoder must never unlock the controls for a newer import.
    if (id === token) {
      importing = false
      needsReselect = !ok && !!tr().buffer
      if (needsReselect) {
        $('hint').textContent = 'Không đọc được tệp mới. Chọn lại bài trong Thư viện để xuất.'
      }
      syncExport()
    }
  }
}

function stop() {
  playing = false;
  if (source) {
    source.onended = null;
    source.stop();
    source.disconnect();
    source = null
  }
  $('play').innerHTML = icon('play')
}

function tick() {
  if (!playing) return
  pos = (tr().buffer ? ctx.currentTime : performance.now() / 1000) - stamp
  if (pos >= dur()) {
    stop();
    if (loop) {
      pos = 0;
      startPlay();
      return
    }
    pos = dur()
  }
  draw();
  if (playing) frame = requestAnimationFrame(tick)
}
let frame
async function startPlay() {
  if (busy) return
  if (pos >= dur()) pos = 0
  if (tr().buffer) {
    let a = audioContext();
    let old = tr();
    try {
      await a.resume()
    } catch {
      note('Chưa thể phát âm thanh. Hãy kiểm tra thiết bị phát.');
      return
    }
    if (busy || old !== tr() || playing) return;
    source = a.createBufferSource();
    source.buffer = tr().buffer;
    source.connect(gain);
    source.start(0, pos)
  }
  stamp = (tr().buffer ? ctx.currentTime : performance.now() / 1000) - pos;
  playing = true;
  $('play').innerHTML = icon('pause');
  cancelAnimationFrame(frame);
  tick()
}

function seek(v) {
  let is = playing;
  stop();
  pos = lim(v, 0, dur());
  draw();
  if(tr().buffer) changed(false)
  if (is && pos < dur()) startPlay()
}
$('play').onclick = () => {
  if (playing) {
    stop();
    draw()
    if(tr().buffer) changed(false)
  } else startPlay()
}
$('loop').onclick = () => {
  loop = !loop;
  $('loop').classList.toggle('lit', loop);
  $('loop').setAttribute('aria-pressed', loop);
  note(loop ? 'Đã bật lặp lại' : 'Đã tắt lặp lại')
}
$('start').onclick = () => seek(0);
$('back').onclick = () => seek(pos - 10);
$('forward').onclick = () => seek(pos + 10)
$('mute').onclick = () => {
  if (+$('vol').value === 0) {
    $('vol').value = 75;
    muted = false
  } else muted = !muted;
  volume();
  if (!tr().buffer) note('Mẫu chỉ có hình minh họa. Nhập tệp để nghe thử.')
}
$('vol').oninput = () => {
  muted = false;
  volume()
}
let resume = false

function slide(e) {
  let box = $('ruler').getBoundingClientRect();
  pos = lim(((e.clientX - box.left) / box.width * zoomSpan + zoomStart) * dur(), 0, dur());
  draw()
}
$('ruler').onpointerdown = e => {
  resume = playing;
  stop();
  drag = true;
  $('ruler').setPointerCapture(e.pointerId);
  slide(e)
}
$('ruler').onpointermove = e => {
  if (drag) slide(e)
}
$('ruler').onpointerup = $('ruler').onpointercancel = () => {
  drag = false;
  ruler();
  if(tr().buffer) changed(false)
  if (resume && pos < dur()) startPlay()
}
$('zoom').oninput = () => { paintControls(); ruler() };
$('larger').onclick = () => {
  $('zoom').stepUp(2);paintControls();
  ruler()
};
$('smaller').onclick = () => {
  $('zoom').stepDown(2);paintControls();
  ruler()
}
$('choose').onclick = () => $('files').click();
$('files').onchange = e => {
  openFiles([...e.target.files]);
  e.target.value = ''
}
document.ondragover = e => {
  e.preventDefault();
  document.querySelector('aside').classList.add('drag')
}
document.ondragleave = () => document.querySelector('aside').classList.remove('drag')
document.ondrop = e => {
  e.preventDefault();
  document.ondragleave();
  openFiles([...e.dataTransfer.files])
}
$('full').onclick = async () => {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await $('stage').requestFullscreen()
  } catch {
    note('Hãy mở tệp bằng trình duyệt hỗ trợ toàn màn hình.')
  }
}
$('stage').onclick = () => { if(!editing) $('play').click() }
$('themes').innerHTML = titles.map((s, i) => '<button class="theme"><img alt="" src="' + thumbs[i] + '">' + s + '</button>').join('')
$('swatches').innerHTML = colors.map((s, i) => '<button aria-label="' + ['Kem', 'Xanh lá', 'Xanh ngọc', 'Cam', 'Tím'][i] + '" class="swatch" style="--color:' + s + '"></button>').join('')
function setTheme(i) {
  theme = i
  if (tr().buffer) {
    tr().t = i
    const art = $('tracks').querySelector('.active img')
    if (art && !tr().media.cover && !tr().media.background) art.src = thumbs[i]
  }
}
group('themes', all('.theme'), i=>{
  if(tr().buffer) {
    const old=tr().media.background
    delete tr().media.background
    delete design().sequence;tr().sequenceSizes={};resetBackgroundPreview()
    if(old) freePictures({old})
  }
  setTheme(i)
  list()
});
group('swatches', all('.swatch'), i => tint = i);
group('modes', all('#modes button'), i => mode = i);
group('fps', all('#fps button'), i => fps = [24, 30, 60][i])
$('renderQuality').onchange=$('renderBackend').onchange=()=>settings()
$('amp').oninput = $('rate').onchange = $('res').onchange = $('aspect').onchange = () => {
  settings()
  changed()
}

function options() {
  return {
    theme,
    tint,
    mode,
    fps,
    amp: +$('amp').value,
    res: $('res').selectedIndex,
    aspect: $('aspect').selectedIndex,
    rate: +$('rate').value
  }
}

function apply(o) {
  if (!o || ![0, 1, 2].includes(o.theme) || !colors[o.tint] || ![0, 1].includes(o.mode) || ![24, 30, 60].includes(o.fps) || ![4, 6, 12].includes(o.rate) || ![0, 1, 2, 3].includes(o.res)) return
  $('aspect').selectedIndex = [0,1,2].includes(o.aspect)?o.aspect:0
  setTheme(o.theme);
  tint = o.tint;
  mode = o.mode;
  fps = o.fps;
  $('amp').value = o.amp;
  $('res').selectedIndex = o.res;
  $('rate').value = o.rate
}
$('reset').onclick = () => {
  apply({
    theme: 0,
    tint: 0,
    mode: 0,
    amp: 65,
    res: 1,
    rate: 6,
    fps: 30
  });
  settings(); changed()
  note('Đã khôi phục mặc định. Bấm Lưu để ghi nhớ.')
}
let settingsKey='triton_s06'
$('save').onclick = () => {
  try {
    localStorage.setItem(settingsKey, JSON.stringify(options()));
    note('Đã lưu cấu hình trên máy này.')
  } catch {
    note('Trình duyệt đang chặn lưu cục bộ. Vui lòng kiểm tra quyền ghi.')
  }
}

function modal(title, html) {
  $('modal').classList.remove('music','health','lyricsWide','typeWide','tplWide')
  $('dialogtitle').textContent = title;
  $('dialogbody').innerHTML = html;
  if (!$('modal').open) $('modal').showModal()
}
$('close').onclick = () => $('modal').close()
$('modal').addEventListener('close',()=>{
  if($('modal').open) return
  if($('modal').classList.contains('music')) $('dialogbody').textContent=''
  $('modal').classList.remove('wide','music','health','lyricsWide','typeWide','tplWide')
})
$('song').oninput = () => {
  tr().title = $('song').value;
  $('tracks').children[index].querySelector('.name').textContent=tr().title||tr().n
  changed()
  poster(); visual()
}
$('artist').oninput = () => {
  tr().artist = $('artist').value; changed()
  poster(); visual()
}
$('guide').onclick = () => modal('TriTon Music Studio', '<p>Nhập tệp WAV, MP3, FLAC hoặc OGG từ máy. Tối đa 120 MB mỗi tệp mono hoặc stereo. Mỗi dự án tối đa 64 bản thu, 30 phút và 512 MB. Ba mẫu chỉ dùng để xem bố cục.</p><p>Thiết kế cho phép kéo chữ, đặt phông, hiệu ứng nền và logo. Nhập lời từ LRC hoặc TXT. Mỗi tỷ lệ có bố cục chữ riêng. Lịch sử ghi lại các MP4 đã xuất trên máy. Chọn Giữ bản dựng trên máy khi xuất để mở lại thiết kế trong dự án riêng.</p><p>Dự án (Ctrl+O) mở tệp hoặc khôi phục nháp. Lưu (Ctrl+S) tạo tệp .triton có cả nhạc và ảnh. Nháp lưu cục bộ sau mỗi lần chỉnh sửa. Vào Dự án → Sao lưu và phục hồi để chuyển trọn kho sang máy khác.</p><p>Toàn kho tìm bài trong các dự án và lịch sử xuất của kho đang mở. Chọn Nhập hàng loạt để kiểm tra tệp trùng trước khi thêm. Kiểm tra kho đối chiếu âm thanh, hình và video, cho xem trước tệp đúng để liên kết lại. Chọn Hồ sơ &amp; bản thu để thêm phiên bản, chọn bản chính và ghi quyền theo kênh. Xuất loạt mặc định chọn các bản chính.</p><p>Phát hành lưu lịch và URL của từng MP4. Thống kê cho phép ghi lượt xem thủ công sau 48 giờ, 7 ngày và 28 ngày với bài đã xác nhận đăng. Chọn kênh và bấm vào bài để nhập số.</p><p>Phím cách để phát hoặc dừng, phím mũi tên để tua 5 giây. Bấm lên dòng thời gian để đổi vị trí. Có thể xóa tên bài và nghệ sĩ nếu muốn ẩn chữ.</p><p>Xuất toàn bộ bài với nền, chữ và dạng sóng hoặc phổ tần đã chọn. Âm lượng nghe thử không thay đổi âm thanh xuất. Cần FFmpeg và FFprobe trên máy.</p>')
$('modal').oncancel = e => {
  if (busy || projectBusy || batchActive) e.preventDefault()
}
const ready = new Promise(resolve => new QWebChannel(qt.webChannelTransport, channel => {
  native = channel.objects.studio
  let renderStats=null
  native.renderStats.connect(raw=>{try{renderStats=JSON.parse(raw)}catch{renderStats=null}})
  native.historyError.connect(msg=>historyWarning=msg)
  window.projectApi=channel.objects.projects
  projectApi.backgroundReady.connect(receiveBackground)
  native.progress.connect(p => updateProgress(p, 'Đang dựng video'))
  native.done.connect((ok, message) => {
    busy = false;
    if (batchComplete) {
      renderStats=null
      const next=batchComplete
      batchComplete=null
      next({ok,message})
      return
    }
    $('close').hidden = false;
    $('dialogtitle').textContent = ok ? 'Đã xuất MP4' : 'Chưa xuất video'
    $('dialogbody').textContent = ''
    let text = document.createElement('p');
    text.textContent = message+(historyWarning?' · Không ghi được lịch sử. '+historyWarning:'');
    $('dialogbody').append(text)
    if (ok) {
      if(renderStats){const r=renderStats;const detail=document.createElement('p');detail.className='sub';detail.textContent=r.encoder+' · '+r.width+'×'+r.height+' · '+r.elapsed_s+'s · '+r.render_fps+' fps dựng · A/V Δ '+r.av_delta_ms+' ms · '+(r.file_bytes/1048576).toFixed(1)+' MiB';$('dialogbody').append(detail)}
      let b = document.createElement('button');
      b.className = 'primary';
      b.textContent = 'Mở thư mục';
      b.onclick = () => native.showOutput();
      const plan=button($('dialogbody'),'Phát hành',()=>{
        $('modal').close()
        showReleases()
      })
      plan.style.marginRight='8px'
      $('dialogbody').append(b)
    }
    renderStats=null
  })
  syncExport()
  resolve()
}))

function call(method, ...args) {
  return new Promise(resolve => native[method](...args, resolve))
}

function updateProgress(p, label) {
  if (!$('meter')) return;
  $('meter').value = p;
  $('status').textContent = batchPrefix + label + ' · ' + p + '%'
}
async function writeChunk(key, bytes) {
  if (cancelled) throw Error('Đã hủy.')
  let pieces = []
  for (let i = 0; i < bytes.length; i += 8192) pieces.push(String.fromCharCode(...bytes.subarray(i, i + 8192)))
  if (!await call('appendData', key, btoa(pieces.join('')))) throw Error(cancelled ? 'Đã hủy.' : 'Không thể ghi dữ liệu tạm.')
}
async function exportVideo(keep=!!($('keepBuild') && $('keepBuild').checked)) {
  if (busy || $('export').disabled) throw Error('Chưa sẵn sàng xuất.')
  stop();
  busy = true;
  token++;
  cancelled = false
  if(!batchActive) historyWarning=''
  $('close').hidden = true
  const buf = tr().buffer,
    samples = buf.length,
    hz = buf.sampleRate,
    channels = buf.numberOfChannels
  const cfg = {
    ...options(),
    ...renderPolicy(),
    batch: batchActive,
    samples,
    hz,
    channels,
    title: tr().title === undefined ? tr().n : tr().title,
    color: colors[tint]
  }
  if(keep) cfg.keep=keepBuild()
  $('dialogbody').innerHTML = '<p id="status">Đang chuẩn bị…</p><progress id="meter" max="100" value="0"></progress><button class="outline" id="cancel">Hủy xuất</button>'
  $('cancel').onclick = () => {
    if (batchActive) batchStop = true
    cancelled = true;
    $('cancel').disabled = true;
    $('status').textContent = 'Đang hủy…';
    native.cancel()
  }
  try {
    await fontsReady
    const canvas = document.createElement('canvas')
    const [width,height]=dimensions(cfg)
    canvas.width=width; canvas.height=height
    movieConfig(cfg)
    paintBase(canvas,0,true)
    const error = await call('begin', JSON.stringify(cfg), canvas.toDataURL('image/jpeg', .96).split(',')[1])
    canvas.width = 0
    if (error) throw Error(error)
    await sendLayers(cfg)
    // Convert only the user-selected buffer. Preview gain and mute never affect the master.
    const left = buf.getChannelData(0),
      right = channels === 2 ? buf.getChannelData(1) : null
    for (let start = 0; start < samples; start += 65536) {
      const count = Math.min(samples - start, 65536),
        data = new Int16Array(count * channels)
      for (let i = 0; i < count; i++) {
        data[i * channels] = lim(Math.round(left[start + i] * 32768), -32768, 32767)
        if (right) data[i * 2 + 1] = lim(Math.round(right[start + i] * 32768), -32768, 32767)
      }
      await writeChunk('source.pcm', new Uint8Array(data.buffer))
      updateProgress(Math.round(100 * (start + count) / samples), 'Đang chuẩn bị âm thanh')
    }
    const frames = Math.ceil(samples * fps / hz)
    const wave=cfg.mv.visualizer?cfg.mv.visualizer.source==='wave':!cfg.mode
    const peakIndex=wave?await buildPeakIndex(left,right||left,()=>cancelled,()=>new Promise(r=>setTimeout(r,0))):null
    for (let base = 0; base < frames; base += 80) {
      const n = Math.min(80, frames - base),
        pack = new Uint8Array(n * 154)
      for (let i = 0; i < n; i++) pack.set(cfg.mv.visualizer?measureAdvanced((base+i)/fps,cfg.mv.visualizer,peakIndex):measure((base+i)/fps,peakIndex), i * 154)
      await writeChunk('heights.bin', pack)
      updateProgress(Math.round((base + n) * 100 / frames), 'Đang phân tích hình ảnh')
    }
    if (cancelled || !await call('finish')) throw Error(cancelled ? 'Đã hủy.' : 'Dữ liệu chưa đầy đủ.')
  } catch (e) {
    native.cancel();
    busy = false;
    $('close').hidden = false;
    $('dialogtitle').textContent = 'Chưa xuất video'
    $('dialogbody').textContent = e.message
    throw e
  }
}
$('export').onclick = () => {
  if (busy || $('export').disabled) return
  token++
  modal('Xuất video', '<p>Xuất toàn bộ bài, không thay đổi âm lượng theo nút nghe thử.</p><div class="summary"></div>'+renderChoices()+keepControl()+'<button class="primary" id="render">Chọn nơi lưu và xuất</button>')
  const params = {
    'Tệp nguồn': tr().filename,
    'Phụ đề': design().cues.length+' mốc',
    'Hiển thị': mode ? 'Phổ tần' : 'Dạng sóng',
    'Nền': design().sequence?sequenceLabel(design().sequence):tr().media.background?'Ảnh riêng':titles[theme],
    'Tỷ lệ': $('aspect').value,
    'Độ phân giải': $('res').value,
    'Tốc độ khung hình': fps + ' fps',
    'Bitrate mục tiêu': effectiveRate() + ' Mbps',
    'Định dạng': 'MP4 · H.264 / AAC',
    'Thời lượng': clock(dur())
  }
  Object.entries(params).forEach(([k, v]) => {
    let line = document.createElement('div');
    line.className = 'row spread';
    line.textContent = k;
    let b = document.createElement('b');
    b.textContent = v;
    if(k==='Bitrate mục tiêu')b.id='exportTarget'
    line.append(b);
    document.querySelector('#dialogbody .summary').append(line)
  })
  bindRenderChoices()
  $('render').onclick = () => exportVideo().catch(() => {})
}
function silentTestFile(name='Thử im lặng.wav',hz=44100) {
  const wav = new ArrayBuffer(88244),
    d = new DataView(wav)
  const tag = (offset, t) => [...t].forEach((s, i) => d.setUint8(offset + i, s.charCodeAt(0)))
  tag(0, 'RIFF');
  d.setUint32(4, 88236, true);
  tag(8, 'WAVEfmt ');
  d.setUint32(16, 16, true)
  d.setUint16(20, 1, true);
  d.setUint16(22, 1, true);
  d.setUint32(24, hz, true);
  d.setUint32(28, hz*2, true)
  d.setUint16(32, 2, true);
  d.setUint16(34, 16, true);
  tag(36, 'data');
  d.setUint32(40, 88200, true)
  return new File([wav], name, {type: 'audio/wav'})
}

// Exercise the packaged view and export bridge with one second of digital silence.
async function testStudio() {
  await ready;
  await fontsReady
  if (!$('export').disabled) throw Error('Demo export should be disabled')
  const good = silentTestFile()
  const bad = new File(['invalid'], 'Hỏng.wav', {type: 'audio/wav'})
  const failures = []
  $('themes').children[1].click()
  await openFiles([good])
  if (!tr().buffer || $('export').disabled) throw Error('WAV decoding failed')
  if (theme !== 1) failures.push('Import reset theme')
  const original = tr()
  $('themes').children[2].click()
  select(1)
  select(0)
  if (theme !== 2) failures.push('Reselect reset theme')
  const reading = openFiles([bad])
  if (!$('export').disabled) failures.push('Stale export during import')
  await reading
  if (!$('export').disabled || tr() !== original) failures.push('Invalid input not isolated')
  $('tracks').children[0].click()
  if ($('export').disabled || tr() !== original) failures.push('Reselect failed')
  if (failures.length) throw Error(failures.join(', '))
  await testProjects(good)
  await testSlidesBackground()
  await testAnimation()
  await testVisualizer()
  await testLyricsEditor()
  await testTypography()
  await testTemplates()
  seek(.5)
  if (pos !== .5) throw Error('Seek failed')
  mode = 1;
  fps = 30;
  $('res').selectedIndex = 0;
  settings()
  if (!measure(.5).every(v => v === 4)) throw Error('Unexpected spectrum')
  $('export').click()
  if (!$('dialogbody').textContent.includes(good.name)) throw Error('Missing source filename')
  if($('keepBuild').checked) throw Error('Retention must be opt-in')
  $('keepBuild').click()
  await exportVideo()
}
document.onkeydown = e => {
  if (busy || $('modal').open || $('planModal').open || $('statsModal').open || projectBusy) return
  if (e.ctrlKey && ['KeyO','KeyS'].includes(e.code)) {
    e.preventDefault()
    $(e.code==='KeyS'?'saveProject':'projects').click()
    return
  }
  if (['INPUT','SELECT','BUTTON','TEXTAREA'].includes(e.target.tagName)) return;
  if (e.code == 'Space') {
    e.preventDefault();
    $('play').click()
  }
  if (e.key == 'ArrowRight' || e.key == 'ArrowLeft') {
    e.preventDefault();
    seek(pos + (e.key == 'ArrowLeft' ? -5 : 5))
  }
}
try {
  apply(JSON.parse(localStorage.getItem('triton_s06')))
} catch {}
makePeaks();
list();
settings()
const fontsReady = Promise.all([document.fonts.load('84px StudioSerif'), document.fonts.load('700 19px Inter')]).then(settings)
new ResizeObserver(ruler).observe($('ruler'))
