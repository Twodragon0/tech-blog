'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const http = require('node:http');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const { test } = require('node:test');
const harness = require('./verify_ads_browser.cjs');

const args = ['--site-dir', '.', '--post-path', '/posts/test/', '--category-path', '/category/test/', '--output-dir', '/tmp/ads-test'];

test('CLI rejects missing, duplicate, unknown and unsafe arguments', () => {
  for (const input of [[], [...args, '--wat', 'x'], ...['constructor', 'toString', '__proto__'].map(name => [...args, '--' + name, 'x']), [...args, '--post-path', '/x'], args.map(x => x === '/posts/test/' ? 'https://remote.test/' : x), args.map(x => x === '/posts/test/' ? '/%2e%2e/secret' : x)]) {
    assert.throws(() => harness.parseArgs(input));
  }
  const child = spawnSync(process.execPath, [__dirname + '/verify_ads_browser.cjs', '--unknown'], { encoding: 'utf8' });
  assert.equal(child.status, 1);
  assert.match(child.stderr, /Unknown option/);
  assert.equal(harness.parseArgs(args).postPath, '/posts/test/');
});

test('assertions reject vacuous slots and incomplete recovery', () => {
  assert.throws(() => harness.assertCollapsed([], 2), /slot count/);
  assert.throws(() => harness.assertCollapsed([{ display: 'none', failed: 'true' }], 2), /slot count/);
  harness.assertCollapsed(Array(2).fill({ display: 'none', failed: 'true' }), 2);
  assert.throws(() => harness.assertRecovery({ successPushes: 0, duplicatePushes: 0, states: [] }, 2));
  harness.assertRecovery({ successPushes: 2, duplicatePushes: 0, states: Array(2).fill({ display: 'block', initialized: '1', failed: false }) }, 2);
});

test('routing permits only exact origin and exact SDK endpoint', () => {
  const origin = 'http://127.0.0.1:1234';
  assert.equal(harness.requestKind(origin + '/assets/main.js', origin), 'local');
  for (const url of [origin + '.evil.test/x', 'http://127.0.0.1:12345/x', 'https://other.test/?pagead2.googlesyndication.com/pagead/js/adsbygoogle.js', 'https://pagead2.googlesyndication.com.evil.test/pagead/js/adsbygoogle.js', 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js/other']) {
    assert.equal(harness.requestKind(url, origin), 'blocked');
  }
  assert.equal(harness.requestKind('https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=test', origin), 'sdk');
});

function request(origin, url) {
  return new Promise((resolve, reject) => {
    http.get(new URL(origin), { path: url }, response => {
      let body = '';
      response.on('data', data => { body += data; });
      response.on('end', () => resolve({ status: response.statusCode, body }));
    }).on('error', reject);
  });
}

test('server confines files, rejects traversal, hidden and symlink escapes', async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'ads-server-'));
  const site = path.join(root, 'site');
  await fs.mkdir(site);
  await fs.writeFile(path.join(site, 'index.html'), 'local');
  await fs.writeFile(path.join(site, '.secret'), 'hidden');
  await fs.writeFile(path.join(root, 'secret'), 'outside');
  await fs.symlink(path.join(root, 'secret'), path.join(site, 'escape'));
  await fs.symlink(root, path.join(site, 'escape-dir'));
  const { server, origin } = await harness.startServer(site);
  try {
    assert.deepEqual(await request(origin, '/'), { status: 200, body: 'local' });
    for (const url of ['/../secret', '/%2e%2e/secret', '/%252e%252e/secret', '/.secret', '/escape', '/escape-dir/secret', '/%ZZ', '//other.test/secret', '/a%5c..%5csecret']) {
      assert.notEqual((await request(origin, url)).status, 200, url);
    }
    assert.equal((await request(origin, '/missing')).status, 404);
  } finally {
    await harness.closeServer(server);
    await fs.rm(root, { recursive: true, force: true });
  }
});

test('launch failure closes server and writes failure evidence', async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'ads-launch-'));
  let address;
  try {
    const out = await harness.run({ siteDir: root, outputDir: root, postPath: '/p/', categoryPath: '/c/' }, {
      chromium: { launch: async () => { throw new Error('synthetic launch failure'); } },
      serverStarted: origin => { address = origin; },
    });
    assert.equal(out.status, 'fail');
    assert.match(out.error, /synthetic launch failure/);
    assert.equal(JSON.parse(await fs.readFile(path.join(root, 'browser-result.json'), 'utf8')).status, 'fail');
    await assert.rejects(request(address, '/'), /ECONNREFUSED/);
  } finally {
    await fs.rm(root, { recursive: true, force: true });
  }
});


test('page failure closes its context, browser and server', async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'ads-page-'));
  let address;
  let contextClosed = false;
  let browserClosed = false;
  const context = {
    newPage: async () => { throw new Error('synthetic page failure'); },
    close: async () => { contextClosed = true; },
  };
  try {
    const out = await harness.run({ siteDir: root, outputDir: root }, {
      chromium: { launch: async () => ({
        version: () => 'fake',
        newContext: async () => context,
        close: async () => { browserClosed = true; },
      }) },
      serverStarted: origin => { address = origin; },
    });
    assert.match(out.error, /synthetic page failure/);
    assert.equal(contextClosed, true);
    assert.equal(browserClosed, true);
    await assert.rejects(request(address, '/'), /ECONNREFUSED/);
  } finally {
    await fs.rm(root, { recursive: true, force: true });
  }
});


test('server serves only its startup file index, including assets and index aliases', async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'ads-index-'));
  for (const directory of ['assets/css', 'category/security', 'posts/test', '.hidden']) {
    await fs.mkdir(path.join(root, directory), { recursive: true });
  }
  for (const [file, body] of Object.entries({
    'assets/css/main.css': 'body{}',
    'category/security/index.html': 'category',
    'posts/test/index.html': 'post',
    '.hidden/file': 'hidden',
  })) await fs.writeFile(path.join(root, file), body);
  await fs.symlink(path.join(root, 'posts/test/index.html'), path.join(root, 'internal-link'));
  const { server, origin } = await harness.startServer(root);
  try {
    for (const [url, body] of Object.entries({
      '/assets/css/main.css': 'body{}',
      '/category/security/': 'category',
      '/category/security': 'category',
      '/posts/test/index.html': 'post',
      '/posts/test/': 'post',
    })) assert.deepEqual(await request(origin, url), { status: 200, body });
    await fs.writeFile(path.join(root, 'after-start.html'), 'not indexed');
    for (const url of ['/after-start.html', '/internal-link', '/.hidden/file', '/unknown']) {
      assert.notEqual((await request(origin, url)).status, 200, url);
    }
  } finally {
    await harness.closeServer(server);
    await fs.rm(root, { recursive: true, force: true });
  }
});
