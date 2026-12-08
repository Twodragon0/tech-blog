'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const workflow = fs.readFileSync(path.join(__dirname, '../../.github/workflows/vitest.yml'), 'utf8');
const suites = ['verify_ads_browser.test.cjs', 'build_provenance.test.cjs', 'ci_ads_wiring.test.cjs'];
function gate() {
  const match = workflow.match(/      - name: Run local browser contract suites\n        run: \|\n([\s\S]*?)(?=\n      - name:|$)/);
  assert(match, 'Missing contract-suite CI step');
  return match[1].split('\n').map(line => line.replace(/^          /, '')).join('\n');
}
function checkFilters(text) {
  const lines = text.split('\n');
  for (const trigger of ['pull_request', 'push']) {
    const start = lines.indexOf('  ' + trigger + ':');
    assert(start >= 0, 'Missing trigger: ' + trigger);
    const block = [];
    for (let i = start + 1; i < lines.length; i++) {
      if (/^  [a-z_-]+:|^[^\s#]/.test(lines[i])) break;
      block.push(lines[i]);
    }
    for (const name of ['verify_ads_browser.cjs', 'verify_ads_browser.test.cjs', 'build_provenance.cjs', 'build_provenance.test.cjs', 'ci_ads_wiring.test.cjs']) {
      assert(block.join('\n').includes('"scripts/dev/' + name + '"'), 'Missing ' + trigger + ' filter: ' + name);
    }
  }
}
test('PR and main path filters include every contract source/test', () => {
  checkFilters(workflow);
  assert(workflow.includes('node-version: "22"'));
});
test('duplicate push path cannot hide a missing PR path', () => {
  const entry = '      - "scripts/dev/verify_ads_browser.cjs"\n';
  const marker = '      - "tests/js/**"\n';
  const first = workflow.indexOf(entry);
  // Preserve the global count while moving the PR entry into the push block.
  const missing = workflow.slice(0, first) + workflow.slice(first + entry.length);
  const pushStart = missing.indexOf(marker, missing.indexOf('  push:'));
  const misplaced = missing.slice(0, pushStart) + entry + missing.slice(pushStart);
  assert.equal(misplaced.split(entry).length, workflow.split(entry).length);
  assert.throws(() => checkFilters(misplaced), /Missing pull_request filter/);
});
test('each Node suite has an explicit nonempty failure gate', () => {
  const script = gate();
  for (const suite of suites) assert(script.includes('scripts/dev/' + suite));
  assert(script.includes('--test-reporter=tap'));
  assert(script.includes('pipefail'));
});
for (const [mode, succeeds] of [['pass', true], ['zero', false], ['malformed', false], ['runner-failure', false], ['second-empty', false]]) {
  test('actual workflow shell handles ' + mode, () => {
    const root = fs.mkdtempSync(path.join(os.tmpdir(), 'ads-ci-contract-'));
    try {
      const shim = '#!/bin/sh\ncase "$MODE" in\nzero) printf "# tests 0\\n";;\nmalformed) printf "# tests unknown\\n";;\nrunner-failure) printf "# tests 1\\n"; exit 7;;\nsecond-empty) case "$*" in *build_provenance*) printf "# tests 0\\n";; *) printf "# tests 1\\n";; esac;;\n*) printf "# tests 1\\n";;\nesac\n';
      fs.writeFileSync(path.join(root, 'node'), shim, { mode: 0o700 });
      const result = spawnSync('bash', ['-c', gate()], { encoding: 'utf8', env: { ...process.env, PATH: root + path.delimiter + process.env.PATH, RUNNER_TEMP: root, MODE: mode } });
      assert.equal(result.status === 0, succeeds, result.stderr + result.stdout);
    } finally { fs.rmSync(root, { recursive: true, force: true }); }
  });
}
