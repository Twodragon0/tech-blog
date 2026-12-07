'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const os = require('node:os');
const { execFileSync } = require('node:child_process');
const { test } = require('node:test');
const provenance = require('./build_provenance.cjs');
const git = (repo, ...args) => execFileSync('git', ['-C', repo, ...args], { encoding: 'utf8' }).trim();
const tools = { node: '22.1.0', git: '2.48.0', ruby: '3.3.10', bundler: '2.5.22', jekyll: '4.4.1' };
const produce = (options, dependencies) => provenance.produce(options, { toolVersions: () => tools, ...dependencies });
async function fixture(t) {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'build-provenance-'));
  t.after(() => fs.rm(root, { recursive: true, force: true }));
  const repoDir = path.join(root, 'repo');
  await fs.mkdir(repoDir);
  git(repoDir, 'init', '-q');
  for (const name of ['Gemfile.lock', 'package-lock.json', '_config.yml', '.config']) await fs.writeFile(path.join(repoDir, name), 'original');
  git(repoDir, 'add', '.');
  git(repoDir, '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid', 'commit', '-qm', 'fixture');
  const commit = git(repoDir, 'rev-parse', 'HEAD');
  return { root, repoDir, commit, workDir: path.join(root, 'work') };
}
async function build({ siteDir, sourceDir, env }) {
  assert.equal(env.BUNDLE_GEMFILE, path.join(sourceDir, 'Gemfile'));
  assert.equal(env.BUNDLE_FROZEN, 'true');
  assert.equal(env.JEKYLL_ENV, 'production');
  await fs.mkdir(siteDir);
  for (const file of ['index.html', 'main.css', 'app.js']) await fs.writeFile(path.join(siteDir, file), file);
  return 0;
}
async function produced(t) {
  const fixtureOptions = await fixture(t);
  const result = await produce(fixtureOptions, { build });
  return { ...fixtureOptions, ...result, expectedCommit: fixtureOptions.commit, expectedManifestSha256: result.manifestSha256 };
}

test('producer creates a commit-bound manifest and consumer verifies exact output', async t => {
  const options = await produced(t);
  const verified = await provenance.verifyManifest(options);
  assert.equal(verified.state, 'verified-local-manifest');
  assert.equal(verified.sourceCommit, options.commit);
  const manifest = JSON.parse(await fs.readFile(options.manifest, 'utf8'));
  assert.deepEqual(manifest.inputs.map(x => x.path), ['.config', 'Gemfile.lock', '_config.yml', 'package-lock.json']);
  assert.equal(manifest.build.exitCode, 0);
  assert(!JSON.stringify(manifest).includes('process.env'));
  await assert.rejects(provenance.verifyManifest({ ...options, expectedCommit: 'f'.repeat(40) }), /commit/);
});

for (const file of ['index.html', 'main.css', 'app.js']) test(`${file} mutation fails`, async t => {
  const options = await produced(t);
  await fs.appendFile(path.join(options.siteDir, file), 'tamper');
  await assert.rejects(provenance.verifyManifest(options), /Artifact/);
});
for (const action of ['missing', 'extra', 'symlink', 'dot']) test(`${action} artifact fails`, async t => {
  const options = await produced(t);
  if (action === 'missing') await fs.unlink(path.join(options.siteDir, 'app.js'));
  if (action === 'extra') await fs.writeFile(path.join(options.siteDir, 'extra'), 'extra');
  if (action === 'symlink') await fs.symlink(options.manifest, path.join(options.siteDir, 'link'));
  if (action === 'dot') await fs.writeFile(path.join(options.siteDir, '.hidden'), 'hidden');
  await assert.rejects(provenance.verifyManifest(options));
});
for (const action of ['tamper', 'invalid', 'missing', 'symlink', 'traversal', 'schema']) test(`${action} manifest fails`, async t => {
  const options = await produced(t);
  if (action === 'missing') await fs.unlink(options.manifest);
  else if (action === 'symlink') {
    await fs.rename(options.manifest, options.manifest + '.original');
    await fs.symlink(options.manifest + '.original', options.manifest);
  } else {
    const manifest = JSON.parse(await fs.readFile(options.manifest, 'utf8'));
    if (action === 'traversal') manifest.artifacts[0].path = '../escape';
    if (action === 'schema') manifest.schemaVersion = 99;
    await fs.writeFile(options.manifest, action === 'invalid' ? '{' : JSON.stringify(manifest) + ' ');
    if (action !== 'tamper') options.expectedManifestSha256 = await provenance.hashFile(options.manifest);
  }
  await assert.rejects(provenance.verifyManifest(options));
});

test('producer rejects existing directory, wrong commit, source mutation and failed build', async t => {
  const options = await fixture(t);
  await fs.mkdir(options.workDir);
  await assert.rejects(produce(options, { build }), /fresh/);
  await fs.rmdir(options.workDir);
  await assert.rejects(produce({ ...options, commit: 'f'.repeat(40) }, { build }), /Git/);
  for (const kind of ['changed', 'added', 'failed']) {
    const workDir = path.join(options.root, kind);
    await assert.rejects(produce({ ...options, workDir }, { build: async context => {
      if (kind === 'failed') return 1;
      await build(context);
      await fs.writeFile(path.join(context.sourceDir, kind === 'added' ? 'added' : '_config.yml'), 'changed');
      return 0;
    } }), kind === 'failed' ? /Build failed/ : /Source inputs changed/);
    await assert.rejects(fs.access(path.join(workDir, 'build-manifest.json')));
  }
});

test('producer rejects archived symlinks before builder and strips credential environment', async t => {
  const options = await fixture(t);
  const environment = provenance.buildEnvironment({ PATH: '/bin', HOME: '/tmp', RBENV_ROOT: '/rbenv', AWS_SECRET_ACCESS_KEY: 'private', BUNDLE_GEMS__EXAMPLE__COM: 'credential', NODE_OPTIONS: 'unsafe' });
  assert.equal(environment.JEKYLL_ENV, 'production');
  assert.equal(environment.BUNDLE_FROZEN, 'true');
  assert(!JSON.stringify(environment).includes('private'));
  assert(!JSON.stringify(environment).includes('credential'));
  assert.equal(environment.NODE_OPTIONS, undefined);
  await fs.symlink('Gemfile.lock', path.join(options.repoDir, 'link'));
  git(options.repoDir, 'add', 'link');
  git(options.repoDir, '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid', 'commit', '-qm', 'link');
  let started = false;
  await assert.rejects(produce({ ...options, commit: git(options.repoDir, 'rev-parse', 'HEAD') }, { build: async () => { started = true; } }), /symlink/);
  assert.equal(started, false);
});

test('legitimate public well-known artifacts are included while secret dot paths fail', async t => {
  const options = await fixture(t);
  const result = await produce(options, { build: async context => {
    await build(context);
    await fs.mkdir(path.join(context.siteDir, '.well-known'));
    await fs.writeFile(path.join(context.siteDir, '.well-known/security.txt'), 'public security contact');
    return 0;
  } });
  const verification = { ...result, expectedCommit: options.commit, expectedManifestSha256: result.manifestSha256 };
  assert.equal((await provenance.verifyManifest(verification)).state, 'verified-local-manifest');
  await fs.writeFile(path.join(result.siteDir, '.env'), 'secret');
  await assert.rejects(provenance.verifyManifest(verification), /Unsafe relative path/);
  await fs.unlink(path.join(result.siteDir, '.env'));
  await fs.writeFile(path.join(result.siteDir, '.well-known/private.txt'), 'not allowed');
  await assert.rejects(provenance.verifyManifest(verification), /Unsafe relative path/);
});


test('run metadata survives verification, distinguishes builds and supports schema 1', async t => {
  const options = await produced(t);
  const verified = await provenance.verifyManifest(options);
  assert.equal(verified.run.id, options.runId);
  assert.deepEqual(verified.run.tools, tools);
  const second = await produce({ ...options, workDir: path.join(options.root, 'second') }, { build });
  assert.notEqual(second.runId, options.runId);
  const manifest = JSON.parse(await fs.readFile(options.manifest, 'utf8'));
  manifest.run.tools.ruby = 'unexpected output';
  await fs.writeFile(options.manifest, JSON.stringify(manifest));
  await assert.rejects(provenance.verifyManifest({ ...options, expectedManifestSha256: await provenance.hashFile(options.manifest) }), /Invalid tool version/);
  manifest.schemaVersion = 1;
  delete manifest.run;
  await fs.writeFile(options.manifest, JSON.stringify(manifest));
  assert.equal((await provenance.verifyManifest({ ...options, expectedManifestSha256: await provenance.hashFile(options.manifest) })).run, undefined);
});
