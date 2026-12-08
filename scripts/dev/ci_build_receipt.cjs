#!/usr/bin/env node
'use strict';

// Same-job evidence controller. The runner and checked-out code remain trusted;
// these unsigned receipts do not authenticate an arbitrary downloaded artifact.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const { spawnSync } = require('node:child_process');
const SHA = /^(?:[a-f0-9]{40}|[a-f0-9]{64})$/;
const DIGEST = /^[a-f0-9]{64}$/;
const UUID = /^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/;

function identity(environment, checkoutSha) {
  assert(SHA.test(checkoutSha), 'Invalid checkout SHA');
  if (environment.GITHUB_SHA !== undefined) assert.equal(checkoutSha, environment.GITHUB_SHA, 'Checkout differs from event SHA');
  assert(/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(environment.GITHUB_REPOSITORY), 'Invalid repository');
  for (const key of ['GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT']) assert(/^[1-9][0-9]*$/.test(environment[key]), 'Invalid run identity');
  assert(typeof environment.GITHUB_JOB === 'string' && /^[A-Za-z0-9_-]+$/.test(environment.GITHUB_JOB), 'Invalid job');
  const prHeadSha = environment.PR_HEAD_SHA || null;
  assert(prHeadSha === null || SHA.test(prHeadSha), 'Invalid PR head SHA');
  return { repository: environment.GITHUB_REPOSITORY, runId: environment.GITHUB_RUN_ID,
    runAttempt: environment.GITHUB_RUN_ATTEMPT, job: environment.GITHUB_JOB,
    checkoutSha, prHeadSha, checkoutPolicy: 'pull_request merge commit; main push commit' };
}

function verifyProducer(produced, checkoutSha, workDir) {
  assert(produced && typeof produced === 'object', 'Invalid producer output');
  assert.equal(produced.manifest, path.join(workDir, 'build-manifest.json'), 'Unexpected manifest location');
  assert.equal(produced.siteDir, path.join(workDir, 'site'), 'Unexpected site location');
  assert.equal(produced.sourceCommit, checkoutSha, 'Producer source mismatch');
  assert(DIGEST.test(produced.manifestSha256) && UUID.test(produced.runId), 'Invalid producer identity');
  const stat = fs.lstatSync(produced.manifest);
  assert(stat.isFile() && !stat.isSymbolicLink(), 'Invalid manifest file');
  const bytes = fs.readFileSync(produced.manifest);
  const digest = crypto.createHash('sha256').update(bytes).digest('hex');
  assert.equal(digest, produced.manifestSha256, 'Producer manifest digest mismatch');
  const manifest = JSON.parse(bytes);
  assert.equal(manifest.schemaVersion, 2, 'CI requires schema 2');
  assert.equal(manifest.sourceCommit, checkoutSha, 'Manifest source mismatch');
  assert(SHA.test(manifest.sourceTree), 'Invalid source tree');
  assert.equal(manifest.run?.id, produced.runId, 'Manifest run UUID mismatch');
  assert.deepEqual(Object.keys(manifest.run.tools ?? {}).sort(), ['bundler', 'git', 'jekyll', 'node', 'ruby'], 'Missing build tools');
  for (const version of Object.values(manifest.run.tools)) assert(typeof version === 'string' && /^\d+\.\d+\.\d+[a-zA-Z0-9.-]{0,40}$/.test(version), 'Invalid build tool');
  assert.equal(manifest.build?.exitCode, 0, 'Missing successful build');
  assert.deepEqual(manifest.build.command, ['bundle', '_2.5.22_', 'exec', 'jekyll', 'build', '--destination', '<site>', '--disable-disk-cache'], 'Unexpected build command');
  assert(typeof manifest.generatedAt === 'string' && Number.isFinite(Date.parse(manifest.generatedAt)), 'Missing build timestamp');
  for (const table of [manifest.inputs, manifest.artifacts]) {
    assert(Array.isArray(table) && table.length, 'Missing file tables');
    for (const row of table) assert(typeof row.path === 'string' && row.path && DIGEST.test(row.sha256), 'Invalid file table');
  }
  return { bytes, buildRunId: produced.runId, manifestSha256: digest };
}

function verifyBrowser(result, receipt) {
  assert(SHA.test(receipt.checkoutSha) && DIGEST.test(receipt.manifestSha256) && UUID.test(receipt.buildRunId), 'Incomplete receipt identity');
  assert.equal(result.status, 'pass', 'Browser failed');
  assert.equal(result.provenance?.state, 'verified-local-manifest', 'Browser provenance unverified');
  assert.equal(result.provenance.sourceCommit, receipt.checkoutSha, 'Browser source mismatch');
  assert.equal(result.provenance.manifestSha256, receipt.manifestSha256, 'Browser manifest mismatch');
  assert.equal(result.provenance.run?.id, receipt.buildRunId, 'Browser run UUID mismatch');
}

function command(executable, args, cwd) {
  const result = spawnSync(executable, args, { cwd, encoding: 'utf8', timeout: 12 * 60 * 1000, maxBuffer: 4 * 1024 * 1024 });
  // Do not copy process stderr/environment into artifacts or the job log.
  assert(!result.error && result.status === 0, 'Child command failed');
  return result.stdout.trim();
}

async function run(options, dependencies = {}) {
  const environment = options.environment || process.env;
  const execute = dependencies.command || command;
  const repoDir = path.resolve(options.repoDir);
  const tempDir = fs.realpathSync(environment.RUNNER_TEMP);
  const root = fs.mkdtempSync(path.join(tempDir, 'ads-provenance-'));
  const evidenceDir = path.join(root, 'evidence');
  fs.mkdirSync(evidenceDir);
  const write = (name, document) => fs.writeFileSync(path.join(evidenceDir, name), JSON.stringify(document, null, 2) + '\n');
  // Set this before any fallible controller operation so always() can retain failure evidence.
  if (environment.GITHUB_OUTPUT) fs.appendFileSync(environment.GITHUB_OUTPUT, `evidence-dir=${evidenceDir}\n`);
  let receipt = { schemaVersion: 1, status: 'fail', stage: 'checkout' };
  try {
    const checkoutSha = execute('git', ['rev-parse', '--verify', 'HEAD^{commit}'], repoDir);
    receipt = { ...receipt, ...identity(environment, checkoutSha), stage: 'producer' };
    write('receipt.json', receipt);
    const workDir = path.join(root, 'build'); // producer itself creates this fresh directory
    const produced = JSON.parse(execute(process.execPath, [path.join(repoDir, 'scripts/dev/build_provenance.cjs'),
      '--repo-dir', repoDir, '--commit', checkoutSha, '--work-dir', workDir], repoDir));
    receipt.stage = 'manifest';
    const verified = verifyProducer(produced, checkoutSha, workDir);
    receipt = { ...receipt, buildRunId: verified.buildRunId, manifestSha256: verified.manifestSha256, stage: 'browser' };
    fs.writeFileSync(path.join(evidenceDir, 'build-manifest.json'), verified.bytes, { flag: 'wx' });
    write('receipt.json', receipt); // expected identity frozen before invoking the browser
    const browserDir = path.join(root, 'browser');
    try {
      execute(process.execPath, [path.join(repoDir, 'scripts/dev/verify_ads_browser.cjs'),
        '--site-dir', produced.siteDir, '--post-path', options.postPath,
        '--category-path', options.categoryPath, '--output-dir', browserDir,
        '--playwright-module', path.join(repoDir, 'node_modules/playwright/index.js'),
        '--manifest', produced.manifest, '--expected-commit', receipt.checkoutSha,
        '--expected-manifest-sha256', receipt.manifestSha256], repoDir);
    } finally {
      const resultFile = path.join(browserDir, 'browser-result.json');
      if (fs.existsSync(resultFile)) fs.copyFileSync(resultFile, path.join(evidenceDir, 'browser-result.json'));
    }
    verifyBrowser(JSON.parse(fs.readFileSync(path.join(evidenceDir, 'browser-result.json'))), receipt);
    receipt.status = 'pass';
    receipt.stage = 'complete';
  } catch {
    // Fixed diagnostics avoid leaking child output, source text, or environment.
    receipt.failure = `Verification failed at ${receipt.stage}`;
  } finally {
    write('receipt.json', receipt);
    if (environment.GITHUB_STEP_SUMMARY) fs.appendFileSync(environment.GITHUB_STEP_SUMMARY,
      '### Ads browser provenance\n\n```json\n' + JSON.stringify(receipt, null, 2) + '\n```\n');
  }
  return { receipt, evidenceDir };
}

module.exports = { identity, verifyProducer, verifyBrowser, run };
if (require.main === module) {
  const [repoDir, postPath, categoryPath] = process.argv.slice(2);
  run({ repoDir, postPath, categoryPath }).then(({ receipt }) => {
    console.log(JSON.stringify(receipt));
    if (receipt.status !== 'pass') process.exitCode = 1;
  }).catch(() => { console.error('CI receipt initialization failed'); process.exitCode = 1; });
}
