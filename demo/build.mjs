import {constants} from 'node:fs';
import {lstat, mkdtemp, open, realpath, rename, rm, writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {basename, dirname, extname, isAbsolute, join, relative, resolve} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';

export const GAME_SOURCES = Object.freeze({
  'take-file.mjs': 'scene/src/camera/take-file.mjs',
  'take-handoff.mjs': 'scene/src/camera/take-handoff.mjs',
  'limb-take.mjs': 'scene/src/camera/limb-take.mjs',
  'limb-pose.mjs': 'scene/src/camera/limb-pose.mjs',
  'hand-pose.mjs': 'scene/src/camera/hand-pose.mjs',
  'hand.mjs': 'scene/src/joint/fingers/hand.mjs',
  'view-controls.mjs': 'scene/src/activity/view-controls.mjs',
  'ns-body.mjs': 'scene/src/ns-body.mjs',
  'ns-bodymap.mjs': 'scene/src/ns-bodymap.mjs',
  'ns-body-arm-bridge.mjs': 'scene/src/ns-body-arm-bridge.mjs',
  'ns-regional-layers.mjs': 'scene/src/ns-regional-layers.mjs',
  'ns-rig.mjs': 'scene/src/ns-rig.mjs',
  'ns-body-shape.mjs': 'scene/src/ns-body-shape.mjs',
  'ns-math.mjs': 'scene/src/ns-math.mjs',
  'ns-arm.mjs': 'scene/src/ns-arm.mjs',
  'ns-assets.mjs': 'scene/src/ns-assets.mjs',
  'ns-colors.mjs': 'scene/src/ns-colors.mjs',
  'ns-activation-wave.mjs': 'scene/src/ns-activation-wave.mjs',
  'ns-dance.mjs': 'scene/src/ns-dance.mjs',
  'ns-obj.mjs': 'scene/src/ns-obj.mjs',
  'ns-pack.mjs': 'scene/src/ns-pack.mjs',
  'take-three.mjs': 'vendor/three.module.js',
  'take-three-licence.txt': 'vendor/LICENSE',
  'take-body-rig.json': 'lite/mobile-packs/BODY-RIG.json',
  'take-body.nspack': 'lite/mobile-packs/fullbody.nspack',
  'take-anatomy.json': 'inputs/FULLBODY-MESH-MANIFEST.json',
  'take-arm.nspack': 'lite/mobile-packs/arm-brain.nspack',
  'take-arm-manifest.json': 'inputs/MESH-MANIFEST.json',
  'take-head-manifest.json': 'packets/bodyparts3d-head-r1/HEAD-MESH-MANIFEST.json',
  'take-face-manifest.json': 'packets/face-muscles-r1/FACE-MESH-MANIFEST.json',
  'take-muscle-manifest.json': 'packets/missing-muscles-r1/MISSING-MUSCLES-MESH-MANIFEST.json',
  'take-rig-credits.txt': 'CREDITS-AND-LICENCES.md',
  'take-anatomy-credits.txt': 'packets/bodyparts3d-fullbody-r1/ATTRIBUTION-AND-LICENCES.txt'
});
const gameSources = fileURLToPath(new URL('../docs/previews/neurosurge', import.meta.url));

// Copy the game's take reader and its local pose dependencies. The viewer can
// then validate historical takes offline through the same code as the game.
export const SOURCE_FILES = Object.freeze([
  'app.mjs', 'core.mjs', 'datasets.json', 'index.html', 'plot.mjs', 'style.css', 'report-export.mjs',
  'packet-policy-bridge.mjs', 'policy-report-view.mjs', 'compat-policy.mjs',
  'hash.mjs', 'reasons.mjs', 'vocabulary.mjs',
  'palm-model.json', 'palm-model.mjs', 'replay-view.mjs',
  'calibration-summary.json', 'calibration-view.mjs',
  'r2-replay.mjs', 'r2-calibration-state.json', 'r2-source.json', 'r2-trial-index.json',
  'neurosurge-recording.mjs', 'take-pose.mjs', 'take-pose-renderer.mjs',
  'take-pose-assets.mjs', 'take-left-arm.mjs', ...Object.keys(GAME_SOURCES)
]);
const SELECTION = 'data-companion-personal-trial-replay-v1';
const sha256 = value => createHash('sha256').update(value).digest('hex');

function containsPath(parent, child) {
  const part = relative(parent, child);
  return part === '' || (!isAbsolute(part) && part !== '..' && !part.startsWith(`..${process.platform === 'win32' ? '\\' : '/'}`));
}

async function plainDirectory(path) {
  const info = await lstat(path);
  if (!info.isDirectory() || info.isSymbolicLink() || await realpath(path) !== path) {
    throw new Error('Build paths must be real directories without symlink components.');
  }
}

async function outputExists(path) {
  try {
    const info = await lstat(path);
    if (!info.isDirectory() || info.isSymbolicLink()) throw new Error('Output must be an owned directory, never a symlink or file.');
    return true;
  } catch (error) {
    if (error.code === 'ENOENT') return false;
    throw error;
  }
}

async function readSources(sourceDir, gameSourceDir) {
  const files = [];
  for (const source of SOURCE_FILES) {
    const gamePath = GAME_SOURCES[source];
    const path = gamePath ? join(gameSourceDir, gamePath) : join(sourceDir, source);
    const info = await lstat(path);
    if (!info.isFile() || info.isSymbolicLink() || (gamePath && await realpath(path) !== path)) {
      throw new Error(`Selected source must be a regular file: ${source}`);
    }
    const handle = await open(path, constants.O_RDONLY | constants.O_NOFOLLOW);
    try {
      if (!(await handle.stat()).isFile()) throw new Error(`Selected source is not a regular file: ${source}`);
      const bytes = await handle.readFile();
      files.push({source, bytes, sourceSha256: sha256(bytes)});
    } finally {
      await handle.close();
    }
  }
  return files;
}

function identity(files, selection) {
  return sha256(JSON.stringify({selection, files: files.map(file => [file.source, file.bytes.length, file.sourceSha256])}));
}

function rewriteURL(value, mapping, allowBare) {
  const match = /^(\.\/|\/)?([^/?#]+)([?#][\s\S]*)?$/.exec(value);
  if (!match || (!allowBare && !match[1]) || !mapping.has(match[2])) return value;
  return `${match[1] || ''}${mapping.get(match[2])}${match[3] || ''}`;
}

function quotedEnd(text, start) {
  const quote = text[start];
  for (let at = start + 1; at < text.length; at++) {
    if (text[at] === '\\') at++;
    else if (text[at] === quote) return at + 1;
  }
  throw new Error('Unterminated source string.');
}

// Literal import/export specifiers and fetch/new URL arguments only. A small
// lexer keeps comments, unrelated strings, regexes and template text intact.
function rewriteModule(text, mapping, aliases = new Map()) {
  const edits = [];
  function scan(start, interpolation = false) {
    const previous = [];
    let depth = 0;
    for (let at = start; at < text.length;) {
      const char = text[at];
      const last = previous.at(-1);
      if (/\s/.test(char)) { at++; continue; }
      if (text.startsWith('//', at)) { const end = text.indexOf('\n', at + 2); at = end < 0 ? text.length : end; continue; }
      if (text.startsWith('/*', at)) { const end = text.indexOf('*/', at + 2); if (end < 0) throw new Error('Unterminated source comment.'); at = end + 2; continue; }
      if (char === '"' || char === "'") {
        const end = quotedEnd(text, at);
        const value = text.slice(at + 1, end - 1);
        const directImport = last === 'from' || last === 'import';
        const call = last === '(' ? previous.at(-2) : null;
        const callOwner = previous.at(-3);
        const localCall = (call === 'import' || call === 'fetch') && callOwner !== '.' && callOwner !== '?.';
        const urlCall = call === 'URL' && callOwner === 'new';
        if (directImport || localCall || urlCall) {
          const replacement = aliases.get(value) ?? rewriteURL(value, mapping, call === 'fetch' || urlCall);
          if (replacement !== value) edits.push({start: at + 1, end: end - 1, replacement});
        }
        previous.push('literal'); at = end; continue;
      }
      if (char === '`') {
        at++;
        while (at < text.length && text[at] !== '`') {
          if (text[at] === '\\') at += 2;
          else if (text.startsWith('${', at)) at = scan(at + 2, true);
          else at++;
        }
        if (at >= text.length) throw new Error('Unterminated source template.');
        previous.push('literal'); at++; continue;
      }
      const regexStart = char === '/' && (!last || (last.length === 1 && '({[=,:;!?&|+*%<>~^-'.includes(last)) || ['return', 'throw', 'case', 'yield', '=>'].includes(last));
      if (regexStart) {
        at++; let bracket = false;
        while (at < text.length) {
          if (text[at] === '\\') at += 2;
          else if (text[at] === '/' && !bracket) { at++; break; }
          else { if (text[at] === '[') bracket = true; if (text[at] === ']') bracket = false; at++; }
        }
        while (/[a-z]/i.test(text[at] || '') && at < text.length) at++;
        previous.push('literal'); continue;
      }
      if (/[\w$]/.test(char)) {
        const match = /^[\w$]+/.exec(text.slice(at))[0]; previous.push(match); at += match.length; continue;
      }
      if (char === '}' && interpolation && depth === 0) return at + 1;
      if (char === '{') depth++;
      if (char === '}') depth--;
      const punctuation = text.startsWith('?.', at) || text.startsWith('=>', at) ? text.slice(at, at + 2) : char;
      previous.push(punctuation); at += punctuation.length;
    }
    if (interpolation) throw new Error('Unterminated source template expression.');
    return text.length;
  }
  scan(0);
  for (const edit of edits.sort((a, b) => b.start - a.start)) text = text.slice(0, edit.start) + edit.replacement + text.slice(edit.end);
  return text;
}

function rewriteHTML(text, mapping, pages) {
  return text.replace(/<!--[\s\S]*?-->|<script\b(?:[^"'<>]|"[^"]*"|'[^']*')*>[\s\S]*?<\/script\s*>|<(?:[^"'<>]|"[^"]*"|'[^']*')*>/gi, tag => {
    if (tag.startsWith('<!--')) return tag;
    const end = /^<(?:[^"'<>]|"[^"]*"|'[^']*')*>/.exec(tag)?.[0].length || tag.length;
    const original = tag.slice(0, end);
    const attributes = /(\s+)([^\s"'<>/=]+)(\s*=\s*)(?:(["'])([\s\S]*?)\4|([^\s"'=<>`]+))/g;
    const pagesLink = pages && /^<a\s/i.test(original)
      ? [...original.matchAll(attributes)].find(match => /^data-pages-href$/i.test(match[2]))
      : undefined;
    const pagesHref = pagesLink?.[5] ?? pagesLink?.[6];
    const opening = original.replace(attributes, (whole, space, name, equals, quote, quoted, bare) => {
      if (!/^(src|href)$/i.test(name)) return whole;
      const value = quoted ?? bare;
      const next = name.toLowerCase() === 'href' && pagesHref ? pagesHref : rewriteURL(value, mapping, true);
      return next === value ? whole : `${space}${name}${equals}${quote || ''}${next}${quote || ''}`;
    });
    const body = tag.slice(end);
    if (/^<script\b/i.test(opening) && /\btype\s*=\s*(["'])module\1/i.test(opening) && !/\bsrc\s*=/i.test(opening)) {
      const close = /<\/script\s*>$/i.exec(body);
      return opening + rewriteModule(body.slice(0, close.index), mapping) + close[0];
    }
    return opening + body;
  });
}

/** Replace one owned output directory. Enable pages links when publishing alongside the wrist previews. */
export async function build({sourceDir = 'src', gameSourceDir = gameSources, outputDir = 'dist', pages = false} = {}) {
  sourceDir = resolve(sourceDir); gameSourceDir = resolve(gameSourceDir); outputDir = resolve(outputDir);
  if ([sourceDir, gameSourceDir].some(path => containsPath(path, outputDir) || containsPath(outputDir, path))) {
    throw new Error('Source and output directories must not overlap.');
  }
  await plainDirectory(sourceDir);
  await plainDirectory(dirname(outputDir));
  await outputExists(outputDir);
  const files = await readSources(sourceDir, gameSourceDir);
  const selection = pages ? `${SELECTION}-pages` : SELECTION;
  const buildId = identity(files, selection);
  const mapping = new Map(files.map(({source}) => [source, extname(source) === '.html' ? source : `${basename(source, extname(source))}.${buildId}${extname(source)}`]));
  const outputs = files.map(file => {
    let bytes = file.bytes;
    if (/\.(html|mjs)$/.test(file.source)) {
      const text = bytes.toString('utf8');
      if (!Buffer.from(text).equals(bytes)) throw new Error(`Selected text must be valid UTF-8: ${file.source}`);
      const aliases = file.source === 'hand-pose.mjs'
        ? new Map([['../joint/fingers/hand.mjs', `./${mapping.get('hand.mjs')}`]]) : undefined;
      bytes = Buffer.from(extname(file.source) === '.html' ? rewriteHTML(text, mapping, pages) : rewriteModule(text, mapping, aliases));
    }
    return {...file, output: mapping.get(file.source), outputBytes: bytes};
  });
  const manifest = {schemaVersion: 1, selection, hashAlgorithm: 'sha256', buildId, files: outputs.map(file => ({source: file.source, sourceBytes: file.bytes.length, sourceSha256: file.sourceSha256, output: file.output, outputBytes: file.outputBytes.length, outputSha256: sha256(file.outputBytes)}))};
  let stage = await mkdtemp(join(dirname(outputDir), `.${basename(outputDir)}-build-`));
  let backup;
  let installed = false;
  try {
    for (const file of outputs) await writeFile(join(stage, file.output), file.outputBytes, {flag: 'wx'});
    await writeFile(join(stage, 'build-manifest.json'), `${JSON.stringify(manifest)}\n`, {flag: 'wx'});
    if (identity(await readSources(sourceDir, gameSourceDir), selection) !== buildId) throw new Error('Selected source changed during build; output was not replaced.');
    if (await outputExists(outputDir)) {
      backup = `${stage}-previous`;
      await rename(outputDir, backup);
    }
    try {
      await rename(stage, outputDir);
      stage = undefined; installed = true;
    } catch (error) {
      if (backup) { await rename(backup, outputDir); backup = undefined; }
      throw error;
    }
    if (backup) { await rm(backup, {recursive: true}); backup = undefined; }
    return manifest;
  } finally {
    if (stage) await rm(stage, {recursive: true, force: true});
    // A failed rollback must retain the previous build for explicit recovery.
    if (backup && installed) await rm(backup, {recursive: true, force: true});
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  const manifest = await build({pages: process.argv.includes('--pages', 2)});
  console.log(`Built browser-local data companion ${manifest.buildId} (${manifest.files.length} selected files).`);
}
