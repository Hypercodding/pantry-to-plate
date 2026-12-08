// app.js - shared code used by every page
// (talking to the API, login state, header/footer, login popup, small helpers)

// ---------- Small helpers ----------
function esc(text) {
  // Stops user text from being treated as HTML
  return String(text ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

function $(selector) { return document.querySelector(selector); }

function toast(message, isError = false) {
  const old = document.querySelector('.toast');
  if (old) old.remove();
  const el = document.createElement('div');
  el.className = 'toast' + (isError ? ' err' : '');
  el.textContent = message;
  document.body.appendChild(el);
  setTimeout(() => el.remove(), 3200);
}

const ICONS = {
  sparkle: '<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2l2.2 7.8L22 12l-7.8 2.2L12 22l-2.2-7.8L2 12l7.8-2.2z" fill="currentColor"/></svg>',
  camera: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/></svg>',
  pencil: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20h4L19 9l-4-4L4 16z"/></svg>',
  heart: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.5-7 10-7 10z"/></svg>',
  check: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12l5 5L20 7"/></svg>',
  x: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>',
  arrow: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
  back: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 12H5M11 6l-6 6 6 6"/></svg>',
  bowl: '<svg width="46" height="46" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 11h18a9 9 0 0 1-18 0z"/><path d="M8 7c0-1.5 1-1.5 1-3M12 7c0-1.5 1-1.5 1-3M16 7c0-1.5 1-1.5 1-3"/></svg>',
  plus: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>',
  trash: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13"/></svg>',
  star: '<svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z" fill="currentColor"/></svg>'
};

// Soft background colours for recipe picture placeholders
const TINTS = ['#FFF4D2', '#EEF0FF', '#E3F6F3', '#F3E8FF'];
function tintFor(text) {
  let n = 0;
  for (const c of String(text)) n += c.charCodeAt(0);
  return TINTS[n % TINTS.length];
}

// ---------- Login state (kept in the browser) ----------
const Auth = {
  token() { return localStorage.getItem('p2p_token'); },
  user() {
    try { return JSON.parse(localStorage.getItem('p2p_user')); } catch (e) { return null; }
  },
  save(token, user) {
    localStorage.setItem('p2p_token', token);
    localStorage.setItem('p2p_user', JSON.stringify(user));
  },
  logout() {
    localStorage.removeItem('p2p_token');
    localStorage.removeItem('p2p_user');
  }
};

// ---------- Talking to our API ----------
// api('/api/recipes/search', { method: 'POST', body: {...} })
async function api(path, { method = 'GET', body = null, form = null } = {}) {
  const headers = {};
  if (Auth.token()) headers.Authorization = 'Bearer ' + Auth.token();
  let payload;
  if (form) payload = form;                 // FormData (photo upload)
  else if (body) {
    headers['Content-Type'] = 'application/json';
    payload = JSON.stringify(body);
  }

  const res = await fetch(path, { method, headers, body: payload });
  let data = {};
  try { data = await res.json(); } catch (e) { /* empty reply */ }

  if (res.status === 401 && Auth.token()) Auth.logout(); // token expired
  if (!res.ok) {
    const err = new Error(data.message || data.error || 'Something went wrong.');
    err.status = res.status;
    err.code = data.error;
    throw err;
  }
  return data;
}

// ---------- What the user has (kept between pages) ----------
const Pantry = {
  get() {
    try { return JSON.parse(sessionStorage.getItem('p2p_pantry')) || { words: [], matched: [] }; } catch (e) { return { words: [], matched: [] }; }
  },
  set(data) { sessionStorage.setItem('p2p_pantry', JSON.stringify({ ...Pantry.get(), ...data })); },
  ids() { return Pantry.get().matched.map(m => m.id); },
  names() { return Pantry.get().matched.map(m => m.displayName); }
};

// ---------- Header and footer ----------
function renderHeader(active = '', { stepper = 0 } = {}) {
  window.__header = [active, { stepper }];
  const user = Auth.user();
  const steps = ['Add ingredients', 'Confirm', 'Recipes'];
  const stepperHtml = stepper ? `<nav class="stepper" aria-label="Progress">${steps.map((s, i) => {
    const n = i + 1;
    const cls = n < stepper ? 'done' : (n === stepper ? 'on' : '');
    const dot = n < stepper ? ICONS.check : n;
    return (i ? '<span class="bar"></span>' : '') + `<span class="${cls}" style="display:inline-flex;gap:8px;align-items:center"><span class="dot">${dot}</span>${s}</span>`;
  }).join('')}</nav>` : `<nav class="nav" aria-label="Main">
      <a href="/" class="${active === 'home' ? 'active' : ''}">Home</a>
      <a href="/add.html" class="${active === 'find' ? 'active' : ''}">Find recipes</a>
      <a href="/kitchen.html" class="${active === 'kitchen' ? 'active' : ''}">My Kitchen</a>
      ${user && user.role === 'admin' ? '<a href="/admin/">Admin</a>' : ''}
    </nav>`;

  const authHtml = user
    ? `<a href="/kitchen.html" style="display:flex;gap:10px;align-items:center;text-decoration:none;font-weight:800;color:var(--ink)"><span class="avatar">${esc(user.name[0].toUpperCase())}</span>${esc(user.name)}</a>
       <button class="btn btn-ghost btn-sm" id="logout-btn">Log out</button>`
    : `<button class="btn btn-outline btn-sm" id="login-btn">Log in</button>
       <button class="btn btn-primary btn-sm" id="signup-btn">Sign up free</button>`;

  $('#site-header').innerHTML = `<header class="site-header"><div class="container">
      <a class="brand" href="/"><img src="/img/wizard-face.png" alt="Pantry to Plate home">
        <span class="brand-name"><b>Pantry to Plate</b><span>a little kitchen magic</span></span></a>
      ${stepperHtml}
      <div class="auth-area">${authHtml}</div>
    </div></header>`;

  if (user) {
    $('#logout-btn').onclick = () => { Auth.logout(); location.href = '/'; };
  } else {
    $('#login-btn').onclick = () => openAuthModal({ mode: 'login', onSuccess: () => location.reload() });
    $('#signup-btn').onclick = () => openAuthModal({ mode: 'signup', onSuccess: () => location.reload() });
  }
}

function renderFooter() {
  const el = $('#site-footer');
  if (!el) return;
  el.innerHTML = `<footer class="site-footer"><div class="container">
      <a class="brand" href="/"><img src="/img/wizard-face.png" alt="" style="width:38px;height:38px"><span class="brand-name"><b style="font-size:18px">Pantry to Plate</b></span></a>
      <span class="muted" style="font-weight:600;font-size:14px">BS CS 5th Semester Project · [UNIVERSITY NAME]</span>
    </div></footer>`;
}

// ---------- Login / sign up popup ----------
// openAuthModal({ mode: 'signup' | 'login', reason: 'Save Egg Fried Rice', onSuccess })
function openAuthModal({ mode = 'signup', reason = '', onSuccess = () => {} } = {}) {
  const back = document.createElement('div');
  back.className = 'modal-back';
  back.innerHTML = `<div class="modal" role="dialog" aria-modal="true" aria-labelledby="auth-title">
      <button class="icon-btn close" aria-label="Close">${ICONS.x}</button>
      <div class="modal-top"><img src="/img/wizard-logo.png" alt="">
        <div><span class="script" style="font-size:20px">one tiny step</span>
        <h2 id="auth-title" style="font-size:23px">${esc(reason || 'Welcome to your kitchen')}</h2></div></div>
      <div class="modal-body">
        <div class="tabs" role="tablist"><button data-mode="login">Log in</button><button data-mode="signup">Sign up</button></div>
        <form id="auth-form" style="display:flex;flex-direction:column;gap:12px">
          <div class="field" id="name-field"><label class="lbl" for="a-name">Your name</label><input class="input" id="a-name" autocomplete="name" placeholder="e.g. Ali"></div>
          <div class="field"><label class="lbl" for="a-email">Email</label><input class="input" id="a-email" type="email" autocomplete="email" placeholder="you@example.com" required></div>
          <div class="field"><label class="lbl" for="a-pass">Password</label><input class="input" id="a-pass" type="password" autocomplete="current-password" placeholder="At least 8 characters" required></div>
          <p class="error-text hidden" id="a-error"></p>
          <button class="btn btn-primary" type="submit" id="a-submit"></button>
        </form>
        <p class="muted" style="font-size:13px;text-align:center;font-weight:600">Guests can search freely, but nothing gets saved.</p>
      </div></div>`;
  document.body.appendChild(back);

  const setMode = m => {
    mode = m;
    back.querySelectorAll('.tabs button').forEach(b => b.classList.toggle('on', b.dataset.mode === m));
    back.querySelector('#name-field').classList.toggle('hidden', m === 'login');
    back.querySelector('#a-submit').textContent = m === 'login' ? 'Log in' : 'Create account';
  };
  setMode(mode);

  const close = () => back.remove();
  back.querySelector('.close').onclick = close;
  back.addEventListener('click', e => { if (e.target === back) close(); });
  back.querySelectorAll('.tabs button').forEach(b => { b.onclick = () => setMode(b.dataset.mode); });

  back.querySelector('#auth-form').onsubmit = async e => {
    e.preventDefault();
    const errorEl = back.querySelector('#a-error');
    errorEl.classList.add('hidden');
    const body = { email: back.querySelector('#a-email').value, password: back.querySelector('#a-pass').value };
    if (mode === 'signup') body.name = back.querySelector('#a-name').value;
    try {
      const data = await api('/api/auth/' + mode, { method: 'POST', body });
      Auth.save(data.token, data.user);
      close();
      onSuccess(data.user);
    } catch (err) {
      errorEl.textContent = err.message;
      errorEl.classList.remove('hidden');
    }
  };
  back.querySelector(mode === 'login' ? '#a-email' : '#a-name').focus();
}

// Runs fn only if logged in; otherwise shows the popup first, then runs fn
function whenLoggedIn(reason, fn) {
  if (Auth.user()) return fn();
  openAuthModal({ mode: 'signup', reason, onSuccess: () => { renderHeader(...(window.__header || [])); fn(); } });
}

function showLoading(title, subtitle) {
  const el = document.createElement('div');
  el.className = 'loading-overlay';
  el.innerHTML = `<img class="float" src="/img/wizard-logo.png" alt="">
    <span class="script">abracadabra…</span>
    <h2 style="font-size:32px">${esc(title)}</h2>
    <p class="muted">${esc(subtitle || '')}</p><div class="spinner" role="status" aria-label="Loading"></div>`;
  document.body.appendChild(el);
  return () => el.remove();
}
