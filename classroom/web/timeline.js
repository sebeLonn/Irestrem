// One line: the share of the class looking at the screen, minute by minute.
import { t } from './i18n.js';

const NS = 'http://www.w3.org/2000/svg';
const HEIGHT = 150;
const PAD = { left: 40, right: 44, top: 12, bottom: 24 };

const make = (tag, attributes = {}, text) => {
  const node = document.createElementNS(NS, tag);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  if (text !== undefined) node.textContent = text;
  return node;
};

export function createTimeline(box) {
  const empty = document.createElement('p');
  empty.className = 'chart-empty';
  const svg = make('svg', { role: 'img', height: HEIGHT });
  const tip = document.createElement('div');
  tip.className = 'tip';
  tip.hidden = true;
  box.append(empty, svg, tip);

  let points = [];
  let last = 1;
  let hover = null;

  const width = () => Math.max(box.clientWidth, 200);
  const x = (minute) => PAD.left + ((width() - PAD.left - PAD.right) * minute) / Math.max(last, 1);
  const y = (value) => PAD.top + ((HEIGHT - PAD.top - PAD.bottom) * (100 - value)) / 100;

  function draw() {
    empty.hidden = points.length > 0;
    svg.style.display = points.length ? '' : 'none';
    if (!points.length) {
      empty.textContent = t('timeline_empty');
      tip.hidden = true;
      return;
    }
    const w = width();
    svg.setAttribute('viewBox', `0 0 ${w} ${HEIGHT}`);
    const parts = [];
    for (const value of [0, 50, 100]) {
      parts.push(make('line', { class: 'grid-line', x1: PAD.left, x2: w - PAD.right, y1: y(value), y2: y(value) }));
      parts.push(make('text', { x: PAD.left - 8, y: y(value) + 4, 'text-anchor': 'end' }, t('percent', { p: value })));
    }
    for (const minute of last > 0 ? [0, last] : [0]) {
      parts.push(make('text', { x: x(minute), y: HEIGHT - 6, 'text-anchor': minute ? 'end' : 'start' },
        t('minute_axis', { n: minute + 1 })));
    }
    // A minute without measurements breaks the line instead of being drawn over.
    let path = '';
    let run = [];
    const area = (r) => `M${x(r[0][0])} ${y(0)}${r.map(([m, v]) => `L${x(m)} ${y(v)}`).join('')}L${x(r.at(-1)[0])} ${y(0)}Z`;
    const fills = [];
    points.forEach(([minute, value], i) => {
      const joined = i && points[i - 1][0] === minute - 1;
      if (!joined && run.length > 1) fills.push(area(run));
      if (!joined) run = [];
      run.push([minute, value]);
      path += `${joined ? 'L' : 'M'}${x(minute)} ${y(value)}`;
      const alone = !joined && points[i + 1]?.[0] !== minute + 1;
      if (alone && i < points.length - 1) parts.push(make('circle', { class: 'dot', cx: x(minute), cy: y(value), r: 2.5 }));
    });
    if (run.length > 1) fills.push(area(run));
    parts.push(make('path', { class: 'area', d: fills.join('') }), make('path', { class: 'line', d: path }));

    const [endMinute, endValue] = points.at(-1);
    parts.push(make('circle', { class: 'dot', cx: x(endMinute), cy: y(endValue), r: 4.5 }));
    parts.push(make('text', { class: 'end', x: x(endMinute) + 9, y: y(endValue) + 4 }, t('percent', { p: endValue })));

    const picked = points.find(([minute]) => minute === hover);
    tip.hidden = !picked;
    if (picked) {
      const [minute, value] = picked;
      parts.push(make('line', { class: 'cross', x1: x(minute), x2: x(minute), y1: PAD.top, y2: y(0) }));
      parts.push(make('circle', { class: 'dot', cx: x(minute), cy: y(value), r: 4.5 }));
      tip.textContent = t('minute_value', { n: minute + 1, p: value });
      tip.style.left = `${Math.min(Math.max(x(minute), 60), w - 60)}px`;
    }
    svg.setAttribute('aria-label', t('timeline_label', { p: endValue }));
    svg.replaceChildren(...parts);
  }

  svg.addEventListener('pointermove', (event) => {
    const at = event.clientX - svg.getBoundingClientRect().left;
    hover = points.reduce((best, [minute]) =>
      (best === null || Math.abs(x(minute) - at) < Math.abs(x(best) - at) ? minute : best), null);
    draw();
  });
  svg.addEventListener('pointerleave', () => { hover = null; draw(); });
  new ResizeObserver(draw).observe(box);

  return {
    update(timeline, minute) {
      points = Object.entries(timeline).map(([m, v]) => [Number(m), v]).sort((a, b) => a[0] - b[0]);
      last = Math.max(minute, points.at(-1)?.[0] ?? 0);
      draw();
    },
  };
}
