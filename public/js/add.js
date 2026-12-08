// add.js - "What's in your kitchen?" page (photo, typing, quick-add)

renderHeader('find', { stepper: 1 });
renderFooter();
$('#find-btn').innerHTML = ICONS.sparkle + ' Find my recipes';

const QUICK = ['anda', 'chawal', 'pyaaz', 'tamatar', 'aloo', 'chicken', 'dahi', 'tel', 'namak', 'masala', 'daal', 'lehsan', 'atta', 'doodh'];
let picked = [];        // words chosen with quick-add chips
let photoFile = null;   // the uploaded photo, if any

// Keep what the user typed last time (if they came back to change it)
$('#typed').value = Pantry.get().typed || '';
picked = Pantry.get().picked || [];

// ---------- Quick add chips + tray ----------
function drawChips() {
  $('#quick').innerHTML = QUICK.filter(w => !picked.includes(w))
    .map(w => `<button type="button" class="chip" data-word="${esc(w)}">${ICONS.plus} ${esc(w)}</button>`).join('');
  $('#tray').innerHTML = picked.length
    ? picked.map(w => `<span class="pill">${esc(w)}<button type="button" data-remove="${esc(w)}" aria-label="Remove ${esc(w)}">×</button></span>`).join('')
    : '<span style="color:#C9CEFF;font-weight:600">Tap chips above to add items here</span>';
  $('#tray-label').textContent = `Quick-add items · ${picked.length}`;
}

$('#quick').addEventListener('click', e => {
  const btn = e.target.closest('[data-word]');
  if (!btn) return;
  picked.push(btn.dataset.word);
  drawChips();
});
$('#tray').addEventListener('click', e => {
  const btn = e.target.closest('[data-remove]');
  if (!btn) return;
  picked = picked.filter(w => w !== btn.dataset.remove);
  drawChips();
});
drawChips();

// ---------- Photo ----------
$('#photo').addEventListener('change', () => {
  photoFile = $('#photo').files[0] || null;
  if (!photoFile) return;
  const url = URL.createObjectURL(photoFile);
  $('#dropzone').classList.add('has-photo');
  $('#drop-text').innerHTML = `<img src="${url}" alt="Your fridge photo"><b style="color:var(--teal)">Photo added · click to change</b>`;
});

// Drag and drop onto the box
$('#dropzone').addEventListener('dragover', e => e.preventDefault());
$('#dropzone').addEventListener('drop', e => {
  e.preventDefault();
  if (e.dataTransfer.files[0]) {
    $('#photo').files = e.dataTransfer.files;
    $('#photo').dispatchEvent(new Event('change'));
  }
});

// If the AI is off, photo reading can't work: say so clearly
api('/api/pantry/status').then(s => {
  if (!s.aiEnabled) {
    $('#dropzone').style.pointerEvents = 'none';
    $('#dropzone').style.opacity = '.6';
    $('#photo-tip').innerHTML = 'Photo reading is resting right now (no AI key). Typing and quick-add still work.';
  }
}).catch(() => {});

// ---------- Find my recipes ----------
function showError(message) {
  $('#error-box').textContent = message;
  $('#error-box').classList.remove('hidden');
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

$('#find-btn').addEventListener('click', async () => {
  $('#error-box').classList.add('hidden');
  const typed = $('#typed').value.trim();
  const allText = [typed, picked.join(', ')].filter(Boolean).join(', ');

  if (!allText && !photoFile) {
    return showError('Add a photo, type something, or tap a quick-add chip first.');
  }

  const form = new FormData();
  form.append('text', allText);
  if (photoFile) form.append('photo', photoFile);

  const stop = showLoading('Our wizard is reading your kitchen', 'Next, you will check the list before we pick recipes.');
  try {
    const data = await api('/api/pantry/read', { method: 'POST', form });
    Pantry.set({ words: data.words, typed, picked, matched: [] });
    location.href = '/confirm.html';
  } catch (err) {
    stop();
    showError(err.message);
  }
});
