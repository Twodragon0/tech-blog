#!/usr/bin/env node
'use strict';

// Exercise the built site's actual scripts and styles without external network.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const crypto = require('node:crypto');
const http = require('node:http');
const path = require('node:path');
const provenance = require('./build_provenance.cjs');

function localPath(value) {
  assert(value.startsWith('/') && !value.startsWith('//'), 'Expected a local absolute URL path');
  const decoded = decodeURIComponent(value);
  assert(!/[\\?#\0%]/.test(decoded) && !decoded.split('/').some(p => p.startsWith('.')), 'Unsafe local path');
  return value;
}

function parseArgs(argv) {
  const names = { 'site-dir': 'siteDir', 'post-path': 'postPath', 'category-path': 'categoryPath', 'output-dir': 'outputDir', 'playwright-module': 'playwrightModule', 'chrome-executable': 'chromeExecutable', head: 'head', manifest: 'manifest', 'expected-commit': 'expectedCommit', 'expected-manifest-sha256': 'expectedManifestSha256' };
  const options = {};
  for (let i = 0; i < argv.length; i += 2) {
    const rawName = argv[i]?.slice(2);
    assert(argv[i]?.startsWith('--') && Object.hasOwn(names, rawName), `Unknown option: ${argv[i]}`);
    const name = names[rawName];
    assert(!Object.hasOwn(options, name), `Duplicate option: ${argv[i]}`);
    assert(argv[i + 1] && !argv[i + 1].startsWith('--'), `Missing value: ${argv[i]}`);
    options[name] = argv[i + 1];
  }
  for (const name of ['siteDir', 'postPath', 'categoryPath', 'outputDir']) assert(options[name], `Missing required option: ${name}`);
  localPath(options.postPath);
  localPath(options.categoryPath);
  options.siteDir = path.resolve(options.siteDir);
  options.outputDir = path.resolve(options.outputDir);
  provenance.validateVerificationOptions(options);
  return options;
}

function requestKind(value, origin) {
  if (!URL.canParse(value)) return 'blocked';
  const url = new URL(value);
  if (url.origin === origin) return 'local';
  if (url.protocol === 'https:' && url.host === 'pagead2.googlesyndication.com' && url.pathname === '/pagead/js/adsbygoogle.js' && !url.username && !url.password) return 'sdk';
  return 'blocked';
}

async function startServer(siteDir, verifiedArtifacts) {
  const root = fs.realpathSync(siteDir);
  assert(fs.statSync(root).isDirectory(), 'Site directory required');
  // Build trusted filesystem paths before accepting any request. Requests only
  // select existing entries; their URL text never becomes a filesystem path.
  const files = new Map();
  const expected = verifiedArtifacts && new Map(verifiedArtifacts.map(row => [row.path, row.sha256]));
  const integrityFailures = new Map();
  function assertIntegrity() {
    assert.equal(integrityFailures.size, 0, 'Response integrity failure: ' + [...integrityFailures.values()].join('; '));
  }
  function indexDirectory(directory, urlPrefix) {
    for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
      if (entry.name.startsWith('.') || entry.isSymbolicLink()) continue;
      const file = path.join(directory, entry.name);
      const url = urlPrefix + entry.name;
      if (entry.isDirectory()) indexDirectory(file, url + '/');
      else if (entry.isFile()) {
        const indexed = { file, canonical: path.relative(root, file).split(path.sep).join('/') };
        files.set(url, indexed);
        if (entry.name === 'index.html') {
          files.set(urlPrefix, indexed);
          if (urlPrefix !== '/') files.set(urlPrefix.slice(0, -1), indexed);
        }
      }
    }
  }
  indexDirectory(root, '/');
  const server = http.createServer((req, res) => {
    let indexed;
    try {
      if (req.method !== 'GET' && req.method !== 'HEAD') { res.writeHead(405).end(); return; }
      const pathname = localPath((req.url || '/').split('?')[0]);
      indexed = files.get(decodeURIComponent(pathname));
      if (!indexed) { res.writeHead(404).end(); return; }
      const { file, canonical } = indexed;
      const types = { '.css': 'text/css', '.js': 'application/javascript', '.html': 'text/html', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
      // Read before sending headers so filesystem failures remain HTTP errors.
      const body = fs.readFileSync(file);
      if (expected) {
        const digest = crypto.createHash('sha256').update(body).digest('hex');
        if (digest !== expected.get(canonical)) {
          integrityFailures.set(canonical, `${canonical}: digest mismatch`);
          res.writeHead(403).end();
          return;
        }
      }
      res.writeHead(200, { 'Content-Type': types[path.extname(file)] || 'application/octet-stream' });
      res.end(req.method === 'HEAD' ? undefined : body);
    } catch (error) {
      if (expected && indexed && !integrityFailures.has(indexed.canonical)) {
        integrityFailures.set(indexed.canonical, `${indexed.canonical}: ${error.code || 'read failure'}`);
      }
      res.writeHead(error.code === 'ENOENT' || error.code === 'ENOTDIR' ? 404 : 403).end();
    }
  });
  await new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(0, '127.0.0.1', () => { server.removeListener('error', reject); resolve(); });
  });
  return { server, origin: `http://127.0.0.1:${server.address().port}`, assertIntegrity };
}

async function closeServer(server) {
  await new Promise((resolve, reject) => {
    server.close(error => error ? reject(error) : resolve());
    server.closeAllConnections();
  });
}

function assertCollapsed(states, expected) {
  assert.equal(states.length, expected, 'Unexpected slot count');
  assert(states.every(x => x.display === 'none' && x.failed === 'true'), 'Slots must remain collapsed');
}

function assertRecovery(recovery, expected) {
  assert.equal(recovery.states.length, expected, 'Unexpected recovery slot count');
  assert.equal(recovery.successPushes, expected, 'Expected exactly one successful push per slot');
  assert.equal(recovery.duplicatePushes, 0, 'Duplicate SDK pushes');
  assert(recovery.states.every(x => !x.failed && x.initialized === '1' && x.display !== 'none'), 'Slot recovery failed');
}

async function assertHeaderVisible(locator, row, prefix, label) {
  row[prefix + 'Visible'] = await locator.isVisible();
  row[prefix + 'Opacity'] = row[prefix + 'Visible'] ? await locator.evaluate(element => {
    let opacity = 1;
    for (let node = element; node; node = node.parentElement) {
      opacity *= Number(getComputedStyle(node).opacity);
    }
    return opacity;
  }) : null;
  assert(row[prefix + 'Visible'], `${label} hidden`);
  assert.equal(row[prefix + 'Opacity'], 1, `${label} is not fully opaque`);
}

async function checkPage(browser, origin, options, width, type, out) {
  const context = await browser.newContext({ viewport: { width, height: 900 }, serviceWorkers: 'block' });
  try {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    let held;
    const css = [];
    page.on('response', response => {
      const url = new URL(response.url());
      if (url.origin === origin && url.pathname.endsWith('.css')) css.push({ path: url.pathname, status: response.status() });
    });
    await context.route('**/*', route => {
      const kind = requestKind(route.request().url(), origin);
      if (kind === 'local') return route.continue();
      if (kind === 'sdk' && !held) { held = route; return; }
      return route.abort();
    });
    await page.addInitScript(() => {
      const Native = window.IntersectionObserver;
      window.IntersectionObserver = class extends Native {
        constructor(callback, options) { super(callback, options); this.callback = callback; }
        observe(element) {
          if (element.matches('ins.adsbygoogle')) setTimeout(() => this.callback([{ isIntersecting: true, target: element }]), 100);
          else super.observe(element);
        }
      };
    });
    const response = await page.goto(origin + (type === 'post' ? options.postPath : options.categoryPath), { waitUntil: 'domcontentloaded' });
    assert.equal(response.status(), 200, 'Page must exist');
    await page.waitForFunction(() => document.body.classList.contains('loaded'));
    await page.waitForTimeout(600);
    const row = { width, type, css, slots: await page.locator('ins.adsbygoogle').count() };
    out.results.push(row);
    await assertHeaderVisible(page.locator('.site-header'), row, 'header', 'Site header');
    row.bodyOpacity = await page.locator('body').evaluate(el => getComputedStyle(el).opacity);
    assert.equal(row.bodyOpacity, '1', 'Body is not fully visible');
    assert.equal(row.slots, type === 'post' ? 2 : 0, 'Unexpected ad slot count');
    if (type === 'post') {
      await assertHeaderVisible(page.locator('.post-header'), row, 'postHeader', 'Post header');
      await page.waitForFunction(() => window.__adsenseLoadInitiated === true);
      await page.waitForTimeout(5400);
      const states = () => page.locator('ins.adsbygoogle').evaluateAll(elements => elements.map(el => ({ display: getComputedStyle(el).display, failed: el.dataset.adLoadFailed })));
      row.timeout = await states();
      assertCollapsed(row.timeout, 2);
      assert(held, 'SDK request was not held');
      await held.fulfill({ contentType: 'application/javascript', body: 'window.__fakePushCount=0;window.adsbygoogle={push:function(){window.__fakePushCount++;throw new Error("synthetic SDK failure")}};' });
      await page.waitForFunction(() => window.__fakePushCount >= 2);
      row.failedPushAttempts = await page.evaluate(() => window.__fakePushCount);
      row.failure = await states();
      assertCollapsed(row.failure, 2);
      row.recovery = await page.evaluate(() => {
        let pushes = 0;
        window.adsbygoogle.push = () => pushes++;
        window.dispatchEvent(new Event('adsense:ready'));
        const initial = pushes;
        window.dispatchEvent(new Event('adsense:ready'));
        return { successPushes: initial, duplicatePushes: pushes - initial, states: [...document.querySelectorAll('ins.adsbygoogle')].map(el => ({ display: getComputedStyle(el).display, initialized: el.dataset.adsInitialized, failed: el.hasAttribute('data-ad-load-failed') })) };
      });
      assertRecovery(row.recovery, 2);
    }
    for (const required of type === 'post' ? ['main.css', 'post-page.css'] : ['main.css']) {
      assert(css.some(item => item.path === '/assets/css/' + required && item.status === 200), `Compiled ${required} not loaded`);
    }
    await page.screenshot({ path: path.join(options.outputDir, `${type}-${width}.png`) });
  } finally {
    await context.close();
  }
}

async function run(options, dependencies = {}) {
  const out = { status: 'fail', provenance: { state: 'unverified' }, results: [], limits: 'Built local scripts and compiled styles. Synthetic Google SDK; all other external network blocked. No live service or real SDK validation.' };
  if (options.head) out.head = options.head;
  let server;
  let browser;
  let local;
  let verifiedMode = false;
  try {
    verifiedMode = provenance.validateVerificationOptions(options);
    fs.mkdirSync(options.outputDir, { recursive: true });
    const verified = verifiedMode && await provenance.verifyManifestArtifacts(options);
    local = await startServer(options.siteDir, verified ? verified.artifacts : undefined);
    server = local.server;
    dependencies.serverStarted?.(local.origin);
    const { chromium } = dependencies.chromium ? dependencies : require(options.playwrightModule || 'playwright');
    browser = await chromium.launch({ headless: true, ...(options.chromeExecutable ? { executablePath: options.chromeExecutable } : {}) });
    out.engine = browser.version();
    for (const width of [1280, 390]) {
      for (const type of ['category', 'post']) await checkPage(browser, local.origin, options, width, type, out);
    }
    out.status = 'pass';
  } catch (error) {
    out.error = error.stack || String(error);
  } finally {
    for (const cleanup of [() => browser?.close(), () => server && closeServer(server)]) {
      try { await cleanup(); } catch (error) {
        out.status = 'fail';
        out.cleanupErrors ??= [];
        out.cleanupErrors.push(error.stack || String(error));
      }
    }
    if (verifiedMode) {
      try { out.provenance = await provenance.verifyManifest(options); } catch (error) {
        out.status = 'fail';
        out.provenance = { state: 'unverified' };
        out.error = error.stack || String(error);
      }
    }
    try { local?.assertIntegrity(); } catch (error) {
      out.status = 'fail';
      out.error = [out.error, error.stack || String(error)].filter(Boolean).join('\n');
    }
    fs.writeFileSync(path.join(options.outputDir, 'browser-result.json'), JSON.stringify(out, null, 2) + '\n');
  }
  return out;
}

module.exports = { parseArgs, requestKind, startServer, closeServer, assertCollapsed, assertRecovery, run };
if (require.main === module) {
  (async () => {
    const out = await run(parseArgs(process.argv.slice(2)));
    console.log(JSON.stringify(out));
    if (out.status !== 'pass') process.exitCode = 1;
  })().catch(error => { console.error(error.stack || String(error)); process.exitCode = 1; });
}
