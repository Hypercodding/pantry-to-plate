// confirm.js - "Here's what we found" page
// The user checks the AI's list. Then the DATABASE turns each word into a real
// ingredient using synonyms (anda -> egg).

renderHeader('find', { stepper: 2 });
renderFooter();
$('#back-btn').innerHTML = ICONS.back + ' Back';
$('#go-btn').innerHTML = 'Looks good, show recipes ' + ICONS.arrow;

let words = Pantry.get().words || [];
let matched = [];
let unknown = [];

if (words.length === 0) location.href = '/add.html';

async function matchWords() {
  if (words.length === 0) {
    matched = []; unknown = [];
    return draw();
  }
  try {
    const data = await api('/api/pantry/match', { method: 'POST', body: { words } });
    matched = data.matched;
    unknown = data.unknown;
    draw();
  } catch (err) {
    toast(err.message, true);
  }
}

function draw() {
  // Several words can mean the same ingredient (anda + egg) - show it once
  const unique = [];
  for (const m of matched) if (!unique.some(u => u.id === m.id)) unique.push(m);

  $('#count-title').textContent = `Your ingredients · ${unique.length}`;
  const rows = unique.map(m => `
    <div class="item-row">
      <div class="item-icon" style="background:${tintFor(m.name)}">${esc(m.displayName[0])}</div>
      <div class="grow-text"><b style="font-size:17px">${esc(m.displayName)}${m.urduName ? ` <span class="muted" style="font-weight:600;font-size:14px">· ${esc(m.urduName)}</span>` : ''}</b>
        <span class="muted" style="font-size:14px;font-weight:600">You wrote "${esc(m.word)}"</span></div>
      <button class="icon-btn" data-remove="${esc(m.id)}" aria-label="Remove ${esc(m.displayName)}">${ICONS.x}</button>
    </div>`).join('');

  const unknownRows = unknown.map(w => `
    <div class="item-row unknown-row">
      <div class="item-icon" style="background:#fff;color:#6A6F96">?</div>
      <div class="grow-text"><b style="color:#4A4F78">"${esc(w)}"</b>
        <span class="muted" style="font-size:14px;font-weight:600">Not in our ingredient list yet, so it won't affect recipes</span></div>
      <button class="icon-btn" data-remove-word="${esc(w)}" aria-label="Remove ${esc(w)}">${ICONS.x}</button>
    </div>`).join('');

  $('#items').innerHTML = rows + unknownRows || '<p class="muted">Your list is empty. Add something below.</p>';
  $('#synonyms').innerHTML = matched.filter(m => m.word !== m.name)
    .map(m => `<div style="display:flex;justify-content:space-between;padding:10px 14px;background:#F7F7FC;border-radius:12px"><span>${esc(m.word)}</span><span style="color:var(--teal)">→ ${esc(m.name)}</span></div>`)
    .join('') || '<span class="muted" style="font-size:14px">No other names needed.</span>';
  $('#go-btn').disabled = unique.length === 0;
}

$('#items').addEventListener('click', e => {
  const btn = e.target.closest('[data-remove], [data-remove-word]');
  if (!btn) return;
  if (btn.dataset.remove) {
    // remove every word that pointed to this ingredient
    const gone = matched.filter(m => m.id === btn.dataset.remove).map(m => m.word);
    words = words.filter(w => !gone.includes(w));
    matched = matched.filter(m => m.id !== btn.dataset.remove);
  } else {
    words = words.filter(w => w !== btn.dataset.removeWord);
    unknown = unknown.filter(w => w !== btn.dataset.removeWord);
  }
  Pantry.set({ words });
  draw();
});

$('#add-form').addEventListener('submit', e => {
  e.preventDefault();
  const word = $('#more').value.trim().toLowerCase();
  if (!word) return;
  if (!words.includes(word)) words.push(word);
  $('#more').value = '';
  Pantry.set({ words });
  matchWords();
});

$('#go-btn').addEventListener('click', () => {
  Pantry.set({ words, matched });
  location.href = '/results.html';
});

matchWords();
