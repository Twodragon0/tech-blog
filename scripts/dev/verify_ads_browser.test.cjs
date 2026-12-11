'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const http = require('node:http');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const { test } = require('node:test');
const vm = require('node:vm');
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

function request(origin, url, method = 'GET') {
  return new Promise((resolve, reject) => {
    http.get(new URL(origin), { path: url, method }, response => {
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

test('verified CLI requires complete trust inputs and rejects head conflicts', () => {
  for (const flags of [['--manifest', '/tmp/m'], ['--expected-commit', 'a'.repeat(40)], ['--expected-manifest-sha256', 'b'.repeat(64)]]) {
    assert.throws(() => harness.parseArgs([...args, ...flags]), /Verified mode requires/);
  }
  const verified = ['--manifest', '/tmp/m', '--expected-commit', 'a'.repeat(40), '--expected-manifest-sha256', 'b'.repeat(64)];
  assert.equal(harness.parseArgs([...args, ...verified]).expectedCommit, 'a'.repeat(40));
  assert.throws(() => harness.parseArgs([...args, ...verified, '--head', 'old']), /conflicts/);
});

test('invalid provenance fails before browser startup without label fallback', async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'ads-provenance-'));
  let launched = false;
  try {
    const out = await harness.run({ siteDir: path.join(root, 'site'), outputDir: root, manifest: path.join(root, 'missing'), expectedCommit: 'a'.repeat(40), expectedManifestSha256: 'b'.repeat(64), head: 'a'.repeat(40) }, {
      chromium: { launch: async () => { launched = true; } },
    });
    assert.equal(launched, false);
    assert.equal(out.status, 'fail');
    assert.deepEqual(out.provenance, { state: 'unverified' });
  } finally { await fs.rm(root, { recursive: true, force: true }); }
});

test('browser-time mutation is rejected by final provenance recheck', async () => {
  const provenance = require('./build_provenance.cjs');
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'ads-mutation-'));
  const siteDir = path.join(root, 'site');
  const manifest = path.join(root, 'manifest.json');
  await fs.mkdir(siteDir);
  await fs.writeFile(path.join(siteDir, 'index.html'), 'original');
  const commit = 'a'.repeat(40);
  await fs.writeFile(manifest, JSON.stringify({ schemaVersion: 1, sourceCommit: commit, sourceTree: 'b'.repeat(40), generatedAt: new Date().toISOString(), build: { exitCode: 0, command: ['bundle', '_2.5.22_', 'exec', 'jekyll', 'build', '--destination', '<site>', '--disable-disk-cache'] }, inputs: [{ path: '_config.yml', sha256: 'c'.repeat(64) }], artifacts: await provenance.fileTable(siteDir) }));
  try {
    const options = { siteDir, outputDir: path.join(root, 'result'), manifest, expectedCommit: commit, expectedManifestSha256: await provenance.hashFile(manifest) };
    let launched = false;
    const mislabeled = await harness.run({ ...options, expectedCommit: 'd'.repeat(40), head: 'd'.repeat(40) }, { chromium: { launch: async () => { launched = true; } } });
    assert.equal(launched, false);
    assert.equal(mislabeled.status, 'fail');
    assert.equal(mislabeled.provenance.state, 'unverified');
    assert.match(mislabeled.error, /commit mismatch/);
    const valid = await harness.run(options, { chromium: { launch: async () => { throw new Error('synthetic launch failure'); } } });
    assert.equal(valid.provenance.state, 'verified-local-manifest');
    assert.equal(valid.provenance.sourceCommit, commit);
    const out = await harness.run(options, {
      chromium: { launch: async () => {
        await fs.writeFile(path.join(siteDir, 'index.html'), 'mutated');
        throw new Error('synthetic browser failure');
      } },
    });
    assert.equal(out.status, 'fail');
    assert.match(out.error, /Artifact/);
    assert.deepEqual(out.provenance, { state: 'unverified' });
  } finally { await fs.rm(root, { recursive: true, force: true }); }
});


function headerLocator(opacities = ['1'], visible = true) {
  let element = null;
  for (const opacity of [...opacities].reverse()) element = { opacity, parentElement: element };
  return {
    isVisible: async () => visible,
    evaluate: async callback => vm.runInNewContext(`(${callback.toString()})(element)`, {
      element, getComputedStyle: node => ({ opacity: node.opacity }),
    }),
  };
}

// Exercise the production run/checkPage path without Playwright or a DOM package.
function headerBrowser(headers = {}) {
  return {
    version: () => 'header-contract-mock',
    close: async () => {},
    newContext: async () => {
      let routeHandler;
      let responseHandler;
      let post;
      const page = {
        setDefaultTimeout() {},
        on: (event, callback) => { if (event === 'response') responseHandler = callback; },
        addInitScript: async () => {},
        goto: async url => {
          post = new URL(url).pathname.startsWith('/posts/');
          for (const css of ['main.css', ...(post ? ['post-page.css'] : [])]) {
            responseHandler({ url: () => new URL('/assets/css/' + css, url).href, status: () => 200 });
          }
          if (post) await routeHandler({
            request: () => ({ url: () => 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js' }),
            fulfill: async () => {},
          });
          return { status: () => 200 };
        },
        waitForFunction: async () => {},
        waitForTimeout: async () => {},
        locator: selector => {
          if (selector === '.site-header' || selector === '.post-header') return headers[selector] || headerLocator();
          if (selector === 'body') return { evaluate: async () => '1' };
          assert.equal(selector, 'ins.adsbygoogle');
          return {
            count: async () => post ? 2 : 0,
            evaluateAll: async () => Array(2).fill({ display: 'none', failed: 'true' }),
          };
        },
        evaluate: async callback => callback.toString().includes('successPushes')
          ? { successPushes: 2, duplicatePushes: 0, states: Array(2).fill({ display: 'block', initialized: '1', failed: false }) }
          : 2,
        screenshot: async () => {},
      };
      return { newPage: async () => page, route: async (pattern, callback) => { routeHandler = callback; }, close: async () => {} };
    },
  };
}

for (const selector of ['.site-header', '.post-header']) {
  for (const [name, opacities, visible] of [
    ['zero opacity', ['0'], true],
    ['partial opacity', ['0.5'], true],
    ['transparent ancestor', ['1', '0'], true],
    ['partial ancestor', ['1', '0.5'], true],
    ['invisible layout', ['1'], false],
  ]) {
    test(`${selector} rejects ${name} in the production page check`, async () => {
      const root = await fs.mkdtemp(path.join(os.tmpdir(), 'ads-header-'));
      try {
        const out = await harness.run({ siteDir: root, outputDir: root, postPath: '/posts/test/', categoryPath: '/category/test/' }, {
          chromium: { launch: async () => headerBrowser({ [selector]: headerLocator(opacities, visible) }) },
        });
        assert.equal(out.status, 'fail');
        assert.match(out.error, visible ? /header is not fully opaque/ : /header hidden/);
        const row = out.results.at(-1);
        const prefix = selector === '.site-header' ? 'header' : 'postHeader';
        assert.equal(row[prefix + 'Visible'], visible);
        assert.equal(row[prefix + 'Opacity'], visible ? opacities.reduce((product, opacity) => product * Number(opacity), 1) : null);
      } finally { await fs.rm(root, { recursive: true, force: true }); }
    });
  }
}

test('fully opaque headers pass both production page checks and record effective opacity', async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'ads-header-'));
  try {
    const out = await harness.run({ siteDir: root, outputDir: root, postPath: '/posts/test/', categoryPath: '/category/test/' }, {
      chromium: { launch: async () => headerBrowser({ '.site-header': headerLocator(['1', '1', '1']), '.post-header': headerLocator(['1', '1']) }) },
    });
    assert.equal(out.status, 'pass', out.error);
    assert.equal(out.results.length, 4);
    for (const row of out.results) {
      assert.equal(row.headerVisible, true);
      assert.equal(row.headerOpacity, 1);
      if (row.type === 'post') {
        assert.equal(row.postHeaderVisible, true);
        assert.equal(row.postHeaderOpacity, 1);
      }
    }
  } finally { await fs.rm(root, { recursive: true, force: true }); }
});

async function responseFixture(root) {
  const provenance = require('./build_provenance.cjs');
  const siteDir = path.join(root, 'site');
  await fs.mkdir(path.join(siteDir, 'assets/css'), { recursive: true });
  await fs.mkdir(path.join(siteDir, 'category/test'), { recursive: true });
  await fs.writeFile(path.join(siteDir, 'index.html'), 'root page');
  await fs.writeFile(path.join(siteDir, 'category/test/index.html'), 'category page');
  await fs.writeFile(path.join(siteDir, 'assets/css/main.css'), 'body { color: black; }');
  const manifest = path.join(root, 'manifest.json');
  const expectedCommit = 'a'.repeat(40);
  await fs.writeFile(manifest, JSON.stringify({ schemaVersion: 1, sourceCommit: expectedCommit, sourceTree: 'b'.repeat(40), generatedAt: new Date().toISOString(), build: { exitCode: 0, command: ['bundle', '_2.5.22_', 'exec', 'jekyll', 'build', '--destination', '<site>', '--disable-disk-cache'] }, inputs: [{ path: '_config.yml', sha256: 'c'.repeat(64) }], artifacts: await provenance.fileTable(siteDir) }));
  return { siteDir, manifest, expectedCommit, expectedManifestSha256: await provenance.hashFile(manifest), outputDir: path.join(root, 'result'), postPath: '/posts/test/', categoryPath: '/category/test/' };
}

test('verified responses use authenticated canonical digests for normal files and aliases', async () => {
  const provenance = require('./build_provenance.cjs');
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'ads-response-'));
  let local;
  try {
    const options = await responseFixture(root);
    const verified = await provenance.verifyManifestArtifacts(options);
    assert.deepEqual(verified.verification, await provenance.verifyManifest(options));
    local = await harness.startServer(options.siteDir, verified.artifacts);
    for (const url of ['/', '/index.html']) assert.deepEqual(await request(local.origin, url), { status: 200, body: 'root page' });
    for (const url of ['/category/test', '/category/test/', '/category/test/index.html']) assert.deepEqual(await request(local.origin, url), { status: 200, body: 'category page' });
    assert.deepEqual(await request(local.origin, '/assets/css/main.css'), { status: 200, body: 'body { color: black; }' });
    assert.deepEqual(await request(local.origin, '/assets/css/main.css', 'HEAD'), { status: 200, body: '' });
    assert.equal((await request(local.origin, '/missing')).status, 404);
    local.assertIntegrity();
    const out = await harness.run(options, { chromium: { launch: async () => headerBrowser() } });
    assert.equal(out.status, 'pass', out.error);
    assert.equal(out.provenance.state, 'verified-local-manifest');
  } finally {
    if (local) await harness.closeServer(local.server);
    await fs.rm(root, { recursive: true, force: true });
  }
});

for (const failure of ['changed bytes', 'missing mapped file']) {
  test(`verified browser run retains ${failure} failure after CSS restoration`, async () => {
    const provenance = require('./build_provenance.cjs');
    const root = await fs.mkdtemp(path.join(os.tmpdir(), 'ads-response-'));
    try {
      const options = await responseFixture(root);
      const css = path.join(options.siteDir, 'assets/css/main.css');
      const original = await fs.readFile(css);
      let origin;
      const out = await harness.run(options, {
        serverStarted: value => { origin = value; },
        chromium: { launch: async () => {
          if (failure === 'changed bytes') await fs.writeFile(css, 'body { color: red; }');
          else await fs.unlink(css);
          const rejected = await request(origin, '/assets/css/main.css');
          assert.equal(rejected.status, failure === 'changed bytes' ? 403 : 404);
          assert.equal(rejected.body, '');
          assert.deepEqual(await request(origin, '/assets/css/main.css', 'HEAD'), { status: rejected.status, body: '' });
          await fs.writeFile(css, original);
          assert.deepEqual(await request(origin, '/assets/css/main.css'), { status: 200, body: original.toString() });
          // The synthetic browser deliberately ignores the failed CSS response.
          return headerBrowser();
        } },
      });
      assert.equal(out.results.length, 4, 'All page checks complete despite the ignored HTTP error');
      assert.equal(out.status, 'fail');
      assert.match(out.error, /Response integrity failure.*assets\/css\/main.css/);
      assert.match(out.error, failure === 'changed bytes' ? /digest mismatch/ : /ENOENT/);
      assert.equal(out.provenance.state, 'verified-local-manifest', 'Restored final artifacts pass postflight');
      assert.deepEqual(out.provenance, await provenance.verifyManifest(options));
      assert.deepEqual(JSON.parse(await fs.readFile(path.join(options.outputDir, 'browser-result.json'), 'utf8')), out);
    } finally { await fs.rm(root, { recursive: true, force: true }); }
  });
}
