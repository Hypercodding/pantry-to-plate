// kitchen.js - My Kitchen (profile): favourites, cooking history, similar recipes

renderHeader('kitchen');
renderFooter();

function stars(n) {
  if (!n) return '<span class="muted" style="font-size:13px;font-weight:700">not rated</span>';
  return [1, 2, 3, 4, 5].map(i => `<span style="color:${i <= n ? '#F0B92E' : '#E4E6FA'}">${ICONS.star.replace(/22/g, '18')}</span>`).join('');
}

function showGuest() {
  $('#page').innerHTML = `<div class="card" style="text-align:center;display:flex;flex-direction:column;align-items:center;gap:14px;max-width:560px;margin:0 auto">
    <img src="/img/wizard-logo.png" alt="" style="width:160px">
    <h1 style="font-size:32px">Your kitchen is waiting</h1>
    <p class="muted">Log in to see your favourite recipes and everything you've cooked.</p>
    <button class="btn btn-primary" id="open-login">Log in or sign up</button></div>`;
  $('#open-login').onclick = () => openAuthModal({ mode: 'login', onSuccess: () => location.reload() });
}

function draw(k) {
  const user = Auth.user();
  $('#page').innerHTML = `
  <div class="row" style="align-items:flex-start">
    <aside class="side" style="flex:1 1 260px;display:flex;flex-direction:column;gap:20px">
      <div class="card" style="display:flex;flex-direction:column;align-items:center;gap:8px;text-align:center">
        <span class="avatar" style="width:92px;height:92px;font-size:38px;box-shadow:0 0 0 3px var(--gold)">${esc(k.user.name[0].toUpperCase())}</span>
        <h2 style="font-size:24px;margin-top:6px">${esc(k.user.name)}</h2>
        <span class="muted" style="font-weight:700;font-size:14px">${esc(k.user.email)}</span>
        <div style="display:flex;gap:10px;width:100%;margin-top:8px">
          <div style="flex:1;background:var(--tint-gold);border-radius:16px;padding:12px 6px"><b style="font:700 24px Fredoka,sans-serif;color:var(--gold-text)">${k.stats.favourites}</b><br><small style="font-weight:800;color:var(--gold-text)">Favourites</small></div>
          <div style="flex:1;background:var(--tint-teal);border-radius:16px;padding:12px 6px"><b style="font:700 24px Fredoka,sans-serif;color:#0F5E57">${k.stats.cooked}</b><br><small style="font-weight:800;color:#0F5E57">Cooked</small></div>
        </div>
        ${user.role === 'admin' ? '<a class="btn btn-outline btn-sm" href="/admin/" style="margin-top:8px">Open admin panel</a>' : ''}
      </div>
    </aside>

    <div class="grow" style="display:flex;flex-direction:column;gap:30px">
      <div class="page-title"><span class="script">welcome back, ${esc(k.user.name)}</span><h1>My Kitchen</h1></div>

      <section style="display:flex;flex-direction:column;gap:14px">
        <h2 style="font-size:25px">Favourites</h2>
        ${k.favourites.length ? `<div class="recipe-grid">${k.favourites.map(f => `
          <article class="recipe-card">
            <div class="recipe-img" style="height:130px;background:${tintFor(f.name)};color:#6C74C9">${f.imageUrl ? `<img src="${esc(f.imageUrl)}" alt="">` : ICONS.bowl}
              <button class="heart on" data-unfav="${esc(f.id)}" aria-label="Remove ${esc(f.name)} from favourites">${ICONS.heart}</button></div>
            <div class="recipe-body"><h3 style="font-size:19px">${esc(f.name)}</h3><span class="muted" style="font-size:14px;font-weight:700">${f.timeMinutes} min</span>
              <a class="btn btn-outline btn-sm" href="/recipe.html?slug=${encodeURIComponent(f.slug)}">Open recipe</a></div>
          </article>`).join('')}</div>`
        : `<div class="empty-box"><div style="flex:1"><h3 style="font-size:19px">No favourites yet</h3><p class="muted">Tap the heart on any recipe and it will live here.</p></div><a class="btn btn-primary btn-sm" href="/add.html">Find something to cook</a></div>`}
      </section>

      <section class="card" style="display:flex;flex-direction:column;gap:12px">
        <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px"><h2 style="font-size:25px">Cooking history</h2><span class="muted" style="font-size:14px;font-weight:700">From "Maine yeh banaya"</span></div>
        ${k.history.length ? k.history.map(h => {
          const d = new Date(h.cookedAt);
          return `<div class="item-row" style="flex-wrap:wrap">
            <div style="width:60px;text-align:center"><b style="font:700 22px Fredoka,sans-serif;color:var(--navy)">${d.getDate()}</b><br><small style="font-weight:800" class="muted">${d.toLocaleString('en', { month: 'short' }).toUpperCase()}</small></div>
            <div class="grow-text" style="flex:1 1 180px"><b style="font-size:17px">${esc(h.recipeName)}</b><span style="display:flex">${stars(h.rating)}</span></div>
          </div>`;
        }).join('') : '<p class="muted">Nothing cooked yet. Press "Maine yeh banaya" on a recipe after you cook it.</p>'}
      </section>

      ${k.similar.length ? `<section style="background:var(--navy);border-radius:28px;padding:26px;display:flex;flex-direction:column;gap:14px">
        <h2 style="font-size:22px;color:#fff">✦ Because you loved ${esc(k.basedOn)}</h2>
        <div style="display:flex;flex-wrap:wrap;gap:12px">${k.similar.map(s => `<a href="/recipe.html?slug=${encodeURIComponent(s.slug)}" style="flex:1 1 200px;background:#fff;border-radius:18px;padding:16px 18px;text-decoration:none;font-weight:800;color:var(--ink)">${esc(s.name)} →</a>`).join('')}</div>
      </section>` : ''}
    </div>
  </div>`;
}

$('#page').addEventListener('click', async e => {
  const btn = e.target.closest('[data-unfav]');
  if (!btn) return;
  try {
    await api('/api/me/favourites/' + btn.dataset.unfav, { method: 'DELETE' });
    toast('Removed from favourites');
    load();
  } catch (err) { toast(err.message, true); }
});

async function load() {
  if (!Auth.user()) return showGuest();
  try {
    draw(await api('/api/me/kitchen'));
  } catch (err) {
    if (err.status === 401) { renderHeader('kitchen'); return showGuest(); }
    $('#page').innerHTML = `<p class="error-text">${esc(err.message)}</p>`;
  }
}
load();
