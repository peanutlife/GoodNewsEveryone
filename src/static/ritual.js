/* The morning ritual: let go → today's good things → how do you feel → share.
   Step 1 never sends or stores what the reader writes. Step 3 records only the chosen
   feeling (the same anonymous /api/feel the page already uses). */
(function () {
  var dlg = document.getElementById('ritual'); if (!dlg) return;
  var steps = [].slice.call(dlg.querySelectorAll('.r-step'));
  var dots = [].slice.call(dlg.querySelectorAll('.r-dots i'));
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function go(n) {
    steps.forEach(function (s) { s.classList.toggle('on', +s.dataset.step === n); });
    dots.forEach(function (d, i) { d.className = i < n ? 'on' : ''; });
    dlg.dataset.step = n;
    var focusable = steps[n - 1].querySelector('textarea, .r-btn:not([hidden])');
    if (focusable) setTimeout(function () { focusable.focus({ preventScroll: true }); }, 50);
  }

  function open() {
    if (dlg.open) return;
    if (dlg.showModal) dlg.showModal(); else dlg.setAttribute('open', '');
    document.documentElement.classList.add('r-lock');
    go(1);
    if (window.gtag) gtag('event', 'ritual_start');
  }
  function close() { dlg.close ? dlg.close() : dlg.removeAttribute('open'); }
  dlg.addEventListener('close', function () {
    document.documentElement.classList.remove('r-lock');
    if (location.hash === '#ritual') { try { history.replaceState(null, '', location.pathname + location.search); } catch (e) {} }
  });
  document.querySelectorAll('[data-ritual-open]').forEach(function (b) { b.addEventListener('click', function (ev) { ev.preventDefault(); open(); }); });
  dlg.querySelectorAll('[data-r-close]').forEach(function (b) { b.onclick = close; });

  // ---- step 1: let it go (nothing leaves this browser) ----
  var ta = document.getElementById('r-txt'), fl = document.getElementById('r-float'), reply = document.getElementById('r-reply');
  var send = document.getElementById('r-send'), on1 = document.getElementById('r-on1'), skip1 = document.getElementById('r-skip1');
  var SEND = window.PEANUT_SENDOFFS || ["Said and gone. The rest of today is yours."];
  send.onclick = function () {
    var v = ta.value.trim(); if (!v) { ta.focus(); return; }
    fl.textContent = v; ta.value = ''; v = null;
    dlg.classList.add('r-sending'); send.hidden = true; skip1.hidden = true;
    fl.className = 'r-float ' + (reduce ? 'calm' : 'go');
    setTimeout(function () {
      fl.textContent = ''; fl.className = 'r-float'; dlg.classList.remove('r-sending'); dlg.classList.add('r-sent');
      reply.textContent = SEND[Math.floor(Math.random() * SEND.length)]; reply.hidden = false;
      on1.hidden = false; on1.focus({ preventScroll: true });
    }, reduce ? 400 : 2600);
  };
  function toStories() { go(2); show(1); }
  on1.onclick = toStories; skip1.onclick = toStories;

  // ---- step 2: the stories, one at a time ----
  var cards = [].slice.call(dlg.querySelectorAll('.r-card')), n = cards.length, cur = 1;
  var pos = document.getElementById('r-pos'), bar = document.getElementById('r-bar');
  var back = document.getElementById('r-back'), next = document.getElementById('r-next');
  function show(i) {
    cur = Math.max(1, Math.min(n, i));
    cards.forEach(function (c) { c.classList.toggle('on', +c.dataset.i === cur); });
    pos.textContent = 'Story ' + cur + ' of ' + n;
    bar.style.width = (cur / n * 100) + '%';
    back.disabled = cur === 1;
    next.textContent = cur === n ? 'Finish →' : 'Next →';
  }
  back.onclick = function () { show(cur - 1); };
  next.onclick = function () { if (cur < n) show(cur + 1); else go(3); };
  dlg.addEventListener('keydown', function (ev) {
    if (dlg.dataset.step !== '2') return;
    if (ev.key === 'ArrowRight') next.click(); else if (ev.key === 'ArrowLeft' && cur > 1) back.click();
  });
  var x0 = null, track = document.getElementById('r-track');
  track.addEventListener('touchstart', function (ev) { x0 = ev.touches[0].clientX; }, { passive: true });
  track.addEventListener('touchend', function (ev) {
    if (x0 === null) return; var dx = ev.changedTouches[0].clientX - x0; x0 = null;
    if (dx < -50) next.click(); else if (dx > 50 && cur > 1) back.click();
  }, { passive: true });

  // ---- step 3: check in, then share ----
  var done = document.getElementById('r-done'), bye = document.getElementById('r-bye');
  var BYE = {
    calmer: "Calmer is a good place to start from. Go enjoy the sun.",
    better: "Love that. Carry it into your day, and pass a little on.",
    same: "That's okay. Some days are steady days. Go gently.",
    meh: "Thanks for being honest. Be kind to yourself today; tomorrow brings ten more."
  };
  dlg.querySelectorAll('[data-rfeel]').forEach(function (b) {
    b.onclick = function () {
      var k = b.dataset.rfeel;
      dlg.querySelectorAll('[data-rfeel]').forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
      fetch('/api/feel', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ feeling: k }) }).catch(function () {});
      try { var mine = JSON.parse(localStorage.getItem('peanut.feel') || '{}'); mine[new Date().toISOString().slice(0, 10)] = k; localStorage.setItem('peanut.feel', JSON.stringify(mine)); } catch (e) {}
      bye.textContent = BYE[k] || BYE.calmer; done.hidden = false;
      if (window.gtag) gtag('event', 'ritual_complete', { feeling: k });
    };
  });
  document.getElementById('r-share').onclick = function () {
    var url = location.origin + '/?utm_source=share&utm_medium=ritual#ritual';
    var text = "I just started my day with 10 good things that happened in the world. Try the 2-minute morning ritual:";
    if (navigator.share) { navigator.share({ title: 'Peanutlife: good news, every morning', text: text, url: url }).catch(function () {}); }
    else if (navigator.clipboard) { navigator.clipboard.writeText(text + ' ' + url).then(function () { if (window.toast) toast('Link copied. Paste it anywhere.'); }); }
    if (window.gtag) gtag('event', 'share', { method: 'ritual' });
  };

  if (location.hash === '#ritual') open();
})();
