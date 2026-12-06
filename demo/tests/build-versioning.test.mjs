import test, {after} from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {lstat, mkdir, mkdtemp, readFile, readdir, realpath, rm, symlink, writeFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {basename, dirname, join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {build, GAME_SOURCES, SOURCE_FILES} from '../build.mjs';

const ownedScratch = await mkdtemp(join(tmpdir(), 'neurotranslate-build-versioning-'));
after(() => rm(ownedScratch, {recursive: true, force: true}));
const scratch = await realpath(ownedScratch);
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const expectedSources = [
  'app.mjs', 'core.mjs', 'datasets.json', 'index.html', 'plot.mjs', 'style.css', 'report-export.mjs',
  'packet-policy-bridge.mjs', 'policy-report-view.mjs', 'compat-policy.mjs',
  'hash.mjs', 'reasons.mjs', 'vocabulary.mjs',
  'palm-model.json', 'palm-model.mjs', 'replay-view.mjs',
  'calibration-summary.json', 'calibration-view.mjs',
  'r2-replay.mjs', 'r2-calibration-state.json', 'r2-source.json', 'r2-trial-index.json',
  'neurosurge-recording.mjs', 'take-pose.mjs', 'take-pose-renderer.mjs', 'take-pose-assets.mjs', 'take-left-arm.mjs',
  'take-file.mjs', 'take-handoff.mjs', 'limb-take.mjs', 'limb-pose.mjs', 'hand-pose.mjs', 'hand.mjs',
  'view-controls.mjs', 'ns-body.mjs', 'ns-bodymap.mjs', 'ns-body-arm-bridge.mjs', 'ns-regional-layers.mjs',
  'ns-rig.mjs', 'ns-body-shape.mjs', 'ns-math.mjs', 'ns-arm.mjs', 'ns-assets.mjs', 'ns-colors.mjs',
  'ns-activation-wave.mjs', 'ns-dance.mjs', 'ns-obj.mjs', 'ns-pack.mjs', 'take-three.mjs', 'take-three-licence.txt', 'take-body-rig.json',
  'take-body.nspack', 'take-anatomy.json', 'take-arm.nspack', 'take-arm-manifest.json', 'take-head-manifest.json',
  'take-face-manifest.json', 'take-muscle-manifest.json', 'take-rig-credits.txt', 'take-anatomy-credits.txt'
];
const fixtures = {
  'take-pose.mjs': "export const openLegs = () => import('./take-leg-renderer.mjs');\n",
  'take-pose-renderer.mjs': "import './take-three.mjs';\n export const pack = new URL('./take-body.nspack', import.meta.url);\n export const arm = () => import('./take-left-arm.mjs');\n",
  'take-left-arm.mjs': "export const pack = new URL('./take-arm.nspack', import.meta.url);\n",
  'neurosurge-recording.mjs': "import './take-file.mjs';\n",
  'take-file.mjs': "import './limb-take.mjs'; import './limb-pose.mjs'; import './hand-pose.mjs';\n",
  'take-handoff.mjs': "import './take-file.mjs';\n",
  'limb-take.mjs': "import './limb-pose.mjs';\n",
  'limb-pose.mjs': "import './hand-pose.mjs';\n",
  'hand-pose.mjs': "import '../joint/fingers/hand.mjs';\n",
  'hand.mjs': "export const hand = 'ready';\n",
  'report-export.mjs': 'export const prepareAlignedReport = async () => null;\n',
  'r2-replay.mjs': "import './palm-model.mjs'; export const scoreR2Replay = () => null;\n",
  'r2-calibration-state.json': '{"kind":"build-test-state"}\n',
  'r2-source.json': '{"kind":"build-test-source"}\n',
  'r2-trial-index.json': '{"kind":"build-test-index"}\n',
  'calibration-summary.json': '{"kind":"build-test-only"}\n',
  'calibration-view.mjs': "export const load = () => fetch('./calibration-summary.json');\n",
  'palm-model.json': '{"kind":"build-test-only"}\n',
  'palm-model.mjs': 'export const fixtureOnly = true;\n',
  'replay-view.mjs': "import './palm-model.mjs'; import './r2-replay.mjs';\nexport const load = () => [fetch('./palm-model.json'), fetch('./r2-calibration-state.json'), fetch('./r2-source.json'), fetch('./r2-trial-index.json')];\n",
  'index.html': `<!doctype html>\n<link rel="stylesheet" href="style.css">\n<script type="module" src='./app.mjs'></script>\n<a href="./datasets.json?download=1#catalogue">Data</a>\n<link rel="preload" href=/core.mjs>\n<script type="module">import './core.mjs';</script>\n<link rel="icon" href="data:image/svg+xml,%3Csvg%3Eapp.mjs%3C/svg%3E">\n<script src="https://example.test/app.mjs"></script>\n<a href="//example.test/style.css">External</a>\n<div data-note='href="app.mjs"'>app.mjs</div>\n<!-- <script src="./app.mjs"></script> -->\n`,
  'app.mjs': `import './report-export.mjs';\nimport './calibration-view.mjs';\nimport {value} from './core.mjs';\nimport './plot.mjs';\nimport {project} from './packet-policy-bridge.mjs';\nimport {renderReport} from './policy-report-view.mjs';\nexport {value as other} from './core.mjs?rev=1#entry';\nconst lazy = () => import('./plot.mjs');\nconst data = () => fetch('./datasets.json');\nconst bareData = () => fetch('datasets.json?mode=1#data');\nconst resource = new URL('./datasets.json', import.meta.url);\nconst external = () => fetch('https://example.test/datasets.json');\nconst bareModule = () => import('core.mjs');\nconst words = "fetch('./datasets.json')";\nconst template = \`fetch('./datasets.json')\`;\nconst regex = /fetch\\('datasets.json'\\)/;\nconst embedded = \`value \${JSON.stringify({x: fetch('./datasets.json')})}\`;\nconst nested = \`value \${\`inner \${fetch("./datasets.json")}\`}\`;\n// fetch('./datasets.json')\n/* import './core.mjs'; */\n`,
  'core.mjs': `export {normalize} from "./plot.mjs";\nexport const value = 'é';\n`,
  'plot.mjs': 'export const normalize = value => value;\n',
  'style.css': '/* app.mjs is ordinary text here. */\nbody { font-family: Arial, sans-serif; }\n',
  'datasets.json': '{"datasets":[],"note":"app.mjs is ordinary JSON text"}\n',
  'packet-policy-bridge.mjs': `import {evaluate} from './compat-policy.mjs';\nimport {digest} from './hash.mjs';\nexport {REASON_CODES} from './reasons.mjs';\nexport const project = input => ({...evaluate(input), bridgeDigest: digest(input)});\n`,
  'policy-report-view.mjs': `import {project} from './packet-policy-bridge.mjs';\nexport {describeReason} from './compat-policy.mjs';\nexport {vocabulary} from './compat-policy.mjs';\nexport const renderReport = input => project(input);\n`,
  'compat-policy.mjs': `import {digest} from './hash.mjs';\nimport {REASON_CODES} from './reasons.mjs';\nimport {VOCABULARY} from './vocabulary.mjs';\nexport {describeReason} from './reasons.mjs';\nexport {VOCABULARY} from './vocabulary.mjs';\nexport * as vocabulary from './vocabulary.mjs';\nexport const evaluate = input => ({digest: digest(input), reason: REASON_CODES[0], vocabulary: VOCABULARY[0]});\n`,
  'hash.mjs': `import {VOCABULARY} from './vocabulary.mjs';\nexport const digest = value => VOCABULARY[0] + ':' + JSON.stringify(value);\n`,
  'reasons.mjs': `export {VOCABULARY} from './vocabulary.mjs';\nexport const REASON_CODES = Object.freeze(['DECLARATION_ONLY']);\nexport const describeReason = code => String(code);\n`,
  'vocabulary.mjs': `export const VOCABULARY = Object.freeze(['metadata']);\n`
};

async function fixture(label) {
  const root = await mkdtemp(join(scratch, `${label}-`));
  const sourceDir = join(root, 'src');
  const gameSourceDir = join(root, 'game');
  const outputDir = join(root, 'dist');
  await mkdir(sourceDir);
  for (const file of SOURCE_FILES) {
    const path = GAME_SOURCES[file] ? join(gameSourceDir, GAME_SOURCES[file]) : join(sourceDir, file);
    await mkdir(dirname(path), {recursive:true});
    await writeFile(path, fixtures[file] ?? 'Fixture data\n');
  }
  return {root, sourceDir, gameSourceDir, outputDir};
}

function outputFor(manifest, source) {
  const file = manifest.files.find(file => file.source === source);
  assert.ok(file, `${source} is selected`);
  return file.output;
}

async function checkManifest(paths, manifest) {
  assert.match(manifest.buildId, /^[a-f0-9]{64}$/);
  assert.equal(manifest.selection, 'data-companion-personal-trial-replay-v1');
  assert.deepEqual(manifest.files.map(file => file.source), expectedSources);
  assert.equal(outputFor(manifest, 'index.html'), 'index.html');
  assert.deepEqual((await readdir(paths.outputDir)).sort(), [...manifest.files.map(file => file.output), 'build-manifest.json'].sort());
  const saved = await readFile(join(paths.outputDir, 'build-manifest.json'), 'utf8');
  assert.deepEqual(JSON.parse(saved), manifest);
  assert.ok(saved.length < 256 + expectedSources.length * 380, 'manifest is compact');
  assert.ok(!saved.includes(scratch) && !saved.includes(paths.root) && !saved.includes('/home/'), 'no local absolute paths');
  for (const file of manifest.files) {
    assert.equal(file.source, basename(file.source));
    assert.equal(file.output, basename(file.output));
    assert.ok((await lstat(join(paths.outputDir, file.output))).isFile());
    const source = await readFile(GAME_SOURCES[file.source]
      ? join(paths.gameSourceDir, GAME_SOURCES[file.source]) : join(paths.sourceDir, file.source));
    const output = await readFile(join(paths.outputDir, file.output));
    assert.equal(hash(source), file.sourceSha256);
    assert.equal(source.length, file.sourceBytes);
    assert.equal(hash(output), file.outputSha256);
    assert.equal(output.length, file.outputBytes);
    if (file.source !== 'index.html') assert.ok(file.output.includes(`.${manifest.buildId}.`));
    let restored = output.toString('utf8');
    for (const dependency of manifest.files) {
      if (file.source === 'hand-pose.mjs' && dependency.source === 'hand.mjs') {
        restored = restored.replaceAll(`./${dependency.output}`, '../joint/fingers/hand.mjs');
      } else restored = restored.replaceAll(dependency.output, dependency.source);
    }
    assert.equal(restored, source.toString('utf8'), 'only selected reference substitutions alter source bytes');
  }
  assert.ok(!(await readdir(paths.root)).some(name => name.startsWith('.dist-')), 'no staged/backup siblings remain');
}

async function checkFixtureReferences(paths, manifest) {
  const reader = await readFile(join(paths.outputDir, outputFor(manifest, 'neurosurge-recording.mjs')), 'utf8');
  const gameReader = await readFile(join(paths.outputDir, outputFor(manifest, 'hand-pose.mjs')), 'utf8');
  assert.ok(reader.includes(`./${outputFor(manifest, 'take-file.mjs')}`));
  assert.ok(gameReader.includes(`./${outputFor(manifest, 'hand.mjs')}`));
  const legs = await readFile(join(paths.outputDir,outputFor(manifest,'take-pose-renderer.mjs')),'utf8');
  assert.ok(legs.includes(outputFor(manifest,'take-body.nspack')));
  assert.ok(legs.includes(outputFor(manifest,'take-three.mjs')));
  assert.ok(legs.includes(outputFor(manifest,'take-left-arm.mjs')));
  const left = await readFile(join(paths.outputDir,outputFor(manifest,'take-left-arm.mjs')),'utf8');
  assert.ok(left.includes(outputFor(manifest,'take-arm.nspack')));
  const replay = await readFile(join(paths.outputDir, outputFor(manifest, 'replay-view.mjs')), 'utf8');
  assert.ok(replay.includes(outputFor(manifest, 'palm-model.mjs')));
  assert.ok(replay.includes(outputFor(manifest, 'palm-model.json')));
  for (const source of ['r2-replay.mjs', 'r2-calibration-state.json', 'r2-source.json', 'r2-trial-index.json']) {
    assert.ok(replay.includes(outputFor(manifest, source)));
  }
  const calibration = await readFile(join(paths.outputDir, outputFor(manifest, 'calibration-view.mjs')), 'utf8');
  assert.ok(calibration.includes(outputFor(manifest, 'calibration-summary.json')));
  const module = await readFile(join(paths.outputDir, outputFor(manifest, 'app.mjs')), 'utf8');
  assert.ok(module.includes(outputFor(manifest, 'calibration-view.mjs')));
  assert.ok(module.includes(outputFor(manifest, 'report-export.mjs')));
  const html = await readFile(join(paths.outputDir, 'index.html'), 'utf8');
  const core = await readFile(join(paths.outputDir, outputFor(manifest, 'core.mjs')), 'utf8');
  const app = outputFor(manifest, 'app.mjs');
  const plot = outputFor(manifest, 'plot.mjs');
  const data = outputFor(manifest, 'datasets.json');
  const coreName = outputFor(manifest, 'core.mjs');
  const style = outputFor(manifest, 'style.css');
  const bridgeName = outputFor(manifest, 'packet-policy-bridge.mjs');
  const viewName = outputFor(manifest, 'policy-report-view.mjs');
  const policyName = outputFor(manifest, 'compat-policy.mjs');
  const hashName = outputFor(manifest, 'hash.mjs');
  const reasonsName = outputFor(manifest, 'reasons.mjs');
  const vocabularyName = outputFor(manifest, 'vocabulary.mjs');
  const bridge = await readFile(join(paths.outputDir, bridgeName), 'utf8');
  const view = await readFile(join(paths.outputDir, viewName), 'utf8');
  const policy = await readFile(join(paths.outputDir, policyName), 'utf8');
  const hashModule = await readFile(join(paths.outputDir, hashName), 'utf8');
  const reasons = await readFile(join(paths.outputDir, reasonsName), 'utf8');
  const expected = [
    [html, `href="${style}"`, style], [html, `src='./${app}'`, app],
    [html, `href="./${data}?download=1#catalogue"`, `${data}?download=1#catalogue`],
    [html, `href=/${coreName}>`, `/${coreName}`], [html, `import './${coreName}'`, coreName],
    [module, `from './${coreName}'`, coreName], [module, `import './${plot}'`, plot],
    [module, `from './${coreName}?rev=1#entry'`, `${coreName}?rev=1#entry`],
    [module, `import('./${plot}')`, plot], [module, `fetch('./${data}')`, data],
    [module, `fetch('${data}?mode=1#data')`, `${data}?mode=1#data`],
    [module, `new URL('./${data}',`, data], [module, `fetch("./${data}")`, data],
    [core, `from "./${plot}"`, plot],
    [module, `from './${bridgeName}'`, bridgeName], [module, `from './${viewName}'`, viewName],
    [bridge, `from './${policyName}'`, policyName], [bridge, `from './${hashName}'`, hashName],
    [bridge, `export {REASON_CODES} from './${reasonsName}'`, reasonsName],
    [view, `from './${bridgeName}'`, bridgeName], [view, `export {describeReason} from './${policyName}'`, policyName],
    [view, `export {vocabulary} from './${policyName}'`, policyName],
    [policy, `from './${hashName}'`, hashName], [policy, `from './${reasonsName}'`, reasonsName],
    [policy, `from './${vocabularyName}'`, vocabularyName],
    [policy, `export {describeReason} from './${reasonsName}'`, reasonsName],
    [policy, `export {VOCABULARY} from './${vocabularyName}'`, vocabularyName],
    [policy, `export * as vocabulary from './${vocabularyName}'`, vocabularyName],
    [hashModule, `from './${vocabularyName}'`, vocabularyName],
    [reasons, `export {VOCABULARY} from './${vocabularyName}'`, vocabularyName]
  ];
  for (const [text, reference, url] of expected) {
    assert.ok(text.includes(reference), `rewritten reference ${reference}`);
    const resolved = basename(new URL(url, 'https://build.test/').pathname);
    const file = manifest.files.find(file => file.output === resolved);
    assert.ok(file, 'reference resolves to current selected output');
    assert.equal(hash(await readFile(join(paths.outputDir, resolved))), file.outputSha256);
  }
  for (const unchanged of [
    `fetch('https://example.test/datasets.json')`, `import('core.mjs')`,
    `const words = "fetch('./datasets.json')"`, `const template = \`fetch('./datasets.json')\``,
    `const regex = /fetch\\('datasets.json'\\)/`, `// fetch('./datasets.json')`, `/* import './core.mjs'; */`
  ]) assert.ok(module.includes(unchanged), `unrelated module text stays exact: ${unchanged}`);
  for (const unchanged of [
    'href="data:image/svg+xml,%3Csvg%3Eapp.mjs%3C/svg%3E"',
    'src="https://example.test/app.mjs"', 'href="//example.test/style.css"',
    `<div data-note='href="app.mjs"'>app.mjs</div>`, '<!-- <script src="./app.mjs"></script> -->'
  ]) assert.ok(html.includes(unchanged), `unrelated HTML stays exact: ${unchanged}`);
}

test('identical source builds deterministically with current imports and catalogue URLs', {timeout: 10000}, async () => {
  assert.deepEqual([...SOURCE_FILES], expectedSources, 'only the reviewed companion, replay and fitted-state inputs are selected');
  const paths = await fixture('same-source');
  const first = await build(paths);
  const firstManifest = await readFile(join(paths.outputDir, 'build-manifest.json'));
  const second = await build(paths);
  assert.equal(first.buildId, second.buildId);
  assert.deepEqual(first, second);
  assert.deepEqual(await readFile(join(paths.outputDir, 'build-manifest.json')), firstManifest);
  await checkManifest(paths, second);
  const html = await readFile(join(paths.outputDir, 'index.html'), 'utf8');
  const app = await readFile(join(paths.outputDir, outputFor(second, 'app.mjs')), 'utf8');
  assert.ok(html.includes(outputFor(second, 'app.mjs')) && html.includes(outputFor(second, 'style.css')));
  for (const source of ['core.mjs', 'plot.mjs', 'datasets.json']) assert.ok(app.includes(outputFor(second, source)));
  await checkFixtureReferences(paths, second);
});

test('policy leaf change refreshes every URL, loads the new graph and replaces old generated assets', {timeout: 10000}, async () => {
  const paths = await fixture('version-change');
  const first = await build(paths);
  await checkFixtureReferences(paths, first);
  const firstView = await import(pathToFileURL(join(paths.outputDir, outputFor(first, 'policy-report-view.mjs'))).href);
  assert.deepEqual(firstView.renderReport({declared: true}), {digest: 'metadata:{"declared":true}', reason: 'DECLARATION_ONLY', vocabulary: 'metadata', bridgeDigest: 'metadata:{"declared":true}'});
  assert.equal(firstView.describeReason('DECLARATION_ONLY'), 'DECLARATION_ONLY', 'reexports resolve through the generated graph');
  assert.deepEqual(firstView.vocabulary.VOCABULARY, ['metadata']);
  await writeFile(join(paths.outputDir, 'obsolete.mjs'), 'obsolete');
  await mkdir(join(paths.outputDir, 'obsolete-directory'));
  await writeFile(join(paths.outputDir, 'obsolete-directory', 'old.json'), '{}');
  await writeFile(join(paths.sourceDir, 'vocabulary.mjs'), fixtures['vocabulary.mjs'].replace("['metadata']", "['metadata-r2']"));
  const second = await build(paths);
  assert.notEqual(first.buildId, second.buildId);
  for (const old of first.files.filter(file => file.source !== 'index.html')) {
    assert.notEqual(old.output, outputFor(second, old.source));
    await assert.rejects(lstat(join(paths.outputDir, old.output)), {code: 'ENOENT'});
  }
  assert.equal(first.files.find(file => file.source === 'app.mjs').sourceSha256, second.files.find(file => file.source === 'app.mjs').sourceSha256, 'app source did not change');
  const secondView = await import(pathToFileURL(join(paths.outputDir, outputFor(second, 'policy-report-view.mjs'))).href);
  assert.deepEqual(secondView.renderReport({declared: true}), {digest: 'metadata-r2:{"declared":true}', reason: 'DECLARATION_ONLY', vocabulary: 'metadata-r2', bridgeDigest: 'metadata-r2:{"declared":true}'});
  assert.deepEqual(secondView.vocabulary.VOCABULARY, ['metadata-r2'], 'namespace reexports follow the new policy leaf');
  assert.equal(firstView.renderReport(null).vocabulary, 'metadata', 'distinct content URLs do not reuse the old dependency cache');
  await checkManifest(paths, second);
  await checkFixtureReferences(paths, second);
});

test('only the Pages build uses sibling preview links, with a separate build identity', {timeout: 10000}, async () => {
  const paths = await fixture('pages-navigation');
  const unrelatedAttribute = `title='data-pages-href="./unrelated/index.html"'`;
  const publishedHref = 'https://example.test/wrist-replay/';
  const siblingHref = './wrist-replay/index.html';
  await writeFile(join(paths.sourceDir, 'index.html'), `${fixtures['index.html']}\n`
    + `<a ${unrelatedAttribute} href="${publishedHref}" data-pages-href="${siblingHref}">Replay</a>`);

  const standalone = await build(paths);
  const standaloneHtml = await readFile(join(paths.outputDir, 'index.html'), 'utf8');
  assert.ok(standaloneHtml.includes(`${unrelatedAttribute} href="${publishedHref}"`));

  const pages = await build({...paths, pages: true});
  const pagesHtml = await readFile(join(paths.outputDir, 'index.html'), 'utf8');
  assert.ok(pagesHtml.includes(`${unrelatedAttribute} href="${siblingHref}"`));
  assert.notEqual(pages.buildId, standalone.buildId);
  assert.equal((await build({...paths, pages: true})).buildId, pages.buildId);
  await checkFixtureReferences(paths, pages);
});

test('each selected input, including stable HTML, changes the whole-source identity', {timeout: 10000}, async () => {
  const paths = await fixture('each-input');
  const baseline = await build(paths);
  for (const source of SOURCE_FILES) {
    const path = GAME_SOURCES[source] ? join(paths.gameSourceDir, GAME_SOURCES[source]) : join(paths.sourceDir, source);
    const original = await readFile(path);
    await writeFile(path, Buffer.concat([original,Buffer.from('\n')]));
    const changed = await build(paths);
    assert.notEqual(changed.buildId, baseline.buildId, `${source} participates in identity`);
    for (const dependency of SOURCE_FILES.filter(file => file !== 'index.html')) assert.notEqual(outputFor(changed, dependency), outputFor(baseline, dependency));
    await writeFile(path, original);
  }
});

test('unselected flat files, directories, siblings and symlinks never enter output or identity', {timeout: 10000}, async () => {
  const paths = await fixture('selection');
  const first = await build(paths);
  const sentinel = join(paths.root, 'private-sentinel.txt');
  await writeFile(sentinel, 'private sentinel');
  for (const name of ['.env', '.hidden.json', 'raw.json', 'quarantine.json', 'protected.json', 'experiment.mjs', 'notes.txt', 'neurosurge-control-trace.mjs']) await writeFile(join(paths.sourceDir, name), 'NEVER COPY');
  for (const name of ['claude-returns', 'tests', 'raw', 'quarantine', 'protected', '.openai', 'custody', 'fixtures', 'artifacts']) {
    await mkdir(join(paths.sourceDir, name));
    await writeFile(join(paths.sourceDir, name, 'app.mjs'), 'NEVER COPY');
    await mkdir(join(paths.root, name));
    await writeFile(join(paths.root, name, 'app.mjs'), 'NEVER COPY');
  }
  await symlink(sentinel, join(paths.sourceDir, 'leak.json'));
  await symlink(join(paths.root, 'raw'), join(paths.sourceDir, 'linked-directory'));
  const second = await build(paths);
  assert.deepEqual(first, second, 'unreviewed inputs cannot affect a selected build');
  await checkManifest(paths, second);
  assert.equal(await readFile(sentinel, 'utf8'), 'private sentinel');
});

test('unsafe overlaps, symlink paths and selected symlink files fail without changing existing output', {timeout: 10000}, async () => {
  const paths = await fixture('unsafe-paths');
  await build(paths);
  const before = await readFile(join(paths.outputDir, 'build-manifest.json'));
  for (const outputDir of [paths.sourceDir, join(paths.sourceDir, 'nested'), paths.root]) await assert.rejects(build({...paths, outputDir}), /overlap/);
  const outside = join(paths.root, 'outside');
  await mkdir(outside);
  await writeFile(join(outside, 'sentinel'), 'keep');
  const outputLink = join(paths.root, 'output-link');
  await symlink(outside, outputLink);
  await assert.rejects(build({...paths, outputDir: outputLink}), /symlink/);
  await assert.rejects(build({...paths, outputDir: join(outputLink, 'new-dist')}), /symlink/);
  const sourceLink = join(paths.root, 'source-link');
  await symlink(paths.sourceDir, sourceLink);
  await assert.rejects(build({...paths, sourceDir: sourceLink}), /symlink/);
  await rm(join(paths.sourceDir, 'compat-policy.mjs'));
  await symlink(join(outside, 'sentinel'), join(paths.sourceDir, 'compat-policy.mjs'));
  await assert.rejects(build(paths), /regular file/);
  await rm(join(paths.sourceDir, 'compat-policy.mjs'));
  await writeFile(join(paths.sourceDir, 'compat-policy.mjs'), fixtures['compat-policy.mjs']);
  await rm(join(paths.sourceDir, 'vocabulary.mjs'));
  await assert.rejects(build(paths), {code: 'ENOENT'}, 'missing policy dependency cannot fall back to the former six-file build');
  assert.deepEqual(await readFile(join(paths.outputDir, 'build-manifest.json')), before);
  assert.deepEqual(await readdir(outside), ['sentinel']);
  assert.equal(await readFile(join(outside, 'sentinel'), 'utf8'), 'keep');
  assert.ok(!(await readdir(paths.root)).some(name => name.startsWith('.dist-')));
});

