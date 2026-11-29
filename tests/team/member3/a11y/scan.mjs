// Usage: node scan.mjs <label>     label = before | after
// For each key screen: log in as the right role (real login form), run a full
// axe-core scan via @axe-core/playwright, and run Lighthouse (accessibility,
// best-practices, seo) against the same authenticated session.
// Output: ../evidence/a11y/<label>/{axe-*.json, lighthouse-*.json, summary.json}
import { chromium } from 'playwright';
import AxeBuilder from '@axe-core/playwright';
import lighthouse from 'lighthouse';
import puppeteer from 'puppeteer-core';
import fs from 'node:fs';
import path from 'node:path';

const BASE = process.env.BASE_URL || 'http://127.0.0.1:8765';
const label = process.argv[2] || 'before';
const out = path.resolve(import.meta.dirname, '../evidence/a11y', label);
fs.mkdirSync(out, { recursive: true });

// key screens: [id, role, path, what the use case does there]
const SCREENS = [
  ['login',          null,      '/accounts/login/', 'entry to both use cases'],
  ['shop-dashboard', 'shop1',   '/',                'UC-1 request a transfer'],
  ['mgr-dashboard',  'manager', '/',                'UC-2 dispatch / cancel'],
];

// CHROME_PATH lets you point at any Chromium/Chrome binary; default = Playwright's own.
const browser = await chromium.launch({
  headless: true,
  executablePath: process.env.CHROME_PATH || undefined,
});
// Lighthouse needs a Puppeteer page so it can audit INSIDE a logged-in tab
// (its own fresh tab would have no session and would audit the login redirect).
const pBrowser = await puppeteer.launch({
  headless: true,
  executablePath: process.env.CHROME_PATH || chromium.executablePath(),
  args: ['--no-sandbox'],
});
const summary = [];
for (const [id, user, url, usecase] of SCREENS) {
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  if (user) {
    await page.goto(BASE + '/accounts/login/');
    await page.fill('input[name="username"]', user);
    await page.fill('input[name="password"]', 'test-pass-123');
    await page.click('button[type="submit"]');
    await page.waitForURL(BASE + '/');
  }
  await page.goto(BASE + url);
  await page.waitForLoadState('networkidle');
  if (user) await page.waitForSelector('#itemTable1 tr');   // data rendered

  const axe = await new AxeBuilder({ page }).analyze();
  fs.writeFileSync(`${out}/axe-${id}.json`, JSON.stringify(axe, null, 2));

  // Lighthouse drives the SAME browser tab over CDP, so the logged-in session is kept
  const pPage = await pBrowser.newPage();
  if (user) {
    await pPage.goto(BASE + '/accounts/login/');
    await pPage.type('input[name="username"]', user);
    await pPage.type('input[name="password"]', 'test-pass-123');
    await Promise.all([pPage.waitForNavigation(), pPage.click('button[type="submit"]')]);
    await pPage.goto(BASE + url, { waitUntil: 'networkidle0' });
  }
  const lh = await lighthouse(BASE + url, {
    logLevel: 'error', output: 'json',
    onlyCategories: ['accessibility', 'best-practices', 'seo'],
    disableStorageReset: true, formFactor: 'desktop',
    screenEmulation: { disabled: true },
  }, undefined, pPage);
  await pPage.close();
  if (new URL(lh.lhr.finalDisplayedUrl).pathname !== new URL(BASE + url).pathname) {
    throw new Error(`Lighthouse audited ${lh.lhr.finalDisplayedUrl} instead of ${url} (session lost?)`);
  }
  fs.writeFileSync(`${out}/lighthouse-${id}.json`, JSON.stringify(lh.lhr, null, 2));
  const score = c => Math.round(lh.lhr.categories[c].score * 100);
  summary.push({
    screen: id, role: user || 'anonymous', usecase,
    lighthouse: { accessibility: score('accessibility'), bestPractices: score('best-practices'), seo: score('seo') },
    axeViolations: axe.violations.map(v => ({ id: v.id, impact: v.impact, nodes: v.nodes.length })),
    lhFailedAudits: Object.values(lh.lhr.audits).filter(a => a.score === 0 && a.scoreDisplayMode === 'binary').map(a => a.id),
  });
  await ctx.close();
}
fs.writeFileSync(`${out}/summary.json`, JSON.stringify(summary, null, 2));
await browser.close();
await pBrowser.close();
console.log(JSON.stringify(summary, null, 1));
