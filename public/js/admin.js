// admin.js - shared code for the admin pages (sidebar + "admins only" check)

// Draws the navy sidebar and returns the <main> area to fill.
// Returns null (and shows a login box) if the user is not an admin.
function adminShell(active) {
  const user = Auth.user();
  const links = [
    ['dash', '/admin/', 'Dashboard'],
    ['recipe', '/admin/recipe.html', 'Add recipe'],
    ['ingredients', '/admin/ingredients.html', 'Ingredients & synonyms']
  ];
  document.body.innerHTML = `<div class="admin-wrap">
    <aside class="admin-side">
      <a class="brand" href="/"><img src="/img/wizard-face.png" alt="Pantry to Plate home"><span class="brand-name"><b>Pantry to Plate</b><span>ADMIN PANEL</span></span></a>
      <nav class="admin-nav" aria-label="Admin">${links.map(([key, href, label]) => `<a href="${href}" class="${key === active ? 'active' : ''}">${label}</a>`).join('')}</nav>
      <div style="margin-top:auto;display:flex;align-items:center;gap:10px;background:rgba(255,255,255,.08);border-radius:18px;padding:14px">
        <span class="avatar" style="background:var(--gold);color:var(--navy)">${user ? esc(user.name[0]) : '?'}</span>
        <span style="flex:1;color:#fff;font-weight:800">${user ? esc(user.name) : 'Not logged in'}</span>
        ${user ? '<button class="btn btn-ghost btn-sm" id="admin-logout" style="color:#C9CEFF">Log out</button>' : ''}
      </div>
    </aside>
    <main class="admin-main" id="admin-main"></main></div>`;

  if (user) $('#admin-logout').onclick = () => { Auth.logout(); location.href = '/'; };

  if (!user || user.role !== 'admin') {
    $('#admin-main').innerHTML = `<div class="card" style="max-width:520px;display:flex;flex-direction:column;gap:12px">
      <h1 style="font-size:30px">Admins only</h1>
      <p class="muted">${user ? 'Your account is not an admin account.' : 'Please log in with the admin account.'}</p>
      <button class="btn btn-primary" id="admin-login">Log in as admin</button></div>`;
    $('#admin-login').onclick = () => { Auth.logout(); openAuthModal({ mode: 'login', reason: 'Admin login', onSuccess: () => location.reload() }); };
    return null;
  }
  return $('#admin-main');
}
