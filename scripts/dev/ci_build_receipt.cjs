#!/usr/bin/env node
'use strict';

// Same-job evidence controller. The runner and checked-out code remain trusted;
// these unsigned receipts do not authenticate an arbitrary downloaded artifact.
const { isDeepStrictEqual } = require('node:util');
const { signals } = require('node:os').constants;
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const { spawnSync } = require('node:child_process');
const SHA = /^(?:[a-f0-9]{40}|[a-f0-9]{64})$/;
const DIGEST = /^[a-f0-9]{64}$/;
const UUID = /^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/;

class ReceiptFailure extends Error {
  constructor(code, processDetails = {}) {
    super(code);
    this.diagnostic = { code, ...processDetails };
  }
}

function requireCondition(condition, code) {
  if (!condition) throw new ReceiptFailure(code);
}

function parseObject(json, code) {
  let value;
  try {
    value = JSON.parse(json);
  } catch (error) {
    if (error instanceof SyntaxError) throw new ReceiptFailure(code);
    throw error;
  }
  requireCondition(value !== null && typeof value === 'object' && !Array.isArray(value), code);
  return value;
}

function identity(environment, checkoutSha) {
  requireCondition(SHA.test(checkoutSha), 'INVALID_CHECKOUT_SHA');
  if (environment.GITHUB_SHA !== undefined) requireCondition(checkoutSha === environment.GITHUB_SHA, 'CHECKOUT_SHA_MISMATCH');
  requireCondition(/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(environment.GITHUB_REPOSITORY), 'INVALID_REPOSITORY');
  for (const key of ['GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT']) requireCondition(/^[1-9][0-9]*$/.test(environment[key]), 'INVALID_RUN_IDENTITY');
  requireCondition(typeof environment.GITHUB_JOB === 'string' && /^[A-Za-z0-9_-]+$/.test(environment.GITHUB_JOB), 'INVALID_JOB');
  const prHeadSha = environment.PR_HEAD_SHA || null;
  requireCondition(prHeadSha === null || SHA.test(prHeadSha), 'INVALID_PR_HEAD_SHA');
  return { repository: environment.GITHUB_REPOSITORY, runId: environment.GITHUB_RUN_ID,
    runAttempt: environment.GITHUB_RUN_ATTEMPT, job: environment.GITHUB_JOB,
    checkoutSha, prHeadSha, checkoutPolicy: 'pull_request merge commit; main push commit' };
}

function verifyProducer(produced, checkoutSha, workDir) {
  requireCondition(produced && typeof produced === 'object', 'INVALID_PRODUCER_OUTPUT');
  requireCondition(produced.manifest === path.join(workDir, 'build-manifest.json'), 'UNEXPECTED_MANIFEST_LOCATION');
  requireCondition(produced.siteDir === path.join(workDir, 'site'), 'UNEXPECTED_SITE_LOCATION');
  requireCondition(produced.sourceCommit === checkoutSha, 'PRODUCER_SOURCE_MISMATCH');
  requireCondition(DIGEST.test(produced.manifestSha256) && UUID.test(produced.runId), 'INVALID_PRODUCER_IDENTITY');
  const stat = fs.lstatSync(produced.manifest);
  requireCondition(stat.isFile() && !stat.isSymbolicLink(), 'INVALID_MANIFEST_FILE');
  const bytes = fs.readFileSync(produced.manifest);
  const digest = crypto.createHash('sha256').update(bytes).digest('hex');
  requireCondition(digest === produced.manifestSha256, 'MANIFEST_DIGEST_MISMATCH');
  const manifest = parseObject(bytes, 'INVALID_MANIFEST_JSON');
  requireCondition(manifest.schemaVersion === 2, 'MANIFEST_SCHEMA_MISMATCH');
  requireCondition(manifest.sourceCommit === checkoutSha, 'MANIFEST_SOURCE_MISMATCH');
  requireCondition(SHA.test(manifest.sourceTree), 'INVALID_SOURCE_TREE');
  requireCondition(manifest.run?.id === produced.runId, 'MANIFEST_RUN_ID_MISMATCH');
  requireCondition(isDeepStrictEqual(Object.keys(manifest.run?.tools ?? {}).sort(), ['bundler', 'git', 'jekyll', 'node', 'ruby']), 'MISSING_BUILD_TOOLS');
  for (const version of Object.values(manifest.run.tools)) requireCondition(typeof version === 'string' && /^\d+\.\d+\.\d+[a-zA-Z0-9.-]{0,40}$/.test(version), 'INVALID_BUILD_TOOL_VERSION');
  requireCondition(manifest.build?.exitCode === 0, 'MISSING_SUCCESSFUL_BUILD');
  requireCondition(isDeepStrictEqual(manifest.build?.command, ['bundle', '_2.5.22_', 'exec', 'jekyll', 'build', '--destination', '<site>', '--disable-disk-cache']), 'UNEXPECTED_BUILD_COMMAND');
  requireCondition(typeof manifest.generatedAt === 'string' && Number.isFinite(Date.parse(manifest.generatedAt)), 'INVALID_BUILD_TIMESTAMP');
  for (const table of [manifest.inputs, manifest.artifacts]) {
    requireCondition(Array.isArray(table) && table.length, 'MISSING_FILE_TABLES');
    for (const row of table) requireCondition(typeof row?.path === 'string' && row.path && DIGEST.test(row.sha256), 'INVALID_FILE_TABLE');
  }
  return { bytes, buildRunId: produced.runId, manifestSha256: digest };
}

function verifyBrowser(result, receipt) {
  requireCondition(SHA.test(receipt.checkoutSha) && DIGEST.test(receipt.manifestSha256) && UUID.test(receipt.buildRunId), 'INCOMPLETE_RECEIPT_IDENTITY');
  requireCondition(result.status === 'pass', 'BROWSER_STATUS_FAILED');
  requireCondition(result.provenance?.state === 'verified-local-manifest', 'BROWSER_PROVENANCE_UNVERIFIED');
  requireCondition(result.provenance.sourceCommit === receipt.checkoutSha, 'BROWSER_SOURCE_MISMATCH');
  requireCondition(result.provenance.manifestSha256 === receipt.manifestSha256, 'BROWSER_MANIFEST_MISMATCH');
  requireCondition(result.provenance.run?.id === receipt.buildRunId, 'BROWSER_RUN_ID_MISMATCH');
}

function command(executable, args, cwd, timeout = 12 * 60 * 1000) {
  const result = spawnSync(executable, args, { cwd, encoding: 'utf8', timeout, maxBuffer: 4 * 1024 * 1024 });
  // Only the OS outcome is retained. Child output and exception messages can contain secrets.
  const signal = Object.hasOwn(signals, result.signal) ? result.signal : null;
  if (result.error) {
    const code = result.error.code === 'ETIMEDOUT' ? 'CHILD_TIMEOUT'
      : result.error.code === 'ENOBUFS' ? 'CHILD_OUTPUT_LIMIT' : 'CHILD_EXECUTION_ERROR';
    throw new ReceiptFailure(code, signal ? { signal } : {});
  }
  if (signal) throw new ReceiptFailure('CHILD_SIGNAL', { signal });
  if (Number.isInteger(result.status) && result.status !== 0) {
    throw new ReceiptFailure('CHILD_EXIT_NONZERO', { exitCode: result.status });
  }
  requireCondition(result.status === 0, 'CHILD_EXECUTION_ERROR');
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
    const produced = parseObject(execute(process.execPath, [path.join(repoDir, 'scripts/dev/build_provenance.cjs'),
      '--repo-dir', repoDir, '--commit', checkoutSha, '--work-dir', workDir], repoDir), 'INVALID_PRODUCER_JSON');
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
    const resultPath = path.join(evidenceDir, 'browser-result.json');
    requireCondition(fs.existsSync(resultPath), 'BROWSER_RESULT_MISSING');
    verifyBrowser(parseObject(fs.readFileSync(resultPath), 'INVALID_BROWSER_RESULT_JSON'), receipt);
    receipt.status = 'pass';
    receipt.stage = 'complete';
  } catch (error) {
    // Fixed diagnostics avoid leaking child output, source text, or environment.
    receipt.failure = `Verification failed at ${receipt.stage}`;
    receipt.diagnostic = error instanceof ReceiptFailure ? error.diagnostic : { code: 'UNEXPECTED_CONTROLLER_ERROR' };
  } finally {
    write('receipt.json', receipt);
    if (environment.GITHUB_STEP_SUMMARY) fs.appendFileSync(environment.GITHUB_STEP_SUMMARY,
      '### Ads browser provenance\n\n```json\n' + JSON.stringify(receipt, null, 2) + '\n```\n');
  }
  return { receipt, evidenceDir };
}

module.exports = { identity, verifyProducer, verifyBrowser, command, run };
if (require.main === module) {
  const [repoDir, postPath, categoryPath] = process.argv.slice(2);
  run({ repoDir, postPath, categoryPath }).then(({ receipt }) => {
    console.log(JSON.stringify(receipt));
    if (receipt.status !== 'pass') process.exitCode = 1;
  }).catch(() => { console.error('CI receipt initialization failed'); process.exitCode = 1; });
}
