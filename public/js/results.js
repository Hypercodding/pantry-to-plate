// results.js - "You can cook these tonight" page
// The server scores recipes with our ALGORITHM and sends 3 groups + the greedy shopping tip.

renderHeader('find', { stepper: 3 });
renderFooter();

const pantry = Pantry.get();
if (!pantry.matched || pantry.matched.length === 0) location.href = '/add.html';

const GROUPS = [
  { key: 'abhi', title: 'Abhi Banayein', range: '100%', note: 'Cook right now', dot: 'var(--teal-bright)' },
  { key: 'thora', title: 'Bas Thora Sa Baqi', range: '60–99%', note: 'One or two things missing', dot: '#F0B92E' },
  { key: 'chahiye', title: 'Kuch Cheezein Chahiye', range: 'below 60%', note: 'Worth a quick shop', dot: '#A9AEDB' }
];
let favouriteIds = new Set();

// "Using: egg, rice ..." chips
const names = [...new Set(pantry.matched.map(m => m.displayName))];
$('#using').innerHTML = '<b class="muted" style="font-size:14px">Using:</b>' +
  names.map(n => `<span style="font-size:14px;font-weight:700;background:#fff;border:1.5px solid var(--field);border-radius:999px;padding:5px 12px">${esc(n)}</span>`).join('') +
  '<a href="/confirm.html" style="font-size:14px;font-weight:800">Edit list</a>';

function scoreClass(score) {
  if (score === 100) return 'score-100';
  return score >= 60 ? 'score-mid' : 'score-low';
}

function recipeCard(r) {
  const barColor = r.score === 100 ? 'var(--teal-bright)' : (r.score >= 60 ? '#F0B92E' : '#A9AEDB');
  const fav = favouriteIds.has(r.id);
  return `<article class="recipe-card">
    <div class="recipe-img" style="background:${tintFor(r.name)};color:#6C74C9">
      ${r.imageUrl ? `<img src="${esc(r.imageUrl)}" alt="">` : ICONS.bowl}
      <span class="badge-score ${scoreClass(r.score)}">${r.score}% match</span>
      <button class="heart ${fav ? 'on' : ''}" data-fav="${esc(r.id)}" data-name="${esc(r.name)}" aria-label="Save ${esc(r.name)} to favourites">${ICONS.heart}</button>
    </div>
    <div class="recipe-body">
      <h3 style="font-size:21px">${esc(r.name)}</h3>
      <div class="mini-bar"><div style="width:${r.score}%;background:${barColor}"></div></div>
      <span class="muted" style="font-size:14px;font-weight:700">${r.gotPoints} of ${r.totalPoints} points · ${r.timeMinutes} min</span>
      <div style="display:flex;flex-wrap:wrap;gap:6px;min-height:30px">
        ${r.missing.length ? r.missing.map(m => `<span class="need">needs ${esc(m.toLowerCase())}</span>`).join('') : '<span class="have-all">You have everything</span>'}
      </div>
      <a class="btn btn-outline btn-sm" href="/recipe.html?slug=${encodeURIComponent(r.slug)}">View recipe</a>
    </div>
  </article>`;
}

function draw(data) {
  // Greedy shopping tip
  if (data.tip) {
    const t = data.tip;
    $('#tip').innerHTML = `<div class="shop-tip">
      <div class="icon-tile" style="background:#fff;color:#C2410C;flex:none">${ICONS.sparkle}</div>
      <div style="flex:1 1 380px;display:flex;flex-direction:column;gap:4px">
        <span style="font-size:13px;font-weight:800;letter-spacing:1px;color:var(--gold-text)">SHOPPING MASHWARA · SMART PICK</span>
        <span style="font-family:'Fredoka',sans-serif;font-size:23px;font-weight:600">${esc(t.item)} khareedein aur ${t.count} nayi ${t.count === 1 ? 'recipe' : 'recipes'} unlock karein!</span>
        <span style="font-size:14px;color:#5C4300;font-weight:600">Unlocks: ${t.recipes.map(esc).join(', ')}</span>
      </div></div>`;
  }

  if (data.total === 0) {
    $('#groups').innerHTML = `<div class="card" style="text-align:center;display:flex;flex-direction:column;align-items:center;gap:14px">
      <img src="/img/wizard-face.png" alt="" style="width:100px;border-radius:50%">
      <h2>Kuch aur cheezein add karein</h2>
      <p class="muted">We couldn't match any recipe yet. Adding one main item like rice, eggs or chicken helps the most.</p>
      <a class="btn btn-primary" href="/add.html">Add more ingredients</a></div>`;
    return;
  }

  $('#groups').innerHTML = GROUPS.map(g => {
    const list = data.groups[g.key];
    let body;
    if (list.length) body = `<div class="recipe-grid">${list.map(recipeCard).join('')}</div>`;
    else if (g.key === 'abhi') body = `<div class="empty-box">✦ <div style="flex:1 1 300px"><h3 style="font-size:19px">No ready-to-cook recipe yet</h3><p class="muted">You're close! Check "Bas Thora Sa Baqi" below, or buy the item in the shopping tip.</p></div></div>`;
    else body = '<p class="muted">Nothing here.</p>';
    return `<section style="display:flex;flex-direction:column;gap:16px">
      <div class="group-head"><span class="group-dot" style="background:${g.dot}"></span><h2 style="font-size:27px">${g.title}</h2>
        <span style="font-size:14px;font-weight:800;color:#4A4F78;background:#fff;border:1.5px solid var(--field);border-radius:999px;padding:4px 12px">${g.range}</span>
        <span class="muted" style="font-weight:600">${g.note}</span></div>
      ${body}</section>`;
  }).join('');
}

// Heart button: save / unsave (login popup first for guests)
$('#groups').addEventListener('click', e => {
  const btn = e.target.closest('[data-fav]');
  if (!btn) return;
  const id = btn.dataset.fav;
  whenLoggedIn(`Save ${btn.dataset.name} to your kitchen`, async () => {
    try {
      if (favouriteIds.has(id)) {
        await api('/api/me/favourites/' + id, { method: 'DELETE' });
        favouriteIds.delete(id);
        btn.classList.remove('on');
        toast('Removed from favourites');
      } else {
        await api('/api/me/favourites', { method: 'POST', body: { recipeId: id } });
        favouriteIds.add(id);
        btn.classList.add('on');
        toast('Saved to My Kitchen!');
      }
    } catch (err) { toast(err.message, true); }
  });
});

async function load() {
  try {
    if (Auth.user()) {
      const k = await api('/api/me/kitchen').catch(() => null);
      if (k) favouriteIds = new Set(k.favourites.map(f => f.id));
    }
    const data = await api('/api/recipes/search', { method: 'POST', body: { ingredientIds: Pantry.ids() } });
    draw(data);
  } catch (err) {
    $('#groups').innerHTML = `<p class="error-text">${esc(err.message)}</p>`;
  }
}
load();
