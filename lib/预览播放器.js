// 预览播放器（共用工具）：代码视频预览页的播放条、版本切换、倍速、自由视角、自动重播、配乐切换。
// 用法：页面最后先挂本期的版本表（window.PREVIEW = {...}，见同目录“版本表模板.js”），再挂本文件。说明见同目录 README.md。
// 只挂在预览页；4K 导出页不挂。
//
// 依赖页面里的全局（页面自己的播放循环照常写，本工具只在外面加控件）：
//   必需：render(t)、DUR、cur（当前秒，let）、playing（是否在放，let）、snd（<audio>）、out（画面 canvas，或 id="out"）
//   自由视角（可选，三维页面才有）：camAt(t) → {p,l,fov}、shake(t)、camera、THREE；PREVIEW.focus 给一个“按 G 转向”的目标
// 页面点击画面 = 播放/暂停（out 的 click），播放到头会把 playing 置为 false——本工具据此做自动重播。
(function () {
  const P = window.PREVIEW || {};
  const VERSIONS = P.versions || [];                 // [['v3', '一句改动', '文件名.html'], ...]，最新在最上面
  const file = decodeURIComponent(location.pathname).split('/').pop();
  // 同一个页面可用查询串区分版本（如 作品.html?lang=en）：先按“文件名+查询串”找，找不到再按文件名找
  const fileQ = file + decodeURIComponent(location.search);
  const matchV = () => VERSIONS.find(v => v[2] === fileQ) || VERSIONS.find(v => v[2] === file);
  const thisV = matchV();
  const TRACKS = (thisV && thisV[3]) || P.tracks || [];   // [['配乐名', 'audio/xx.wav'], ...]；版本表某一行可带第 4 项，只给那一版用；两版以上才显示切换按钮
  const BAR_H = 56;
  const $ = (tag, css, props) => Object.assign(document.createElement(tag), { style: css }, props || {});
  const OUT = (typeof out !== 'undefined' && out) || document.getElementById('out');
  const has3D = typeof camAt === 'function' && typeof camera !== 'undefined' && typeof THREE !== 'undefined';

  // ---------- 页面自带的细进度条和提示让位，画面上移，不被播放条盖住 ----------
  for (const id of ['bar', 'tip']) { const el = document.getElementById(id); if (el) el.style.display = 'none'; }
  const aspect = P.aspect || OUT.width / OUT.height;
  Object.assign(OUT.style, { inset: `0 0 ${BAR_H}px 0`, maxHeight: `calc(100vh - ${BAR_H}px)`, maxWidth: `calc((100vh - ${BAR_H}px) * ${aspect.toFixed(4)})` });

  // ---------- 版本下拉：切到别的版本时停在同一秒、保留倍速 ----------
  if (VERSIONS.length) {
    const here = (matchV() || VERSIONS[0])[0];
    const sel = $('select', 'position:fixed;top:8px;left:8px;z-index:9;background:#111;color:#ccc;border:1px solid #444;font:13px sans-serif;padding:3px 6px;max-width:46vw');
    for (const [v, note] of VERSIONS) sel.appendChild($('option', '', { value: v, textContent: v + '　' + note, selected: v === here }));
    sel.addEventListener('change', () => { const v = VERSIONS.find(x => x[0] === sel.value); location.href = v[2] + '#t=' + cur.toFixed(2) + '&r=' + rate + '&loop=' + (REP ? 1 : 0) + '&m=' + mi; });
    document.body.appendChild(sel);
  }

  // ---------- 底部播放条 ----------
  const bar = $('div', `position:fixed;left:0;right:0;bottom:0;height:${BAR_H}px;z-index:9;display:flex;align-items:center;gap:14px;padding:0 18px;background:#0b0b0d;border-top:1px solid #222;font:14px -apple-system,"PingFang SC",sans-serif;color:#ddd;box-sizing:border-box`);
  const btnCss = 'background:#1c1c20;color:#eee;border:1px solid #3a3a40;border-radius:6px;padding:6px 12px;font:inherit;cursor:pointer;white-space:nowrap';
  const playBtn = $('button', btnCss + ';width:46px', { textContent: '▶', title: '播放 / 暂停（空格）' });
  const time = $('span', 'font:600 14px Menlo,monospace;min-width:116px;text-align:center');
  const seek = $('input', 'flex:1;accent-color:#ffb27a;height:22px;cursor:pointer', { type: 'range', min: 0, max: DUR, step: 1 / 30, value: 0 });
  const speedSel = $('select', btnCss + ';padding:5px 8px', { title: '播放速度' });
  for (const r of [0.1, 0.25, 0.5, 0.75, 1, 1.5, 2]) speedSel.appendChild($('option', '', { value: r, textContent: r + '×' }));
  const repBtn = $('button', btnCss, { title: '播到结尾自动从头再放（L）' });
  const musBtn = $('button', btnCss, { title: '切换配乐（停在同一秒）' });
  const freeBtn = $('button', btnCss, { textContent: '自由视角', title: '拖动画面转视角、WASD 移动（F）' });
  bar.append(playBtn, time, seek, $('span', 'color:#888', { textContent: '速度' }), speedSel, repBtn);
  // 页面自己已经做了配乐切换 / 自动重播按钮的（旧版本页），就不重复加
  const pageOwnMus = !!document.getElementById('mus'), pageOwnRep = !!document.getElementById('rep');
  if (pageOwnRep) repBtn.style.display = 'none';
  if (TRACKS.length > 1 && !pageOwnMus) bar.append(musBtn);
  if (has3D) bar.append(freeBtn);
  document.body.appendChild(bar);
  for (const el of [playBtn, freeBtn, speedSel, seek, repBtn, musBtn]) el.addEventListener(el === seek || el === speedSel ? 'change' : 'click', () => el.blur());   // 点完让出焦点，空格始终只管播放/暂停

  let rate = 1;
  function setRate(r) { rate = r; speedSel.value = String(r); snd.playbackRate = r; snd.preservesPitch = r >= 0.5; }   // 很慢时让声音跟着变低沉，比拉伸的电音好听
  speedSel.addEventListener('change', () => setRate(parseFloat(speedSel.value)));
  playBtn.addEventListener('click', () => OUT.click());
  let seeking = false;
  seek.addEventListener('input', () => { seeking = true; cur = parseFloat(seek.value); snd.currentTime = cur; if (!playing && window.render) render(cur); });
  seek.addEventListener('change', () => { seeking = false; });

  // ---------- 自动重播 ----------
  let REP = P.loop !== undefined ? !!P.loop : true;
  function setRep(on) { REP = on; repBtn.textContent = '重播：' + (on ? '开' : '关'); repBtn.style.background = on ? '#3a2a1c' : '#1c1c20'; }
  repBtn.addEventListener('click', () => setRep(!REP));

  // ---------- 配乐切换 ----------
  let mi = 0;
  function setTrack(k) {
    if (!TRACKS.length) return;
    mi = k % TRACKS.length; const tc = cur, pl = !snd.paused;
    snd.src = TRACKS[mi][1]; snd.currentTime = tc; snd.playbackRate = rate; if (pl) snd.play().catch(() => {});
    musBtn.textContent = '配乐：' + TRACKS[mi][0];
  }
  musBtn.addEventListener('click', () => setTrack(mi + 1));

  // 没有声音文件时页面按真实时间走，这里按倍速补回差值；播到头且开着重播就从头再来
  let lastNow = performance.now(), lastCur = cur, wasPlaying = false;
  (function tick(now) {
    if (playing && snd.paused && cur > lastCur && !seeking) cur = Math.min(DUR, lastCur + (now - lastNow) / 1000 * rate);
    if (REP && !pageOwnRep && wasPlaying && !playing && cur >= DUR - 0.1) { cur = DUR; OUT.click(); }   // 页面的点击逻辑会在 cur ≥ DUR 时从 0 开始
    wasPlaying = playing; lastNow = now; lastCur = cur;
    playBtn.textContent = playing ? '❚❚' : '▶';
    time.textContent = cur.toFixed(2) + ' / ' + DUR.toFixed(2);
    if (!seeking) seek.value = cur;
    requestAnimationFrame(tick);
  })(performance.now());
  addEventListener('keydown', e => { if (e.target.tagName !== 'SELECT' && e.target.tagName !== 'INPUT' && e.key.toLowerCase() === 'l') setRep(!REP); });

  // ---------- 自由视角（只在三维页面出现）----------
  if (has3D) {
    const film = { camAt: window.camAt, shake: window.shake };
    const fc = { on: false, p: new THREE.Vector3(), yaw: 0, pitch: 0, fov: 40, speed: P.freeSpeed || 500 };
    const keys = new Set();
    const focus = P.focus || null;                   // { name: '三体行星', get: () => ship.position }
    const fwd = () => new THREE.Vector3(Math.cos(fc.pitch) * Math.sin(fc.yaw), Math.sin(fc.pitch), Math.cos(fc.pitch) * Math.cos(fc.yaw));
    function lookAt(target) { const d = new THREE.Vector3().subVectors(target, fc.p).normalize(); fc.yaw = Math.atan2(d.x, d.z); fc.pitch = Math.asin(Math.max(-1, Math.min(1, d.y))); }
    function fromFilm() { const c = film.camAt(cur); fc.p.set(...c.p); fc.fov = c.fov; lookAt(new THREE.Vector3(...c.l)); }   // 从影片机位接手（当前这一秒）
    const help = $('div', 'position:fixed;top:40px;left:8px;z-index:9;display:none;background:#000b;color:#ddd;font:13px/1.7 -apple-system,"PingFang SC",sans-serif;padding:8px 12px;border-radius:6px;pointer-events:none;white-space:pre');
    const tags = $('canvas', 'position:fixed;z-index:8;pointer-events:none;display:none');
    document.body.append(help, tags);
    function setFree(on) {
      fc.on = on;
      if (on) {
        fromFilm();
        window.camAt = () => { const f = fwd(); return { p: fc.p.toArray(), l: fc.p.clone().add(f).toArray(), fov: fc.fov, roll: 0 }; };
        window.shake = () => [0, 0, 0];
      } else { window.camAt = film.camAt; window.shake = film.shake; }
      freeBtn.style.background = on ? '#8fc4ff' : '#1c1c20'; freeBtn.style.color = on ? '#111' : '#eee';
      freeBtn.textContent = on ? '回到影片机位' : '自由视角';
      help.style.display = tags.style.display = on ? 'block' : 'none';
      OUT.style.cursor = on ? 'grab' : 'pointer';
    }
    freeBtn.addEventListener('click', () => setFree(!fc.on));
    let drag = null;                                   // 拖动转视角：自由视角下点画面不再触发播放/暂停
    OUT.addEventListener('mousedown', e => { if (fc.on) { drag = [e.clientX, e.clientY]; OUT.style.cursor = 'grabbing'; } });
    addEventListener('mousemove', e => {
      if (!drag) return;
      fc.yaw -= (e.clientX - drag[0]) * 0.004; fc.pitch = Math.max(-1.55, Math.min(1.55, fc.pitch - (e.clientY - drag[1]) * 0.004));
      drag = [e.clientX, e.clientY];
    });
    addEventListener('mouseup', () => { if (drag) { drag = null; OUT.style.cursor = 'grab'; } });
    addEventListener('click', e => { if (fc.on && e.isTrusted && e.target === OUT) e.stopImmediatePropagation(); }, true);
    OUT.addEventListener('wheel', e => { if (!fc.on) return; e.preventDefault(); fc.speed = Math.max(0.05, Math.min(5000, fc.speed * (e.deltaY < 0 ? 1.25 : 0.8))); }, { passive: false });
    addEventListener('keydown', e => {
      if (e.target.tagName === 'SELECT' || e.target.tagName === 'INPUT') return;
      const k = e.key.toLowerCase();
      if (k === 'f') { setFree(!fc.on); return; }
      if (!fc.on) return;
      if (k === 'g' && focus) lookAt(focus.get().clone());
      else if (k === 'r') fromFilm();
      else if (k === '=' || k === '+') fc.fov = Math.max(5, fc.fov - 3);
      else if (k === '-') fc.fov = Math.min(100, fc.fov + 3);
      else keys.add(k);
    });
    addEventListener('keyup', e => keys.delete(e.key.toLowerCase()));
    addEventListener('blur', () => keys.clear());
    let lastT = performance.now();
    (function move(now) {
      const dt = Math.min(0.1, (now - lastT) / 1000); lastT = now;
      if (fc.on) {
        const f = fwd(), r = new THREE.Vector3().crossVectors(f, new THREE.Vector3(0, 1, 0)).normalize(), v = new THREE.Vector3();
        if (keys.has('w') || keys.has('arrowup')) v.add(f);
        if (keys.has('s') || keys.has('arrowdown')) v.sub(f);
        if (keys.has('d') || keys.has('arrowright')) v.add(r);
        if (keys.has('a') || keys.has('arrowleft')) v.sub(r);
        if (keys.has('e')) v.y += 1;
        if (keys.has('q')) v.y -= 1;
        if (v.lengthSq() > 0) fc.p.addScaledVector(v.normalize(), fc.speed * dt * (keys.has('shift') ? 5 : 1));
        if (!playing && window.render) render(cur);
        help.textContent = '自由视角' + (P.units ? '（单位：' + P.units + '）' : '') + '\n拖动画面：转视角　W/S：前进/后退　A/D：左/右　Q/E：下降/上升\nShift：加速 ×5　滚轮：移动速度（现在 ' + fc.speed.toFixed(2) + ' /秒）　+/-：缩放\n' + (focus ? 'G：转向' + focus.name + '　' : '') + 'R：回到这一秒的影片机位　F：退出' + (focus ? '\n离' + focus.name + ' ' + fc.p.distanceTo(focus.get()).toFixed(0) : '');
        drawTags();
      }
      requestAnimationFrame(move);
    })(lastT);
    function drawTags() {                              // 自由视角里标出目标，离得远时也找得到
      const b = OUT.getBoundingClientRect();
      if (tags.width !== Math.round(b.width) || tags.height !== Math.round(b.height)) { tags.width = Math.round(b.width); tags.height = Math.round(b.height); }
      Object.assign(tags.style, { left: b.left + 'px', top: b.top + 'px', width: b.width + 'px', height: b.height + 'px' });
      const x = tags.getContext('2d'); x.clearRect(0, 0, tags.width, tags.height);
      if (!focus) return;
      const v = focus.get().clone().project(camera); if (v.z > 1 || v.z < -1) return;
      const px = (v.x + 1) / 2 * tags.width, py = (1 - v.y) / 2 * tags.height;
      x.strokeStyle = '#7fd0ff'; x.lineWidth = 1.5; x.beginPath(); x.arc(px, py, 14, 0, Math.PI * 2); x.stroke();
      x.font = '600 14px -apple-system,"PingFang SC",sans-serif'; x.fillStyle = '#7fd0ff'; x.fillText(focus.name, px + 18, py - 10);
    }
  }

  // ---------- 从别的版本切过来：同一秒、同倍速、同样的重播和配乐 ----------
  const q = k => { const m = location.hash.match(new RegExp('[#&]' + k + '=([\\d.]+)')); return m ? parseFloat(m[1]) : null; };
  if (q('t') !== null) { cur = Math.min(DUR, q('t')); snd.currentTime = cur; if (window.render) render(cur); }
  setRate(q('r') || 1); setRep(q('loop') !== null ? q('loop') === 1 : REP);
  if (TRACKS.length > 1 && !pageOwnMus) { const m = q('m'); if (m) setTrack(m); else musBtn.textContent = '配乐：' + TRACKS[0][0]; }
})();
