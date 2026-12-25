// The student card. The student page and the teacher page draw the same one, so
// students see exactly what their teacher sees.
import { duration, t } from './i18n.js';

const STRIP_MINUTES = 20;
const svg = (body) => `<svg viewBox="0 0 24 24" aria-hidden="true">${body}</svg>`;
const EYE = '<path d="M2 12s3.6-6.5 10-6.5S22 12 22 12s-3.6 6.5-10 6.5S2 12 2 12Z"/>';
export const ICONS = {
  looking: svg(`${EYE}<circle class="fill" cx="12" cy="12" r="3.2"/>`),
  away: svg(`${EYE}<circle class="fill" cx="17" cy="11.8" r="2.4"/>`),
  absent: svg('<circle cx="12" cy="8" r="3.6" stroke-dasharray="2.4 2.4"/><path stroke-dasharray="2.4 2.4" d="M5 20c0-4 3-6.4 7-6.4s7 2.4 7 6.4"/>'),
  paused: svg('<path d="M9 6v12M15 6v12"/>'),
  unknown: svg('<path d="M9 9.2a3 3 0 1 1 4.4 2.7c-.9.5-1.4 1.1-1.4 2.3"/><circle class="fill" cx="12" cy="17.6" r="1.1"/>'),
  offline: svg('<path d="M4 4l16 16M5 12.5a10 10 0 0 1 4-2.4M15.5 10.3a10 10 0 0 1 3.5 2.2M8.5 16a5 5 0 0 1 7 0"/>'),
};

const el = (tag, className) => Object.assign(document.createElement(tag), { className });

export function createCard({ onRemove } = {}) {
  const root = el('article', 'card');
  const name = el('h3', 'card-name');
  const state = el('p', 'card-state');
  const icon = el('span', 'card-icon');
  const label = el('span', 'card-label');
  const since = el('span', 'card-since');
  state.append(icon, label, since);
  const score = el('p', 'card-score');
  const number = el('strong', '');
  const caption = el('span', '');
  score.append(number, caption);
  const strip = el('div', 'strip');
  strip.setAttribute('role', 'img');
  const cells = Array.from({ length: STRIP_MINUTES }, () => el('i', ''));
  strip.append(...cells);
  root.append(name, state, score, strip);

  let current = null;
  let remove = null;
  if (onRemove) {
    remove = el('button', 'card-remove');
    remove.type = 'button';
    remove.addEventListener('click', () => onRemove(current));
    root.append(remove);
  }

  return {
    root,
    update(view, minute) {
      current = view;
      if (root.dataset.state !== view.state) {
        root.dataset.state = view.state;
        icon.innerHTML = ICONS[view.state];   // fixed markup from this file
      }
      name.textContent = name.title = view.name;
      label.textContent = t(view.state);
      since.textContent = duration(view.since_s);
      number.textContent = view.score === null ? '–' : t('percent', { p: view.score });
      caption.textContent = view.score === null ? t('no_score') : t('score');
      strip.setAttribute('aria-label', t('minute_strip'));
      const first = Math.max(0, minute - STRIP_MINUTES + 1);
      cells.forEach((cell, i) => {
        const value = view.minutes[first + i];
        cell.dataset.level = value === undefined ? 'none' : Math.min(4, Math.floor(value / 20));
        cell.title = value === undefined ? '' : t('minute_value', { n: first + i + 1, p: value });
      });
      if (remove) {
        remove.textContent = t('remove');
        remove.setAttribute('aria-label', `${t('remove')}: ${view.name}`);
      }
    },
  };
}
