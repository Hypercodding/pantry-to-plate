// recipe.js - recipe detail page + Kitchen Wizard (AI) chat

renderHeader('find');
renderFooter();

const slug = new URLSearchParams(location.search).get('slug');
const haveIds = new Set(Pantry.ids());
let recipe = null;
let isFavourite = false;

const POINT_LABEL = { 3: ['3 pts · main', 'var(--tint-blue)', 'var(--navy)'], 2: ['2 pts · helper', 'var(--tint-teal)', '#0F5E57'], 1: ['1 pt · small', 'var(--tint-gold)', 'var(--gold-text)'] };

function myScore() {
  let got = 0;
  for (const i of recipe.ingredients) if (!i.isOptional && haveIds.has(i.id)) got += i.points;
  return { got, score: Math.round(got / recipe.totalPoints * 100) };
}

function draw() {
  document.title = recipe.name + ' · Pantry to Plate';
  const scored = haveIds.size > 0;
  const { got, score } = myScore();
  const needed = recipe.ingredients.filter(i => !i.isOptional);
  const haveCount = needed.filter(i => haveIds.has(i.id)).length;
  const label = score === 100 ? 'abhi banayein!' : (score >= 60 ? 'bas thora sa baqi' : 'kuch cheezein chahiye');

  $('#page').innerHTML = `
  <nav aria-label="Breadcrumb" style="font-size:14px;font-weight:700"><a href="${scored ? '/results.html' : '/'}">${ICONS.back} ${scored ? 'Your recipes' : 'Home'}</a></nav>

  <section class="card detail-hero">
    <div class="detail-img" style="background:${tintFor(recipe.name)};color:var(--gold-dark)">
      ${recipe.imageUrl ? `<img src="${esc(recipe.imageUrl)}" alt="${esc(recipe.name)}">` : ICONS.bowl.replace(/46/g, '80')}
    </div>
    <div style="flex:1 1 400px;padding:16px 8px;display:flex;flex-direction:column;gap:16px;justify-content:center">
      ${scored ? `<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap"><span class="badge-score ${score === 100 ? 'score-100' : score >= 60 ? 'score-mid' : 'score-low'}">${score}% match</span><span class="script">${label}</span></div>` : ''}
      <h1 style="font-size:48px">${esc(recipe.name)}</h1>
      <p class="muted" style="font-size:17px">${esc(recipe.description)}</p>
      <div class="meta">
        <div><small>Time</small><b>${recipe.timeMinutes} min</b></div>
        ${scored ? `<div><small>Ingredients</small><b>${needed.length} · you have ${haveCount}</b></div><div><small>Score</small><b>${got} / ${recipe.totalPoints} points</b></div>`
                 : `<div><small>Total points</small><b>${recipe.totalPoints}</b></div>`}
        <div><small>Rating</small><b>${recipe.averageRating ? '★ ' + recipe.averageRating + ' (' + recipe.ratingCount + ')' : 'No ratings yet'}</b></div>
      </div>
      <div style="display:flex;gap:12px;flex-wrap:wrap">
        <button class="btn btn-primary" id="cooked-btn">${ICONS.check} Maine yeh banaya</button>
        <button class="btn btn-outline" id="fav-btn"></button>
      </div>
    </div>
  </section>

  <div class="row" style="align-items:flex-start">
    <div class="grow" style="display:flex;flex-direction:column;gap:24px">
      <section class="card" style="display:flex;flex-direction:column;gap:12px">
        <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px"><h2 style="font-size:24px">Ingredients</h2><span class="muted" style="font-size:13px;font-weight:800">Points: 3 main · 2 helper · 1 small</span></div>
        ${recipe.ingredients.map(i => {
          const has = haveIds.has(i.id);
          const [txt, bg, ink] = POINT_LABEL[i.points];
          if (i.isOptional) return `<div class="ing-row" style="border-style:dashed"><span class="check" style="border:2px solid #C3C7F0"></span><span style="flex:1;font-weight:700;color:#4A4F78">${esc(i.name)} · optional, not scored</span></div>`;
          return `<div class="ing-row">
            <span class="check ${scored ? (has ? 'yes' : 'no') : 'yes'}">${scored && !has ? ICONS.x : ICONS.check}</span>
            <span style="flex:1;font-weight:800">${esc(i.name)}${scored && !has ? ' <span class="need" style="margin-left:6px">you need this</span>' : ''}</span>
            <span style="font-size:13px;font-weight:800;padding:5px 11px;border-radius:999px;background:${bg};color:${ink}">${txt}</span></div>`;
        }).join('')}
      </section>
      <section class="card" style="display:flex;flex-direction:column;gap:16px">
        <h2 style="font-size:24px">How to make it</h2>
        ${recipe.steps.map((s, n) => `<div class="step"><span class="step-num">${n + 1}</span><p style="padding-top:7px">${esc(s)}</p></div>`).join('')}
      </section>
    </div>

    <aside class="card chat side" style="flex:1 1 360px">
      <div class="chat-head"><img src="/img/wizard-face.png" alt="">
        <div style="flex:1"><b style="font-family:'Fredoka',sans-serif;font-size:20px;color:#fff">Kitchen Wizard</b><br><span style="font-size:13px;color:#C9CEFF;font-weight:700">Ask about swaps &amp; steps</span></div>
        <span class="tag" style="background:var(--gold);color:var(--navy)">AI</span></div>
      <div class="chat-body" id="chat">
        <div class="bubble bot">Salaam! Kuch samajh na aaye ya koi cheez na ho, to mujh se poochiye.</div>
      </div>
      <div style="display:flex;flex-wrap:wrap;gap:8px;padding:0 20px 14px;background:#FBFBFF" id="suggestions">
        <button class="sug">Soy sauce nahi hai, kya use karoon?</button>
        <button class="sug">Explain step 1 simply</button>
        <button class="sug">Make it spicy</button>
      </div>
      <form class="chat-form" id="ask-form">
        <label class="sr-only" for="ask">Ask the Kitchen Wizard</label>
        <input class="input" id="ask" style="border-radius:999px;min-height:48px" placeholder="Ask anything about this recipe…" autocomplete="off">
        <button class="icon-btn" type="submit" aria-label="Send" style="width:48px;height:48px;background:var(--gold);color:var(--navy)">${ICONS.arrow}</button>
      </form>
    </aside>
  </div>`;

  drawFavButton();
  $('#fav-btn').onclick = toggleFavourite;
  $('#cooked-btn').onclick = () => whenLoggedIn(`Save ${recipe.name} to your kitchen`, openRatingModal);
  $('#ask-form').onsubmit = e => { e.preventDefault(); ask($('#ask').value); };
  $('#suggestions').onclick = e => { if (e.target.classList.contains('sug')) ask(e.target.textContent); };
}

function drawFavButton() {
  $('#fav-btn').innerHTML = ICONS.heart + (isFavourite ? ' Saved' : ' Favourite');
  $('#fav-btn').style.color = isFavourite ? '#C2416B' : '';
}

function toggleFavourite() {
  whenLoggedIn(`Save ${recipe.name} to your kitchen`, async () => {
    try {
      if (isFavourite) await api('/api/me/favourites/' + recipe.id, { method: 'DELETE' });
      else await api('/api/me/favourites', { method: 'POST', body: { recipeId: recipe.id } });
      isFavourite = !isFavourite;
      drawFavButton();
      toast(isFavourite ? 'Saved to My Kitchen!' : 'Removed from favourites');
    } catch (err) { toast(err.message, true); }
  });
}

// "Maine yeh banaya" -> pick stars -> save to cookingHistory
function openRatingModal() {
  let stars = 0;
  const back = document.createElement('div');
  back.className = 'modal-back';
  back.innerHTML = `<div class="modal" role="dialog" aria-modal="true" aria-labelledby="rate-title">
    <div class="modal-top"><img src="/img/wizard-logo.png" alt=""><div><span class="script" style="font-size:20px">shabash!</span>
      <h2 id="rate-title" style="font-size:23px">How was your ${esc(recipe.name)}?</h2></div></div>
    <div class="modal-body" style="align-items:center">
      <div class="stars" id="stars">${[1, 2, 3, 4, 5].map(n => `<button data-n="${n}" aria-label="${n} stars" style="color:#E4E6FA">${ICONS.star.replace(/22/g, '38')}</button>`).join('')}</div>
      <div style="display:flex;gap:10px;width:100%"><button class="btn btn-outline" style="flex:1" id="skip">Skip rating</button><button class="btn btn-primary" style="flex:1" id="save">Save</button></div>
    </div></div>`;
  document.body.appendChild(back);

  back.querySelector('#stars').onclick = e => {
    const b = e.target.closest('[data-n]');
    if (!b) return;
    stars = Number(b.dataset.n);
    back.querySelectorAll('#stars button').forEach(x => { x.style.color = Number(x.dataset.n) <= stars ? '#F0B92E' : '#E4E6FA'; });
  };
  const save = async rating => {
    try {
      await api('/api/me/cooked', { method: 'POST', body: { recipeId: recipe.id, rating } });
      back.remove();
      toast('Saved to your cooking history!');
    } catch (err) { toast(err.message, true); }
  };
  back.querySelector('#skip').onclick = () => save(null);
  back.querySelector('#save').onclick = () => save(stars || null);
  back.addEventListener('click', e => { if (e.target === back) back.remove(); });
}

// Kitchen Wizard chat
async function ask(question) {
  question = question.trim();
  if (!question) return;
  $('#ask').value = '';
  const chat = $('#chat');
  chat.insertAdjacentHTML('beforeend', `<div class="bubble me">${esc(question)}</div><div class="bubble bot" id="typing"><span class="spinner" style="width:18px;height:18px;display:inline-block"></span></div>`);
  chat.scrollTop = chat.scrollHeight;
  let answer;
  try {
    const haveNames = recipe.ingredients.filter(i => haveIds.has(i.id)).map(i => i.name);
    answer = (await api(`/api/recipes/${encodeURIComponent(slug)}/ask`, { method: 'POST', body: { question, haveNames } })).answer;
  } catch (err) {
    answer = err.message;
  }
  $('#typing').remove();
  chat.insertAdjacentHTML('beforeend', `<div class="bubble bot">${esc(answer)}</div>`);
  chat.scrollTop = chat.scrollHeight;
}

async function load() {
  if (!slug) { location.href = '/'; return; }
  try {
    const data = await api('/api/recipes/' + encodeURIComponent(slug));
    recipe = data.recipe;
    isFavourite = data.isFavourite;
    draw();
  } catch (err) {
    $('#page').innerHTML = `<div class="card" style="text-align:center"><h2>Recipe not found</h2><p class="muted">${esc(err.message)}</p><a class="btn btn-primary" href="/">Go home</a></div>`;
  }
}
load();
