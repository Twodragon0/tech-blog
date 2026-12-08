#!/usr/bin/env node
'use strict';

// Local build provenance, trusted through a separately transported manifest hash.
// This is not a signed attestation and does not authenticate its producer.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const fsp = require('node:fs/promises');
const path = require('node:path');
const crypto = require('node:crypto');
const { spawn, spawnSync } = require('node:child_process');
const OBJECT_ID = /^(?:[a-f0-9]{40}|[a-f0-9]{64})$/;
const SHA256 = /^[a-f0-9]{64}$/;

async function hashFile(file) {
  const digest = crypto.createHash('sha256');
  for await (const chunk of fs.createReadStream(file)) digest.update(chunk);
  return digest.digest('hex');
}

function relativePath(value, allowDot = false) {
  assert(typeof value === 'string' && value && !value.includes('\\') && !value.includes('\0'), 'Unsafe relative path');
  assert(!path.posix.isAbsolute(value) && value.split('/').every(part => part && part !== '.' && part !== '..' && (allowDot || !part.startsWith('.') || (part === '.well-known' && (value === '.well-known' || value === '.well-known/security.txt')))), 'Unsafe relative path');
}

async function fileTable(root, allowDot = false) {
  assert((await fsp.lstat(root)).isDirectory() && !(await fsp.lstat(root)).isSymbolicLink(), 'Directory must not be a symlink');
  const table = [];
  async function visit(directory, prefix) {
    for (const entry of await fsp.readdir(directory, { withFileTypes: true })) {
      const relative = prefix + entry.name;
      relativePath(relative, allowDot);
      const file = path.join(directory, entry.name);
      const stat = await fsp.lstat(file);
      assert(!stat.isSymbolicLink(), 'Unexpected symlink');
      if (stat.isDirectory()) await visit(file, relative + '/');
      else {
        assert(stat.isFile(), 'Expected regular file');
        table.push({ path: relative, sha256: await hashFile(file) });
      }
    }
  }
  await visit(root, '');
  return table.sort((a, b) => a.path < b.path ? -1 : a.path > b.path ? 1 : 0);
}

function validateTable(table, allowDot) {
  assert(Array.isArray(table) && table.length > 0, 'Invalid file table');
  let previous;
  for (const row of table) {
    assert(row && typeof row === 'object', 'Invalid file row');
    relativePath(row.path, allowDot);
    assert(SHA256.test(row.sha256), 'Invalid file digest');
    assert(previous === undefined || previous < row.path, 'File table must be unique and sorted');
    previous = row.path;
  }
}

function validateVerificationOptions(options) {
  const selected = ['manifest', 'expectedCommit', 'expectedManifestSha256'].filter(key => options[key] !== undefined);
  assert(selected.length === 0 || selected.length === 3, 'Verified mode requires manifest, expected-commit and expected-manifest-sha256');
  if (!selected.length) return false;
  assert(OBJECT_ID.test(options.expectedCommit), 'Expected full commit object ID');
  assert(SHA256.test(options.expectedManifestSha256), 'Expected manifest SHA256');
  assert(!options.head || options.head === options.expectedCommit, 'Head label conflicts with expected commit');
  const site = path.resolve(options.siteDir);
  const output = options.outputDir && path.resolve(options.outputDir);
  assert(!output || (output !== site && !output.startsWith(site + path.sep)), 'Verified output directory must be outside site');
  return true;
}

async function verifyManifestArtifacts(options) {
  assert(validateVerificationOptions(options), 'Verified mode required');
  const stat = await fsp.lstat(options.manifest);
  assert(stat.isFile() && !stat.isSymbolicLink(), 'Manifest must be a regular file, not symlink');
  const bytes = await fsp.readFile(options.manifest);
  const manifestSha256 = crypto.createHash('sha256').update(bytes).digest('hex');
  assert.equal(manifestSha256, options.expectedManifestSha256, 'Manifest digest mismatch');
  const manifest = JSON.parse(bytes.toString('utf8'));
  assert([1, 2].includes(manifest.schemaVersion), 'Invalid manifest schema');
  if (manifest.schemaVersion === 2) validateRunMetadata(manifest.run);
  assert(OBJECT_ID.test(manifest.sourceCommit) && OBJECT_ID.test(manifest.sourceTree), 'Invalid source identity');
  assert.equal(manifest.sourceCommit, options.expectedCommit, 'Source commit mismatch');
  assert(manifest.build && manifest.build.exitCode === 0 && Array.isArray(manifest.build.command), 'Invalid successful build record');
  assert.deepEqual(manifest.build.command, buildCommand('<site>'), 'Unexpected build command');
  assert(typeof manifest.generatedAt === 'string' && Number.isFinite(Date.parse(manifest.generatedAt)), 'Invalid generatedAt');
  validateTable(manifest.inputs, true);
  validateTable(manifest.artifacts, false);
  assert.deepEqual(await fileTable(options.siteDir), manifest.artifacts, 'Artifact file set or digest mismatch');
  return { verification: { state: 'verified-local-manifest', sourceCommit: manifest.sourceCommit, sourceTree: manifest.sourceTree, manifestSha256, ...(manifest.schemaVersion === 2 && { run: manifest.run }) }, artifacts: manifest.artifacts };
}

async function verifyManifest(options) {
  return (await verifyManifestArtifacts(options)).verification;
}

function git(repoDir, args) {
  const result = spawnSync('git', ['-C', repoDir, ...args], { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
  assert(!result.error && result.status === 0, 'Git command failed');
  return args.includes('-rz') ? result.stdout : result.stdout.trim();
}

function buildEnvironment(environment = process.env) {
  const safe = {};
  for (const name of ['PATH', 'HOME', 'RBENV_ROOT', 'RBENV_VERSION', 'GEM_HOME', 'GEM_PATH', 'BUNDLE_PATH', 'BUNDLE_APP_CONFIG', 'LANG', 'LC_ALL']) {
    if (environment[name]) safe[name] = environment[name];
  }
  return { ...safe, JEKYLL_ENV: 'production', BUNDLE_FROZEN: 'true' };
}
const buildCommand = siteDir => ['bundle', '_2.5.22_', 'exec', 'jekyll', 'build', '--destination', siteDir, '--disable-disk-cache'];
function validateRunMetadata(run) {
  assert(typeof run?.id === 'string' && /^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/.test(run.id), 'Invalid build run ID');
  assert.deepEqual(Object.keys(run).sort(), ['id', 'tools'], 'Invalid build run fields');
  assert.deepEqual(Object.keys(run.tools ?? {}).sort(), ['bundler', 'git', 'jekyll', 'node', 'ruby'], 'Invalid build tool set');
  for (const version of Object.values(run.tools)) {
    assert(typeof version === 'string' && /^\d+\.\d+\.\d+[a-zA-Z0-9.-]{0,40}$/.test(version), 'Invalid tool version');
  }
}

function buildToolVersions({ sourceDir, env }) {
  const ruby = spawnSync('bundle', ['_2.5.22_', 'exec', 'ruby', '-rjson', '-rjekyll', '-e',
    'puts JSON.generate(ruby: RUBY_VERSION, bundler: Bundler::VERSION, jekyll: Jekyll::VERSION)'],
  { cwd: sourceDir, env, encoding: 'utf8', timeout: 30000, maxBuffer: 64 * 1024 });
  assert(!ruby.error && ruby.status === 0, 'Build tool version probe failed');
  return {
    ...JSON.parse(ruby.stdout),
    node: process.versions.node,
    git: git(sourceDir, ['--version']).match(/^git version (\d+\.\d+\.\d+[a-zA-Z0-9.-]*)/)?.[1],
  };
}

async function fixedBuild({ sourceDir, siteDir, env }) {
  const [command, ...args] = buildCommand(siteDir);
  // Do not echo build output, which can include plugin or credential diagnostics.
  return new Promise((resolve, reject) => {
    const child = spawn(command, args, { cwd: sourceDir, env, stdio: 'ignore' });
    child.once('error', reject);
    child.once('close', code => resolve(code));
  });
}

async function produce(options, dependencies = {}) {
  assert(OBJECT_ID.test(options.commit), 'Expected full commit object ID');
  const repoDir = path.resolve(options.repoDir);
  const workDir = path.resolve(options.workDir);
  const sourceCommit = git(repoDir, ['rev-parse', '--verify', options.commit + '^{commit}']);
  assert.equal(sourceCommit, options.commit, 'Git commit mismatch');
  const sourceTree = git(repoDir, ['rev-parse', options.commit + '^{tree}']);
  try { await fsp.mkdir(workDir); } catch (error) {
    if (error.code === 'EEXIST') throw new Error('Work directory must be fresh');
    throw error;
  }
  // Validate archive entries using NUL-separated Git names before extraction.
  const listing = git(repoDir, ['ls-tree', '-rz', options.commit]);
  for (const entry of listing.split('\0').filter(Boolean)) {
    const tab = entry.indexOf('\t');
    assert(tab !== -1, 'Invalid Git tree entry');
    const metadata = entry.slice(0, tab);
    relativePath(entry.slice(tab + 1), true);
    assert(metadata.startsWith('100644 ') || metadata.startsWith('100755 '), 'Git tree contains symlink or non-file');
  }
  const archive = path.join(workDir, 'source.tar');
  git(repoDir, ['archive', '--format=tar', '--output=' + archive, options.commit]);
  const sourceDir = path.join(workDir, 'source');
  const siteDir = path.join(workDir, 'site');
  await fsp.mkdir(sourceDir);
  const extracted = spawnSync('tar', ['-xf', archive, '-C', sourceDir], { stdio: 'ignore' });
  assert(!extracted.error && extracted.status === 0, 'Archive extraction failed');
  await fsp.unlink(archive);
  const inputs = await fileTable(sourceDir, true);
  validateTable(inputs, true);
  const context = { sourceDir, siteDir, env: { ...buildEnvironment(), BUNDLE_GEMFILE: path.join(sourceDir, 'Gemfile') } };
  const run = { id: crypto.randomUUID(), tools: (dependencies.toolVersions || buildToolVersions)(context) };
  validateRunMetadata(run);
  const exitCode = await (dependencies.build || fixedBuild)(context);
  assert.equal(exitCode, 0, 'Build failed');
  assert.deepEqual(await fileTable(sourceDir, true), inputs, 'Source inputs changed during build');
  const artifacts = await fileTable(siteDir);
  validateTable(artifacts, false);
  const manifest = path.join(workDir, 'build-manifest.json');
  await fsp.writeFile(manifest, JSON.stringify({ schemaVersion: 2, sourceCommit, sourceTree, run, build: { command: buildCommand('<site>'), exitCode }, inputs, artifacts, generatedAt: new Date().toISOString() }, null, 2) + '\n', { flag: 'wx' });
  return { manifest, manifestSha256: await hashFile(manifest), siteDir, sourceCommit, runId: run.id };
}

function parseArgs(argv) {
  const names = { 'repo-dir': 'repoDir', commit: 'commit', 'work-dir': 'workDir' };
  const options = {};
  for (let i = 0; i < argv.length; i += 2) {
    const raw = argv[i]?.slice(2);
    assert(argv[i]?.startsWith('--') && Object.hasOwn(names, raw), 'Unknown producer option');
    assert(!Object.hasOwn(options, names[raw]) && argv[i + 1] && !argv[i + 1].startsWith('--'), 'Missing or duplicate producer option');
    options[names[raw]] = argv[i + 1];
  }
  for (const name of Object.values(names)) assert(options[name], 'Missing producer option: ' + name);
  return options;
}
module.exports = { hashFile, fileTable, validateVerificationOptions, verifyManifest, verifyManifestArtifacts, buildEnvironment, produce, parseArgs };
if (require.main === module) produce(parseArgs(process.argv.slice(2))).then(result => console.log(JSON.stringify(result))).catch(() => {
  console.error('Build provenance failed; no verified manifest produced. Check local commit, fresh work directory and fixed build prerequisites.');
  process.exitCode = 1;
});
