import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

const runtime = readFileSync(resolve('assets/js/head-runtime.js'), 'utf8');
const initializer = readFileSync(resolve('assets/js/adsense-init.js'), 'utf8');
const execute = source => new Function('window', 'document', source)(window, document);
let intersect;
let listeners;
beforeEach(() => {
  vi.useFakeTimers();
  for (const key of ['__headRuntimeInitialized', '__adsenseLoadInitiated', '__adsenseSlotInitializer', '_adsenseLoaded', 'adsbygoogle']) delete window[key];
  document.head.innerHTML = '';
  document.body.innerHTML = '<script id="head-runtime-script" data-adsense-client="ca-pub-test"></script><article>Long article</article><ins class="adsbygoogle" style="display:block"></ins>';
  vi.stubGlobal('matchMedia', () => ({ matches: false }));
  vi.stubGlobal('IntersectionObserver', class {
    constructor(callback) { intersect = () => callback([{ isIntersecting: true }]); }
    observe() {}
    disconnect() {}
  });
  listeners = vi.spyOn(window, 'addEventListener');
});
afterEach(() => {
  for (const [type, callback, options] of listeners.mock.calls) window.removeEventListener(type, callback, options);
  vi.restoreAllMocks(); vi.unstubAllGlobals(); vi.clearAllTimers(); vi.useRealTimers();
});
function slot() { return document.querySelector('ins.adsbygoogle'); }
function sdk() { return document.head.querySelector('script[src*="googlesyndication"]'); }
it('keeps deferred slots visible beyond five seconds, then initializes only after the SDK loads', () => {
  execute(runtime); execute(initializer); window.dispatchEvent(new Event('load'));
  vi.advanceTimersByTime(6000);
  expect(sdk()).toBeNull(); expect(slot().style.display).toBe('block');
  expect(slot().hasAttribute('data-ad-load-failed')).toBe(false);
  intersect();
  expect(sdk()).not.toBeNull();
  vi.advanceTimersByTime(4000);
  expect(slot().style.display).toBe('block');
  expect(slot().hasAttribute('data-ads-initialized')).toBe(false);
  const push = vi.fn(); window.adsbygoogle = { push }; sdk().onload();
  vi.advanceTimersByTime(6000);
  expect(push).toHaveBeenCalledTimes(1);
  expect(slot().style.display).toBe('block');
  expect(slot().getAttribute('data-ads-initialized')).toBe('1');
});
it('hides a stalled SDK only five seconds after the actual request, despite the pre-load queue', () => {
  execute(runtime); execute(initializer); window.dispatchEvent(new Event('load'));
  vi.advanceTimersByTime(6000); intersect();
  expect(Array.isArray(window.adsbygoogle)).toBe(true);
  vi.advanceTimersByTime(4999); expect(slot().style.display).toBe('block');
  vi.advanceTimersByTime(1); expect(slot().style.display).toBe('none');
  expect(slot().getAttribute('data-ad-load-failed')).toBe('true');
});
it('arms the timeout when initialization registers after the request-start event', () => {
  execute(runtime); intersect(); execute(initializer);
  vi.advanceTimersByTime(5000);
  expect(slot().getAttribute('data-ad-load-failed')).toBe('true');
});
it('restores its timeout-hidden slot when a slow SDK eventually loads', () => {
  execute(runtime); execute(initializer); intersect();
  vi.advanceTimersByTime(5000);
  expect(slot().style.display).toBe('none');
  expect(slot().getAttribute('data-ad-load-failed')).toBe('true');
  const push = vi.fn(); window.adsbygoogle = { push }; sdk().onload();
  expect(slot().style.display).not.toBe('none');
  expect(slot().style.minHeight).toBe('');
  expect(slot().hasAttribute('data-ad-load-failed')).toBe(false);
  expect(push).toHaveBeenCalledTimes(1);
});
it('keeps a timeout-hidden slot collapsed when late SDK initialization repeatedly throws, then recovers once', () => {
  execute(runtime); execute(initializer); intersect();
  vi.advanceTimersByTime(5000);
  const measuredLayouts = [];
  const push = vi.fn(() => {
    measuredLayouts.push([slot().style.display, slot().style.minHeight]);
    throw new Error('adsbygoogle push failed');
  });
  window.adsbygoogle = { push }; sdk().onload();
  for (let attempt = 2; attempt <= 4; attempt += 1) {
    expect(push).toHaveBeenCalledTimes(attempt);
    expect(slot().style.display).toBe('none');
    expect(slot().style.minHeight).toBe('0px');
    expect(slot().getAttribute('data-ad-load-failed')).toBe('true');
    expect(slot().hasAttribute('data-ads-initialized')).toBe(false);
    if (attempt < 4) window.dispatchEvent(new Event('adsense:ready'));
  }
  expect(measuredLayouts).toEqual(Array(4).fill(['', '']));
  push.mockImplementation(() => {
    measuredLayouts.push([slot().style.display, slot().style.minHeight]);
  });
  window.dispatchEvent(new Event('adsense:ready'));
  expect(push).toHaveBeenCalledTimes(5);
  expect(slot().style.display).not.toBe('none');
  expect(slot().style.minHeight).toBe('');
  expect(slot().hasAttribute('data-ad-load-failed')).toBe(false);
  expect(slot().getAttribute('data-ads-initialized')).toBe('1');
  expect(measuredLayouts[4]).toEqual(['', '']);
  window.dispatchEvent(new Event('adsense:ready'));
  window.__adsenseSlotInitializer();
  expect(push).toHaveBeenCalledTimes(5);
});
it('preserves an unmarked slot layout when SDK initialization throws', () => {
  slot().style.minHeight = '250px';
  execute(runtime); execute(initializer); intersect();
  const push = vi.fn(() => { throw new Error('adsbygoogle push failed'); });
  window.adsbygoogle = { push }; sdk().onload();
  window.dispatchEvent(new Event('adsense:ready'));
  expect(push).toHaveBeenCalledTimes(3);
  expect(slot().style.display).toBe('block');
  expect(slot().style.minHeight).toBe('250px');
  expect(slot().hasAttribute('data-ad-load-failed')).toBe(false);
  expect(slot().hasAttribute('data-ads-initialized')).toBe(false);
});
