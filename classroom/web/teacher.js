import { api } from './api.js';
import { createCard, ICONS } from './card.js';
import { createTimeline } from './timeline.js';
import { duration, errorText, locale, startI18n, t } from './i18n.js';

const POLL_MS = 2000;
const STATES = ['looking', 'away', 'absent', 'paused', 'unknown', 'offline'];
const MEASURED = 3;           // the first three states are measurements
const NEEDS_LOOK = ['absent', 'away', 'offline', 'unknown', 'paused', 'looking'];
const $ = (id) => document.getElementById(id);

let page = null;              // login, classes, board
let code = null;
let classes = [];
let board = null;
let lost = false;
let timer = 0;
let request = 0;
const cards = new Map();
const timeline = createTimeline($('chart'));

// ── Pages ───────────────────────────────────────────────────────────────────

function show(next) {
  page = next;
  for (const id of ['login', 'classes', 'board']) $(id).hidden = id !== next;
  $('logout').hidden = next === 'login';
  $('back').hidden = next !== 'board';
}

/** The address holds the open class, so reload and the back button work. */
async function route() {
  clearTimeout(timer);
  request += 1;
  code = location.hash.slice(1) || null;
  board = null;
  lost = false;
  for (const card of cards.values()) card.root.remove();
  cards.clear();
  if (code) return poll();
  try {
    classes = await api('GET', '/api/classes');
    show('classes');
    drawClasses();
  } catch (error) {
    if (!signedOut(error)) {
      show('classes');
      $('new-error').textContent = errorText(error.key);
    }
  }
}

function signedOut(error) {
  if (error.status !== 401) return false;
  clearTimeout(timer);
  $('login-error').textContent = page && page !== 'login' ? errorText('login_required') : '';
  show('login');
  $('password').focus();
  return true;
}

async function poll() {
  clearTimeout(timer);
  const mine = ++request;
  try {
    const received = await api('GET', `/api/classes/${encodeURIComponent(code)}`);
    if (mine !== request) return;
    board = received;
    lost = false;
  } catch (error) {
    if (mine !== request || signedOut(error)) return;
    if (error.status === 404) { location.hash = ''; return; }
    lost = true;
  }
  if (board) {
    show('board');
    drawBoard();
  }
  timer = setTimeout(poll, POLL_MS);
}

/** Runs a button's request and shows a failure in the given element. */
async function act(button, errorBox, work) {
  button.disabled = true;
  if (errorBox) errorBox.textContent = '';
  try {
    await work();
  } catch (error) {
    if (signedOut(error)) return;
    if (errorBox) errorBox.textContent = errorText(error.key);
    else alert(errorText(error.key));
  } finally {
    button.disabled = false;
  }
}

// ── Class list ──────────────────────────────────────────────────────────────

function drawClasses() {
  $('no-classes').hidden = classes.length > 0;
  $('class-list').replaceChildren(...classes.map((item) => {
    const row = document.createElement('li');
    const link = document.createElement('a');
    link.href = `#${item.code}`;
    const title = document.createElement('strong');
    title.textContent = item.title;
    const line = document.createElement('span');
    line.textContent = t(item.ended ? 'class_line_ended' : 'class_line',
      { n: item.student_count, t: duration(item.elapsed_s) });
    const label = document.createElement('code');
    label.textContent = item.code;
    link.append(title, line, label);
    row.append(link);
    return row;
  }));
}

// ── Board ───────────────────────────────────────────────────────────────────

function drawBoard() {
  const { students, ended } = board;
  $('board-title').textContent = board.title;
  $('board-time').textContent = duration(board.elapsed_s);
  $('board-code').textContent = board.code;
  $('invite').hidden = ended;
  $('end').textContent = t(ended ? 'delete_class' : 'end_class');
  const local = ['localhost', '127.0.0.1', '[::1]'].includes(location.hostname);
  $('board-note').hidden = !ended && !local;
  $('board-note').textContent = t(ended ? 'ended_banner' : 'local_only');
  $('board-error').hidden = !lost;
  $('board-error').textContent = t('server_lost');

  drawNow(students);
  timeline.update(board.timeline, Math.floor(board.elapsed_s / 60));
  drawStudents(students);
}

function drawNow(students) {
  const counts = STATES.map((state) => students.filter((s) => s.state === state).length);
  const measured = counts.slice(0, MEASURED).reduce((a, b) => a + b, 0);
  $('hero-number').textContent = measured ? `${counts[0]} / ${measured}` : '–';
  $('hero-text').textContent = t(measured ? 'now_looking' : 'now_none');

  $('split').replaceChildren(...STATES.flatMap((state, i) => {
    if (!counts[i]) return [];
    const part = document.createElement('i');
    part.dataset.state = state;
    part.style.flexGrow = counts[i];
    return [part];
  }));
  $('legend').replaceChildren(...STATES.flatMap((state, i) => {
    if (!counts[i] && i >= MEASURED) return [];
    const item = document.createElement('li');
    item.dataset.state = state;
    item.innerHTML = ICONS[state];   // fixed markup from card.js
    const count = document.createElement('strong');
    count.textContent = counts[i];
    item.append(count, t(state));
    return [item];
  }));
}

function drawStudents(students) {
  const byName = (a, b) => a.name.localeCompare(b.name, locale(), { numeric: true });
  const byNeed = (a, b) => NEEDS_LOOK.indexOf(a.state) - NEEDS_LOOK.indexOf(b.state) || byName(a, b);
  const sorted = [...students].sort($('sort').value === 'attention' ? byNeed : byName);
  const minute = Math.floor(board.elapsed_s / 60);

  for (const [id, card] of cards) {
    if (!students.some((s) => s.id === id)) {
      card.root.remove();
      cards.delete(id);
    }
  }
  sorted.forEach((student, i) => {
    if (!cards.has(student.id)) cards.set(student.id, createCard({ onRemove: removeStudent }));
    const card = cards.get(student.id);
    card.update(student, minute);
    // Move a card only when its place changed, so focus and hover survive.
    if ($('grid').children[i] !== card.root) $('grid').insertBefore(card.root, $('grid').children[i] ?? null);
  });
  $('nobody').hidden = students.length > 0;
}

async function removeStudent(student) {
  if (!confirm(t('remove_confirm', { name: student.name }))) return;
  await act({}, null, () => api('DELETE', `/api/classes/${code}/students/${student.id}`));
  if (code) poll();
}

// ── Buttons ─────────────────────────────────────────────────────────────────

$('login-form').addEventListener('submit', (event) => {
  event.preventDefault();
  act(event.submitter ?? {}, $('login-error'), async () => {
    await api('POST', '/api/login', { password: $('password').value });
    $('password').value = '';
    await route();
  });
});
$('new-form').addEventListener('submit', (event) => {
  event.preventDefault();
  act(event.submitter ?? {}, $('new-error'), async () => {
    const created = await api('POST', '/api/classes', { title: $('title').value });
    $('title').value = '';
    location.hash = created.code;
  });
});
$('logout').addEventListener('click', () => act($('logout'), null, async () => {
  await api('POST', '/api/logout');
  clearTimeout(timer);
  request += 1;
  board = null;
  classes = [];
  page = null;
  history.replaceState(null, '', location.pathname);
  show('login');
}));
$('back').addEventListener('click', () => { location.hash = ''; });
$('sort').addEventListener('change', () => { if (board) drawStudents(board.students); });
$('end').addEventListener('click', () => act($('end'), null, async () => {
  const { ended } = board;
  if (!confirm(t(ended ? 'delete_confirm' : 'end_confirm'))) return;
  if (ended) {
    await api('DELETE', `/api/classes/${code}`);
    location.hash = '';
  } else {
    await api('POST', `/api/classes/${code}/end`);
    await poll();
  }
}));
function copyButton(button, label, value) {
  button.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(value());
      button.textContent = t('copied');
      setTimeout(() => { button.textContent = t(label); }, 2000);
    } catch {
      alert(t('copy_failed', { text: value() }));
    }
  });
}
copyButton($('copy-code'), 'copy_code', () => board.code);
copyButton($('copy-link'), 'copy_link', () => `${location.origin}/?code=${board.code}`);

window.addEventListener('hashchange', route);
startI18n(() => {
  if (page === 'classes') drawClasses();
  if (board) drawBoard();
});
route();
