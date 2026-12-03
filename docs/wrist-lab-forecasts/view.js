'use strict';

const el = id => document.getElementById(id);
const data = window.WRIST_LABS;
const order = ['last', 'trend', 'local', 'shared', 'conditioned'];
const controls = ['site', 'direction', 'gap', 'lead'];
const methods = {
  last: { label: 'Repeat last reading', color: '#495e75' },
  trend: { label: 'Damped torque trend', color: '#985616' },
  local: { label: 'One lab', color: '#175ac1' },
  shared: { label: 'Both labs', color: '#943674' },
  conditioned: { label: 'Both labs, separate inputs and outputs', color: '#137265' },
};
const settings = {
  bham: { group: 'people', instrument: 'A dynamometer recorded torque during a guided wrist movement.' },
  borner: { group: 'pairs', instrument: 'A transducer measured torque at the handle during solo wrist tracking.' },
};
const active = new Set(['last', 'local', 'shared', 'conditioned']);
let revealed = false;
let pending = 0;

const vector = (row, length) => Array.isArray(row) && row.length === length && row.every(Number.isFinite);
const grid = row => Array.isArray(row) && row.length === 4 && row.every(values => vector(values, 3));
const positive = value => Number.isInteger(value) && value > 0;

function ready(bundle) {
  if (!bundle || bundle.version !== 1 || !vector(bundle.historyMs, 8)
      || !vector(bundle.gapMs, 4) || !vector(bundle.horizonsMs, 3)) return false;
  return Object.keys(settings).every(id => {
    const site = bundle.sites?.[id];
    return site && positive(site.groups) && positive(site.developmentGroups)
      && order.every(name => grid(site.development?.[name]))
      && ['increasing', 'decreasing'].every(key => {
        const caseData = site.directions?.[key];
        return caseData && positive(caseData.groups) && positive(caseData.rows)
          && vector(caseData.angle, 8) && vector(caseData.torque, 8) && vector(caseData.measured, 3)
          && order.every(name => grid(caseData.forecasts?.[name]));
      });
  });
}

function number(value) {
  return (Math.abs(value) < .0005 ? 0 : value).toFixed(3).replace('-', '−');
}

function state() {
  const site = el('site').value;
  const collection = data.sites[site];
  const gap = data.gapMs.indexOf(Number(el('gap').value));
  const lead = data.horizonsMs.indexOf(Number(el('lead').value));
  return { site, collection, gap, lead, shown: collection.directions[el('direction').value],
    last: data.historyMs.length - gap - 2 };
}

function restoreComparisonRoute() {
  const query = new URLSearchParams(location.search);
  for (const id of controls) {
    const control = el(id);
    const choice = query.get(id);
    if (Array.from(control.options).some(option => option.value === choice)) control.value = choice;
  }
  revealed = query.get('measured') === 'true';
  if (query.has('lines')) {
    const requested = query.get('lines');
    const lines = requested ? requested.split(',') : [];
    if (lines.every(name => order.includes(name))) {
      active.clear();
      for (const name of lines) active.add(name);
    }
  }
}

function updateComparisonLinks() {
  const query = new URLSearchParams(controls.map(id => [id, el(id).value]));
  query.set('measured', String(revealed));
  query.set('lines', order.filter(name => active.has(name)).join(','));
  carryComparisonRoute(query);
}

function frame(canvas) {
  const box = canvas.getBoundingClientRect();
  const ratio = Math.min(window.devicePixelRatio || 1, 2);
  const width = Math.max(1, Math.round(box.width * ratio));
  const height = Math.max(1, Math.round(box.height * ratio));
  if (canvas.width !== width) canvas.width = width;
  if (canvas.height !== height) canvas.height = height;
  const pen = canvas.getContext('2d');
  if (!pen) return null;
  pen.setTransform(ratio, 0, 0, ratio, 0, 0);
  pen.clearRect(0, 0, box.width, box.height);
  pen.font = '12px system-ui, sans-serif';
  return { pen, width: box.width, height: box.height };
}

function line(pen, points, color, thickness, dash = []) {
  if (points.length < 2) return;
  pen.beginPath();
  points.forEach(([x, y], i) => (i === 0 ? pen.moveTo(x, y) : pen.lineTo(x, y)));
  pen.lineWidth = thickness;
  pen.strokeStyle = color;
  pen.setLineDash(dash);
  pen.stroke();
  pen.setLineDash([]);
}

function dot(pen, x, y, radius, color, measured = false) {
  pen.fillStyle = color;
  if (measured) {
    pen.fillRect(x - radius, y - radius, radius * 2, radius * 2);
  } else {
    pen.beginPath();
    pen.arc(x, y, radius, 0, 2 * Math.PI);
    pen.fill();
  }
}

function drawTorques({ shown, gap, lead, last }) {
  const chart = frame(el('torque'));
  if (!chart) return;
  const { pen, width, height } = chart;
  const start = 62;
  const end = width - 22;
  const top = 27;
  const bottom = height - 35;
  const x = t => start + (end - start) * (t + 350) / 970;
  const forecasts = order.filter(name => active.has(name));
  const torque = shown.torque.slice(0, last + 1);
  const all = [...torque, ...forecasts.flatMap(name => shown.forecasts[name][gap]), ...(revealed ? shown.measured : [])];
  const minimum = Math.min(...all);
  const maximum = Math.max(...all);
  const padding = Math.max(.0015, (maximum - minimum) * .12);
  const low = minimum - padding;
  const high = maximum + padding;
  const y = value => bottom - (bottom - top) * (value - low) / (high - low);

  pen.fillStyle = '#edf2f6';
  pen.fillRect(x(data.historyMs[last]), top, x(0) - x(data.historyMs[last]), bottom - top);
  for (let i = 0; i <= 4; i += 1) {
    const value = low + i * (high - low) / 4;
    const at = y(value);
    line(pen, [[start, at], [end, at]], '#dbe3eb', 1);
    pen.fillStyle = '#455b71';
    pen.textAlign = 'right';
    pen.fillText(number(value), start - 7, at + 4);
  }
  line(pen, [[x(0), top], [x(0), bottom]], '#5e7389', 1, [4, 4]);
  line(pen, [[x(data.horizonsMs[lead]), top], [x(data.horizonsMs[lead]), bottom]], '#a8bac9', 1);
  pen.fillStyle = '#374c62';
  pen.textAlign = 'right';
  pen.fillText('N·m', start - 6, top - 8);
  if (x(0) - x(data.historyMs[last]) > 57) pen.fillText('Left out', x(0) - 5, top + 16);
  pen.textAlign = 'center';
  const times = width < 480 ? [-350, 0, 300, 600] : [-350, -200, 0, 100, 300, 600];
  for (const t of times) pen.fillText(String(t).replace('-', '−'), x(t), bottom + 19);
  pen.textAlign = 'right';
  pen.fillText('ms', end, bottom + 32);

  const earlier = torque.map((value, i) => [x(data.historyMs[i]), y(value)]);
  line(pen, earlier, '#263549', 2.25);
  earlier.forEach(([px, py]) => dot(pen, px, py, 2.5, '#263549'));
  for (const name of forecasts) {
    const series = shown.forecasts[name][gap].map((value, i) => [x(data.horizonsMs[i]), y(value)]);
    const color = methods[name].color;
    line(pen, series, color, 1.35, [3, 4]);
    series.forEach(([px, py], i) => dot(pen, px, py, i === lead ? 5 : 3.2, color));
  }
  if (revealed) {
    const actual = shown.measured.map((value, i) => [x(data.horizonsMs[i]), y(value)]);
    line(pen, actual, '#151e29', 2.1);
    actual.forEach(([px, py], i) => dot(pen, px, py, i === lead ? 4.8 : 3.3, '#151e29', true));
  }
}

function drawAngle({ shown }) {
  const chart = frame(el('motion'));
  if (!chart) return;
  const { pen, width, height } = chart;
  const end = width - 22;
  const mid = height / 2;
  const x = t => 62 + (end - 62) * (t + 350) / 350;
  line(pen, [[62, mid], [end, mid]], '#dbe3eb', 1);
  pen.fillStyle = '#455b71';
  pen.textAlign = 'right';
  pen.fillText('0', 55, mid + 4);
  const points = shown.angle.map((value, i) => [x(data.historyMs[i]), mid - value * (mid - 9)]);
  line(pen, points, '#17588a', 2.5);
  points.forEach(([px, py]) => dot(pen, px, py, 3, '#17588a'));
  pen.textAlign = 'center';
  pen.fillText('−350 ms', x(-350), height - 1);
  pen.textAlign = 'right';
  pen.fillText('0 ms', end + 4, height - 1);
}

function draw() {
  cancelAnimationFrame(pending);
  pending = requestAnimationFrame(() => {
    const context = state();
    drawTorques(context);
    drawAngle(context);
  });
}

function row(values) {
  const item = document.createElement('tr');
  values.forEach((value, i) => {
    const cell = document.createElement(i === 0 ? 'th' : 'td');
    if (i === 0) cell.scope = 'row';
    cell.textContent = value;
    item.append(cell);
  });
  return item;
}

function reflect() {
  const { site, collection, gap, lead, shown, last } = state();
  const unit = settings[site].group;
  const time = data.horizonsMs[lead];
  const actual = shown.measured[lead];
  el('population').textContent = `Example averages ${shown.rows.toLocaleString('en')} windows from ${shown.groups} ${unit} whose recordings were used for training.`;
  el('lab-fact').textContent = settings[site].instrument;
  el('time-heading').textContent = `${time} ms`;
  el('measured').textContent = revealed ? `Measured average at ${time} ms is ${number(actual)} N·m.` : 'The measured average is hidden.';
  el('reveal').setAttribute('aria-pressed', String(revealed));
  el('reveal').textContent = revealed ? 'Hide measured outcome' : 'Show measured outcome';
  el('score-scope').textContent = `Development scores come from ${collection.developmentGroups} separate ${unit} in this lab and cover both angle directions.`;
  const score = name => collection.development[name][gap][lead];
  const best = Math.min(...order.map(score));
  el('numbers').replaceChildren(...order.map(name => {
    const value = shown.forecasts[name][gap][lead];
    const item = row([methods[name].label, number(value), revealed ? number(Math.abs(value - actual)) : '—', number(score(name))]);
    item.classList.toggle('best', score(name) === best);
    return item;
  }));
  el('earlier').replaceChildren(...data.historyMs.map((timeMs, i) => row([
    `${String(timeMs).replace('-', '−')} ms`, i > last ? 'Left out' : number(shown.torque[i]), number(shown.angle[i]),
  ])));
  draw();
  updateComparisonLinks();
}

if (ready(data)) {
  restoreComparisonRoute();
  el('download').hidden = !['https:', 'http:'].includes(window.location.protocol);
  for (const name of order) {
    const button = document.createElement('button');
    const swatch = document.createElement('span');
    swatch.className = 'swatch';
    swatch.style.setProperty('--color', methods[name].color);
    swatch.setAttribute('aria-hidden', 'true');
    button.type = 'button';
    button.append(swatch, methods[name].label);
    button.setAttribute('aria-pressed', String(active.has(name)));
    button.addEventListener('click', () => {
      if (active.has(name)) active.delete(name);
      else active.add(name);
      button.setAttribute('aria-pressed', String(active.has(name)));
      draw();
      updateComparisonLinks();
    });
    el('legend').append(button);
  }
  for (const select of controls) {
    el(select).addEventListener('change', () => {
      if (select === 'site' || select === 'direction') revealed = false;
      reflect();
    });
  }
  el('reveal').addEventListener('click', () => { revealed = !revealed; reflect(); });
  el('notice').hidden = true;
  el('reader').hidden = false;
  const layout = new ResizeObserver(draw);
  layout.observe(el('torque'));
  layout.observe(el('motion'));
  reflect();
} else {
  el('notice').textContent = 'The comparison data could not be read. Open index.html from the complete download.';
}
