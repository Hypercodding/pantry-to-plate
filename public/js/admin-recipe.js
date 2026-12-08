// admin-recipe.js - add or edit a recipe, with 3 / 2 / 1 points for each ingredient

const main = adminShell('recipe');
const editId = new URLSearchParams(location.search).get('id');
let allIngredients = [];
let rows = [];   // [{ ingredientId, points, isOptional }]

function nameOf(id) {
  const ing = allIngredients.find(i => i._id === id);
  return ing ? ing.displayName + (ing.urduName ? ' · ' + ing.urduName : '') : '?';
}

function drawRows() {
  const counted = rows.filter(r => !r.isOptional);
  const total = counted.reduce((s, r) => s + r.points, 0);
  const main3 = counted.filter(r => r.points === 3);
  const preview = total ? Math.round(main3.reduce((s, r) => s + r.points, 0) / total * 100) : 0;

  $('#rows').innerHTML = rows.length ? rows.map((r, i) => `
    <div class="item-row" style="flex-wrap:wrap">
      <b style="flex:1 1 160px">${esc(nameOf(r.ingredientId))}</b>
      <span class="pts" role="group" aria-label="Points">${[3, 2, 1].map(p => `<button type="button" data-row="${i}" data-points="${p}" class="${r.points === p ? 'on' : ''}">${p}</button>`).join('')}</span>
      <label style="display:flex;gap:6px;align-items:center;font-weight:700;font-size:14px"><input type="checkbox" data-optional="${i}" ${r.isOptional ? 'checked' : ''}> optional</label>
      <button type="button" class="icon-btn" data-remove="${i}" aria-label="Remove">${ICONS.x}</button>
    </div>`).join('') : '<p class="muted">No ingredients yet. Pick one below.</p>';

  $('#total').textContent = total;
  $('#count3').textContent = counted.filter(r => r.points === 3).length;
  $('#count2').textContent = counted.filter(r => r.points === 2).length;
  $('#count1').textContent = counted.filter(r => r.points === 1).length;
  $('#preview').textContent = preview + '%';

  // Only offer ingredients not already in the list
  $('#add-ing').innerHTML = '<option value="">Choose from the Ingredients table…</option>' +
    allIngredients.filter(i => i.isActive && !rows.some(r => r.ingredientId === i._id))
      .map(i => `<option value="${i._id}">${esc(i.displayName)}${i.urduName ? ' · ' + esc(i.urduName) : ''}</option>`).join('');
}

function drawForm(recipe) {
  main.innerHTML = `
  <nav aria-label="Breadcrumb" style="font-size:14px;font-weight:700"><a href="/admin/">Dashboard</a> / ${editId ? 'Edit recipe' : 'New recipe'}</nav>
  <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:16px;flex-wrap:wrap">
    <div class="page-title"><span class="script">${editId ? 'a little touch-up' : 'a new dish for the book'}</span><h1 style="font-size:38px">${editId ? 'Edit recipe' : 'Add recipe'}</h1></div>
    <div style="display:flex;gap:10px"><a class="btn btn-outline" href="/admin/">Cancel</a><button class="btn btn-primary" id="save">Save &amp; publish</button></div>
  </div>
  <p class="error-text hidden" id="form-error" role="alert"></p>
  <div class="row" style="align-items:flex-start">
    <div class="grow" style="display:flex;flex-direction:column;gap:24px">
      <section class="card" style="display:flex;flex-direction:column;gap:14px">
        <div style="display:flex;justify-content:space-between;gap:8px"><h2 style="font-size:21px">1 · Recipe details</h2><span class="tag tag-db">RECIPES</span></div>
        <div style="display:flex;flex-wrap:wrap;gap:14px">
          <div class="field" style="flex:2 1 240px"><label class="lbl" for="name">Recipe name</label><input class="input" id="name" value="${esc(recipe.name || '')}"></div>
          <div class="field" style="flex:1 1 120px"><label class="lbl" for="time">Time (minutes)</label><input class="input" id="time" type="number" min="1" value="${recipe.timeMinutes || ''}"></div>
          <div class="field" style="flex:1 1 140px"><label class="lbl" for="meal">Meal</label><select class="input" id="meal">
            ${['', 'breakfast', 'lunch', 'dinner', 'snack'].map(m => `<option value="${m}" ${recipe.mealType === m ? 'selected' : ''}>${m || '—'}</option>`).join('')}</select></div>
        </div>
        <div class="field"><label class="lbl" for="desc">Short description</label><input class="input" id="desc" value="${esc(recipe.description || '')}"></div>
        <div class="field"><label class="lbl" for="steps">Method (one step per line)</label><textarea class="input" id="steps">${esc((recipe.steps || []).join('\n'))}</textarea></div>
        <div class="field"><label class="lbl" for="img">Photo link (optional)</label><input class="input" id="img" placeholder="https://… or /img/your-photo.jpg" value="${esc(recipe.imageUrl || '')}"></div>
      </section>
      <section class="card" style="display:flex;flex-direction:column;gap:12px">
        <div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap"><h2 style="font-size:21px">2 · Ingredients &amp; points</h2><span class="tag tag-db">RECIPES.INGREDIENTS</span></div>
        <p class="muted" style="font-size:14px;font-weight:600">3 = main (dish can't exist without it) · 2 = helper · 1 = small (salt, oil, masala)</p>
        <div id="rows" style="display:flex;flex-direction:column;gap:10px"></div>
        <div style="display:flex;gap:10px;flex-wrap:wrap"><label class="sr-only" for="add-ing">Ingredient</label><select class="input" id="add-ing" style="flex:1 1 240px;width:auto"></select>
          <button type="button" class="btn btn-outline" id="add-row">+ Add row</button></div>
        <a href="/admin/ingredients.html" style="font-size:14px;font-weight:800">Ingredient not in the list? Add it first →</a>
      </section>
    </div>
    <aside class="side" style="display:flex;flex-direction:column;gap:20px">
      <div class="card" style="border:2px solid var(--navy);display:flex;flex-direction:column;gap:10px">
        <h3 style="font-size:18px">Total points</h3>
        <b style="font:700 54px Fredoka,sans-serif;color:var(--navy)" id="total">0</b>
        <div style="display:flex;justify-content:space-between;font-weight:700;font-size:14px"><span>Main (3)</span><span id="count3">0</span></div>
        <div style="display:flex;justify-content:space-between;font-weight:700;font-size:14px"><span>Helper (2)</span><span id="count2">0</span></div>
        <div style="display:flex;justify-content:space-between;font-weight:700;font-size:14px"><span>Small (1)</span><span id="count1">0</span></div>
      </div>
      <div class="card" style="background:#FFF8E4;border-color:#F5DD95;display:flex;flex-direction:column;gap:8px">
        <h3 style="font-size:18px">✦ Score preview</h3>
        <p style="font-size:14px;color:#5C4300;font-weight:600">A user with only the main (3-point) items would score</p>
        <b style="font:700 36px Fredoka,sans-serif;color:var(--navy)" id="preview">0%</b>
      </div>
      <label class="card" style="display:flex;gap:10px;align-items:center;font-weight:800;cursor:pointer"><input type="checkbox" id="published" ${recipe.isPublished === false ? '' : 'checked'}> Show to users</label>
    </aside>
  </div>`;

  drawRows();

  $('#rows').addEventListener('click', e => {
    const p = e.target.closest('[data-points]');
    const rm = e.target.closest('[data-remove]');
    if (p) rows[p.dataset.row].points = Number(p.dataset.points);
    if (rm) rows.splice(Number(rm.dataset.remove), 1);
    if (p || rm) drawRows();
  });
  $('#rows').addEventListener('change', e => {
    const box = e.target.closest('[data-optional]');
    if (box) { rows[box.dataset.optional].isOptional = box.checked; drawRows(); }
  });
  $('#add-row').onclick = () => {
    const id = $('#add-ing').value;
    if (!id) return;
    rows.push({ ingredientId: id, points: 2, isOptional: false });
    drawRows();
  };
  $('#save').onclick = save;
}

async function save() {
  const body = {
    name: $('#name').value,
    timeMinutes: Number($('#time').value) || 0,
    mealType: $('#meal').value,
    description: $('#desc').value,
    steps: $('#steps').value.split('\n'),
    imageUrl: $('#img').value,
    ingredients: rows,
    isPublished: $('#published').checked
  };
  try {
    if (editId) await api('/api/admin/recipes/' + editId, { method: 'PUT', body });
    else await api('/api/admin/recipes', { method: 'POST', body });
    toast('Recipe saved!');
    setTimeout(() => { location.href = '/admin/'; }, 600);
  } catch (err) {
    $('#form-error').textContent = err.message;
    $('#form-error').classList.remove('hidden');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }
}

async function load() {
  allIngredients = await api('/api/admin/ingredients');
  let recipe = {};
  if (editId) {
    recipe = await api('/api/admin/recipes/' + editId);
    rows = recipe.ingredients.map(i => ({ ingredientId: i.ingredientId, points: i.points, isOptional: i.isOptional }));
  }
  drawForm(recipe);
}

if (main) load().catch(err => { main.innerHTML = `<p class="error-text">${esc(err.message)}</p>`; });
