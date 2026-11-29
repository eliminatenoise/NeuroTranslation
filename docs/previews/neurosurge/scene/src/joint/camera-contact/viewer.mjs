import {createPointView} from './point-view.mjs';
import {mechanicalView} from './rig-view.mjs';

const field = id => document.getElementById(id);
const video = field('video');
const point = createPointView(document, video);
field('point').append(point.element);
const modes = {
  rgb: 'The model sees the video through the selected time.',
  movement: 'The model receives earlier movement sensor readings.',
  touch: 'The model receives earlier touch readings on the chosen hand.',
  paired: 'The model receives movement and touch sensor histories.',
  fused: 'The model receives video, movement and touch.',
  hold: 'This forecast repeats the last recorded touch reading.'
};
let recordings = [];
let selected = null;
let revealed = false;
let clipURL = null;
let loadVersion = 0;
let rig;

function pauseAtIssue() {
  if (!clipURL || video.readyState < 1) return;
  video.pause();
  const at = Number(field('time').value);
  if (Number.isFinite(at) && Math.abs(video.currentTime - at) > 0.001) video.currentTime = at + 0.00001;
}

function setAvailability() {
  field('reveal').disabled = !selected || !clipURL || video.readyState < 2;
}

function unloadClip() {
  video.pause();
  video.removeAttribute('src');
  video.load();
  if (clipURL) URL.revokeObjectURL(clipURL);
  clipURL = null;
}

async function loadClip(item, version) {
  const response = await fetch(new URL(item.file, import.meta.url));
  if (!response.ok) throw Error('The recording could not be opened.');
  const bytes = await response.arrayBuffer();
  if (version !== loadVersion) return;
  const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
  const fingerprint = Array.from(digest, n => n.toString(16).padStart(2, '0')).join('');
  if (fingerprint !== item.sha256) throw Error('The video differs from the recording used for this forecast.');
  if (version !== loadVersion) return;
  // A complete local blob is seekable even when the offline launcher serves whole files.
  clipURL = URL.createObjectURL(new Blob([bytes], {type: 'video/mp4'}));
  video.src = clipURL;
  video.load();
}

function display() {
  if (!selected) return;
  const mode = field('mode').value;
  const at = Number(field('time').value);
  const side = field('side').value;
  const row = selected.observations.find(r => r.at_s === at && r.side === side);
  if (!row) return;
  const format = v => v === null ? 'Missing' : v.toFixed(selected.unit === 'N' ? 3 : 1) + ' ' + selected.unit;
  field('explanation').textContent = modes[mode] + ' The recorded outcome is the ' + selected.signal + '.';
  field('now').textContent = format(row.now);
  field('guess').textContent = format(mode === 'hold' ? row.hold : row.estimates[mode]);
  field('truth').textContent = revealed ? format(row.later) : 'Hidden';
  field('reveal').textContent = revealed ? 'Hide the later reading' : 'Reveal the later sensor reading';
  field('reveal').setAttribute('aria-pressed', String(revealed));
  setAvailability();
  const link = document.createElement('a');
  link.href = selected.source_url;
  link.textContent = selected.source;
  field('source').replaceChildren('Source recording · ', link);
}

function chooseCase() {
  const version = ++loadVersion;
  unloadClip();
  point.clear();
  revealed = false;
  field('status').textContent = '';
  selected = recordings.find(item => item.id === field('case').value);
  const times = [...new Set(selected.observations.map(row => row.at_s))];
  field('time').replaceChildren(...times.map(t => new Option(t.toFixed(1) + ' s', String(t))));
  display();
  loadClip(selected, version).catch(error => {
    if (version === loadVersion) {
      field('status').textContent = error.message;
      setAvailability();
    }
  });
}

field('case').onchange = chooseCase;
for (const name of ['side','mode','time']) field(name).addEventListener('change', () => {
  revealed = false;
  pauseAtIssue();
  display();
});
field('reveal').onclick = () => {
  pauseAtIssue();
  revealed = !revealed;
  display();
};
for (const type of ['playing','pause','ended']) video.addEventListener(type, () => {
  point.source('clip', !video.paused && !video.ended);
});
point.source('clip', false);
video.addEventListener('loadedmetadata', pauseAtIssue);
for (const type of ['loadeddata','canplay','seeked']) video.addEventListener(type, setAvailability);

function pose() {
  const frame = Number(field('rig-time').value);
  rig?.show(frame,field('rig-side').value);
  field('rig-clock').textContent = (frame * 0.1).toFixed(1) + ' s';
}
field('rig-time').oninput = pose;
field('rig-side').onchange = pose;
try {
  const response = await fetch(new URL('examples.json', import.meta.url));
  if (!response.ok) throw Error('The recorded examples could not be loaded.');
  recordings = (await response.json()).cases;
  for (const item of recordings) field('case').add(new Option(item.title + ' · ' + item.source, item.id));
  chooseCase();
} catch (error) {field('status').textContent = error.message;}
try {
  rig = await mechanicalView(field('rig'));
  field('rig-time').max = String(rig.frames - 1);
  pose();
} catch (error) {field('rig-status').textContent = error.message;}
addEventListener('pagehide', event => {
  if (event.persisted) {
    video.pause();
    point.clear();
    return;
  }
  ++loadVersion;
  unloadClip();
  point.dispose();
});
