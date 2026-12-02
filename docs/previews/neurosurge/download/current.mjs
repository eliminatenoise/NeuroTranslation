const releases = 'https://github.com/eliminatenoise/NeuroTranslation/releases/';

export function currentDownload(manifest, edition) {
  if (edition !== 'full' && edition !== 'lite') throw new Error('Unknown edition.');
  const full = edition === 'full';
  const key = full ? 'offline_full_movement_preview' : 'offline_movement_preview';
  const filename = full ? 'NeuroSurge-Full.zip' : 'NeuroSurge-Lite.zip';
  const row = manifest?.[key];
  const tagPrefix = releases + 'tag/';
  const tag = typeof row?.release === 'string' && row.release.startsWith(tagPrefix)
    ? row.release.slice(tagPrefix.length) : '';
  if (!/^[A-Za-z0-9][A-Za-z0-9._+-]*$/.test(tag) ||
      row.download !== releases + 'download/' + tag + '/' + filename ||
      !Number.isSafeInteger(row.bytes) || row.bytes < 1 ||
      typeof row.sha256 !== 'string' || !/^[0-9a-f]{64}$/.test(row.sha256)) {
    throw new Error('The release details could not be verified.');
  }
  return {url: row.download, filename, sha256: row.sha256, bytes: row.bytes};
}

async function startDownload() {
  const status = document.getElementById('status');
  status.hidden = false;
  status.textContent = 'Looking up the current release…';
  try {
    const response = await fetch(new URL('../../manifest.json', document.baseURI), {
      credentials: 'omit', redirect: 'error', cache: 'no-store'
    });
    if (!response.ok) throw new Error('Release details unavailable.');
    const file = currentDownload(await response.json(), document.documentElement.dataset.edition);
    const link = document.getElementById('zip');
    link.href = file.url;
    link.textContent = 'Download ' + file.filename;
    document.getElementById('bytes').textContent = file.bytes.toLocaleString('en') + ' bytes';
    document.getElementById('sha256').textContent = file.sha256;
    document.getElementById('details').hidden = false;
    status.textContent = 'Your download should start automatically. You can also use the ZIP link below.';
    window.location.assign(file.url);
  } catch {
    status.textContent = 'Open the download on the preview menu to get the current ZIP and its checksums.';
  }
}

if (typeof document !== 'undefined') startDownload();
