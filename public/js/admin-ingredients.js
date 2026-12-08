// admin-ingredients.js - add ingredients, and link other names (synonyms) to them

const main = adminShell('ingredients');
const newWord = new URLSearchParams(location.search).get('word') || '';  // from "Words we didn't know"
let ingredients = [];
let selectedId = null;

const CATEGORIES = ['grain', 'protein', 'vegetable', 'dairy', 'spice', 'oil', 'fruit', 'other'];

function draw() {
  const sel = ingredients.find(i => i._id === selectedId) || ingredients[0];
  if (sel) selectedId = sel._id;

  main.innerHTML = `
  <div class="page-title"><span class="script">anda = egg, always</span><h1 style="font-size:38px">Ingredients &amp; synonyms</h1>
    <p class="muted">Add the standard ingredient first, then link every other name users might type to it.</p></div>
  ${newWord ? `<div class="tip-box">✦ Users typed <b>"${esc(newWord)}"</b>. Add it as a new ingredient below, or pick an ingredient and add it as a synonym.</div>` : ''}
  <div class="row" style="align-items:flex-start">
    <section class="card side" style="flex:1 1 320px;display:flex;flex-direction:column;gap:14px">
      <div style="display:flex;justify-content:space-between;gap:8px"><h2 style="font-size:21px">Ingredients · ${ingredients.length}</h2><span class="tag tag-db">INGREDIENTS</span></div>
      <form id="new-ing" style="display:flex;flex-direction:column;gap:10px;background:#F7F7FF;border-radius:18px;padding:14px">
        <b style="font-size:14px">New ingredient</b>
        <input class="input" id="ni-name" placeholder="Standard English name, e.g. fennel" aria-label="Standard name" required>
        <input class="input" id="ni-urdu" placeholder="Urdu name, e.g. saunf" aria-label="Urdu name" value="${esc(newWord)}">
        <select class="input" id="ni-cat" aria-label="Category">${CATEGORIES.map(c => `<option>${c}</option>`).join('')}</select>
        <button class="btn btn-primary btn-sm" type="submit">+ Add ingredient</button>
      </form>
      <div class="ing-list" id="list" style="display:flex;flex-direction:column;gap:4px;max-height:560px;overflow:auto">
        ${ingredients.map(i => `<button type="button" data-pick="${i._id}" class="${i._id === selectedId ? 'on' : ''}">
          <span>${esc(i.displayName)}${i.isActive ? '' : ' (hidden)'}</span><span style="font-size:13px;opacity:.8">${i.synonyms.length}</span></button>`).join('')}
      </div>
    </section>

    <section class="card grow" style="display:flex;flex-direction:column;gap:16px">
      ${sel ? `
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
        <h2 style="font-size:24px">${esc(sel.displayName)} <span class="muted" style="font-size:16px">· ${esc(sel.name)} · ${esc(sel.category)}</span></h2>
        <span class="tag tag-db">SYNONYMS</span></div>
      <form id="new-syn" style="display:flex;gap:10px;flex-wrap:wrap;align-items:flex-end;background:#F7F7FF;border-radius:18px;padding:16px">
        <div class="field" style="flex:1 1 220px"><label class="lbl" for="syn-word">Word users type that means ${esc(sel.displayName)}</label>
          <input class="input" id="syn-word" placeholder="e.g. ${esc(sel.urduName || 'another name')}" value="${esc(newWord)}" style="background:#fff"></div>
        <button class="btn btn-primary" type="submit">Link</button>
      </form>
      <div style="display:flex;flex-direction:column;gap:8px">
        ${sel.synonyms.length ? sel.synonyms.map(s => `<div class="item-row" style="padding:10px 14px">
            <b style="min-width:120px">"${esc(s)}"</b><span style="color:var(--teal);font-weight:800;flex:1">→ ${esc(sel.displayName)}</span>
            <button class="icon-btn" data-unlink="${esc(s)}" aria-label="Remove synonym ${esc(s)}">${ICONS.trash}</button></div>`).join('')
          : '<p class="muted">No other names yet.</p>'}
      </div>
      <div style="display:flex;gap:10px;flex-wrap:wrap;border-top:1px solid var(--line);padding-top:16px">
        <button class="btn btn-outline btn-sm" id="toggle-active">${sel.isActive ? 'Hide this ingredient' : 'Show this ingredient again'}</button>
        <button class="btn btn-danger btn-sm" id="delete-ing">Delete ingredient</button>
      </div>` : '<p class="muted">No ingredients yet. Add one on the left.</p>'}
    </section>
  </div>`;
}

async function load() {
  ingredients = await api('/api/admin/ingredients');
  draw();
}

async function run(action, successText) {
  try {
    await action();
    if (successText) toast(successText);
    await load();
  } catch (err) { toast(err.message, true); }
}

if (main) {
  load().catch(err => { main.innerHTML = `<p class="error-text">${esc(err.message)}</p>`; });

  main.addEventListener('click', e => {
    const pick = e.target.closest('[data-pick]');
    const unlink = e.target.closest('[data-unlink]');
    if (pick) { selectedId = pick.dataset.pick; draw(); }
    if (unlink) run(() => api(`/api/admin/ingredients/${selectedId}/synonyms/${encodeURIComponent(unlink.dataset.unlink)}`, { method: 'DELETE' }), 'Synonym removed');
    if (e.target.id === 'toggle-active') {
      const sel = ingredients.find(i => i._id === selectedId);
      run(() => api('/api/admin/ingredients/' + selectedId, { method: 'PUT', body: { isActive: !sel.isActive } }), 'Saved');
    }
    if (e.target.id === 'delete-ing' && confirm('Delete this ingredient?')) {
      run(async () => { await api('/api/admin/ingredients/' + selectedId, { method: 'DELETE' }); selectedId = null; }, 'Ingredient deleted');
    }
  });

  main.addEventListener('submit', e => {
    e.preventDefault();
    if (e.target.id === 'new-ing') {
      const body = { name: $('#ni-name').value, urduName: $('#ni-urdu').value, category: $('#ni-cat').value };
      run(async () => { selectedId = (await api('/api/admin/ingredients', { method: 'POST', body }))._id; }, 'Ingredient added');
    }
    if (e.target.id === 'new-syn') {
      const word = $('#syn-word').value;
      run(() => api(`/api/admin/ingredients/${selectedId}/synonyms`, { method: 'POST', body: { word } }), `"${word}" now means this ingredient`);
    }
  });
}
