'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const crypto = require('node:crypto');
const { identity, verifyProducer, verifyBrowser, command, run } = require('./ci_build_receipt.cjs');
const sha = 'a'.repeat(40);
const uuid = '12345678-1234-1234-1234-123456789abc';
const environment = { GITHUB_REPOSITORY: 'owner/repo', GITHUB_RUN_ID: '123', GITHUB_RUN_ATTEMPT: '2', GITHUB_JOB: 'verify', PR_HEAD_SHA: 'b'.repeat(40) };
function fixture(t) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'receipt-test-'));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  return root;
}
function producer(workDir, changes = {}) {
  fs.mkdirSync(workDir, { recursive: true });
  const document = { schemaVersion: 2, sourceCommit: sha, sourceTree: 'c'.repeat(40),
    run: { id: uuid, tools: { node: '22.1.0', git: '2.1.0', ruby: '3.3.10', bundler: '2.5.22', jekyll: '4.4.1' } },
    build: { command: ['bundle', '_2.5.22_', 'exec', 'jekyll', 'build', '--destination', '<site>', '--disable-disk-cache'], exitCode: 0 },
    generatedAt: '2026-12-08T10:00:00Z', inputs: [{ path: 'input', sha256: 'a'.repeat(64) }], artifacts: [{ path: 'index.html', sha256: 'b'.repeat(64) }], ...changes };
  const manifest = path.join(workDir, 'build-manifest.json');
  fs.writeFileSync(manifest, JSON.stringify(document));
  return { manifest, manifestSha256: crypto.createHash('sha256').update(fs.readFileSync(manifest)).digest('hex'), siteDir: path.join(workDir, 'site'), sourceCommit: sha, runId: uuid };
}
function browser(receipt) {
  return { status: 'pass', provenance: { state: 'verified-local-manifest', sourceCommit: receipt.checkoutSha,
    manifestSha256: receipt.manifestSha256, run: { id: receipt.buildRunId } } };
}
test('run identity preserves attempt, merge checkout and PR head separately', () => {
  const value = identity(environment, sha);
  assert.equal(value.checkoutSha, sha);
  assert.equal(value.prHeadSha, environment.PR_HEAD_SHA);
  assert.equal(value.runAttempt, '2');
  assert.notDeepEqual(value, identity({ ...environment, GITHUB_RUN_ATTEMPT: '3' }, sha));
  assert.throws(() => identity({ ...environment, GITHUB_SHA: 'c'.repeat(40) }, sha));
  for (const key of ['GITHUB_REPOSITORY', 'GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT', 'GITHUB_JOB']) {
    assert.throws(() => identity({ ...environment, [key]: undefined }, sha));
  }
});
test('producer independent byte hash, schema, source and UUID fail closed', t => {
  const work = fixture(t);
  const good = producer(work);
  assert.equal(verifyProducer(good, sha, work).buildRunId, uuid);
  for (const changes of [{ manifestSha256: 'd'.repeat(64) }, { sourceCommit: 'd'.repeat(40) }, { runId: 'ffffffff-1234-1234-1234-123456789abc' }, { runId: 'invalid' }, { manifest: '/outside/manifest.json' }]) {
    assert.throws(() => verifyProducer({ ...good, ...changes }, sha, work));
  }
  for (const changes of [{ schemaVersion: 1 }, { sourceCommit: 'e'.repeat(40) }, { run: {} }, { artifacts: [] }, { build: { exitCode: 1 } }]) {
    assert.throws(() => verifyProducer(producer(work, changes), sha, work));
  }
});
test('browser rejects failure and substituted previous-run identities', () => {
  const receipt = { checkoutSha: sha, buildRunId: uuid, manifestSha256: 'f'.repeat(64) };
  verifyBrowser(browser(receipt), receipt);
  for (const changes of [{ checkoutSha: 'b'.repeat(40) }, { buildRunId: 'different' }, { manifestSha256: 'e'.repeat(64) }]) {
    assert.throws(() => verifyBrowser(browser({ ...receipt, ...changes }), receipt));
  }
  assert.throws(() => verifyBrowser({ ...browser(receipt), status: 'fail' }, receipt));
  assert.throws(() => verifyBrowser({ status: 'pass', provenance: { state: 'unverified' } }, receipt));
  assert.throws(() => verifyBrowser({ status: 'pass', provenance: { state: 'verified-local-manifest', run: {} } }, {}));
});
test('controller builds once, freezes expected digest, and saves only three evidence files', async t => {
  const root = fixture(t);
  const calls = [];
  const result = await run({ repoDir: root, postPath: '/post/', categoryPath: '/category/', environment: { ...environment, RUNNER_TEMP: root } }, {
    command(executable, args) {
      calls.push(args);
      if (executable === 'git') return sha;
      if (args[0].endsWith('build_provenance.cjs')) return JSON.stringify(producer(args[args.indexOf('--work-dir') + 1]));
      const output = args[args.indexOf('--output-dir') + 1];
      fs.mkdirSync(output);
      fs.writeFileSync(path.join(output, 'browser-result.json'), JSON.stringify(browser({ checkoutSha: sha, buildRunId: uuid,
        manifestSha256: args[args.indexOf('--expected-manifest-sha256') + 1] })));
      return '{}';
    },
  });
  assert.equal(result.receipt.status, 'pass');
  assert.equal(calls.filter(args => args[0].endsWith('build_provenance.cjs')).length, 1);
  assert.deepEqual(fs.readdirSync(result.evidenceDir).sort(), ['browser-result.json', 'build-manifest.json', 'receipt.json']);
});
test('failed browser retains receipt, manifest and browser failure diagnostics', async t => {
  const root = fixture(t);
  const result = await run({ repoDir: root, postPath: '/post/', categoryPath: '/category/', environment: { ...environment, RUNNER_TEMP: root } }, {
    command(executable, args) {
      if (executable === 'git') return sha;
      if (args[0].endsWith('build_provenance.cjs')) return JSON.stringify(producer(args[args.indexOf('--work-dir') + 1]));
      const output = args[args.indexOf('--output-dir') + 1];
      fs.mkdirSync(output);
      fs.writeFileSync(path.join(output, 'browser-result.json'), JSON.stringify({ status: 'fail', error: 'synthetic failure' }));
      throw new Error('sensitive child output');
    },
  });
  assert.equal(result.receipt.status, 'fail');
  assert.equal(result.receipt.failure, 'Verification failed at browser');
  assert(!JSON.stringify(result.receipt).includes('sensitive'));
  assert.equal(JSON.parse(fs.readFileSync(path.join(result.evidenceDir, 'browser-result.json'))).status, 'fail');
});
test('producer failure preserves fixed failure stage without child diagnostics', async t => {
  const root = fixture(t);
  const result = await run({ repoDir: root, environment: { ...environment, RUNNER_TEMP: root } }, {
    command(executable) {
      if (executable === 'git') return sha;
      throw new Error('private child diagnostics');
    },
  });
  assert.equal(result.receipt.status, 'fail');
  assert.equal(result.receipt.failure, 'Verification failed at producer');
  assert.deepEqual(result.receipt.diagnostic, { code: 'UNEXPECTED_CONTROLLER_ERROR' });
  assert.doesNotMatch(JSON.stringify(result.receipt), /private child diagnostics/);
  assert.deepEqual(fs.readdirSync(result.evidenceDir), ['receipt.json']);
});
test('workflow pins established actions, runtime, build controller and exact artifact allowlist', () => {
  const workflow = fs.readFileSync(path.join(__dirname, '../../.github/workflows/ads-browser-provenance.yml'), 'utf8');
  const uses = [...workflow.matchAll(/uses: (\S+)/g)].map(match => match[1]);
  assert.deepEqual(uses, [
    'actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1',
    'actions/setup-node@949feb2413d6458794dcd2491c4babbbce0c15c1',
    'ruby/setup-ruby@145243922b4465b78e04dd66294782c7de45901f',
    'actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9',
  ]);
  assert.match(workflow, /node-version: '22'/);
  assert.match(workflow, /ruby-version: '3\.3\.10'/);
  assert.match(workflow, /persist-credentials: false/);
  assert.match(workflow, /npx --no-install playwright install --with-deps chromium/);
  assert.equal((workflow.match(/node scripts\/dev\/ci_build_receipt.cjs/g) || []).length, 1);
  const upload = workflow.slice(workflow.indexOf('name: Preserve only provenance evidence'));
  assert.deepEqual([...upload.matchAll(/evidence-dir }}\/([^\s]+)/g)].map(match => match[1]), ['receipt.json', 'build-manifest.json', 'browser-result.json']);
  assert(!/pull_request_target|secrets\.|schedule:|contents: write/.test(workflow));
});

test('PR and main push share filters for isolated config, footer and ad optimizer edits', () => {
  const workflow = fs.readFileSync(path.join(__dirname, '../../.github/workflows/ads-browser-provenance.yml'), 'utf8');
  const triggers = workflow.match(/^on:\n  pull_request:\n    paths: &(\S+)\n((?:      - .+\n)+)  push:\n    branches: \[main\]\n    paths: \*(\S+)$/m);
  assert(triggers, 'PR and main push must use the same path filters');
  assert.equal(triggers[1], triggers[3]);
  const paths = [...triggers[2].matchAll(/^      - '([^']+)'$/gm)].map(match => match[1]);
  for (const file of ['_config.yml', '_includes/footer.html', 'assets/js/ad-optimizer.js']) {
    assert(paths.includes(file), `Missing trigger for ${file}`);
  }
});

test('receipt and job summary distinguish digest mismatch from source mismatch', async t => {
  const root = fixture(t);
  for (const code of ['MANIFEST_DIGEST_MISMATCH', 'MANIFEST_SOURCE_MISMATCH']) {
    const summary = path.join(root, code + '.md');
    const result = await run({ repoDir: root, environment: { ...environment, RUNNER_TEMP: root, GITHUB_STEP_SUMMARY: summary } }, {
      command(executable, args) {
        if (executable === 'git') return sha;
        const workDir = args[args.indexOf('--work-dir') + 1];
        const output = code === 'MANIFEST_DIGEST_MISMATCH'
          ? { ...producer(workDir), manifestSha256: 'c'.repeat(64) }
          : producer(workDir, { sourceCommit: 'private-source-canary' });
        return JSON.stringify(output);
      },
    });
    assert.equal(result.receipt.stage, 'manifest');
    assert.deepEqual(result.receipt.diagnostic, { code });
    for (const file of [summary, path.join(result.evidenceDir, 'receipt.json')]) {
      const evidence = fs.readFileSync(file, 'utf8');
      assert(evidence.includes(code));
      assert.doesNotMatch(evidence, /private-source-canary/);
    }
  }
});

test('receipt records process exit, signal and timeout without child output', async t => {
  const root = fixture(t);
  const scenarios = [
    {
      script: 'console.log("child-stdout-canary"); console.error("child-stderr-canary"); process.exit(7)',
      expected: { code: 'CHILD_EXIT_NONZERO', exitCode: 7 },
    },
    {
      script: 'process.kill(process.pid, "SIGTERM")',
      expected: { code: 'CHILD_SIGNAL', signal: 'SIGTERM' },
    },
    {
      script: 'setInterval(() => {}, 1000)',
      timeout: 500,
      expected: { code: 'CHILD_TIMEOUT', signal: 'SIGTERM' },
    },
  ];
  for (const { script, timeout, expected } of scenarios) {
    const summary = path.join(root, expected.code + '.md');
    const result = await run({ repoDir: root, environment: { ...environment, RUNNER_TEMP: root, GITHUB_STEP_SUMMARY: summary } }, {
      command(executable) {
        if (executable === 'git') return sha;
        return command(process.execPath, ['-e', script], root, timeout);
      },
    });
    assert.equal(result.receipt.stage, 'producer');
    assert.deepEqual(result.receipt.diagnostic, expected);
    for (const file of [summary, path.join(result.evidenceDir, 'receipt.json')]) {
      const evidence = fs.readFileSync(file, 'utf8');
      assert(evidence.includes(expected.code));
      assert.doesNotMatch(evidence, /child-(stdout|stderr)-canary/);
    }
  }
});
