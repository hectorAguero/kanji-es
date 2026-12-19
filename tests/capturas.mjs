// Capturas para el README (docs/capturas/), tomadas en Chrome sobre el simulador del revisor.
// Requiere: python tests/test_mazo.py kanji-es.apkg (genera build/sim con el mazo completo) y Google Chrome.
// Uso: node tests/capturas.mjs
import puppeteer from 'puppeteer-core';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const sim = 'file://' + path.join(root, 'build/sim/index.html');
const out = path.join(root, 'docs/capturas', process.argv.includes('--beta') ? 'beta' : '');
fs.mkdirSync(out, { recursive: true });
const chrome = process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

const browser = await puppeteer.launch({ executablePath: chrome, headless: true, args: ['--allow-file-access-from-files'] });
const page = await browser.newPage();
await page.setViewport({ width: 390, height: 760, isMobile: true, deviceScaleFactor: 2 });
await page.goto(sim);
await page.addStyleTag({ content: '#sim-bar,#sim-bottom,#sim-log{display:none!important}' });
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

async function open(label, night = false) {
  await page.evaluate((n) => {
    const c = document.getElementById('sim-night');
    if (c.checked !== n) c.click();
  }, night);
  await page.select('#sim-plat', 'android');
  const i = await page.evaluate((l) => CARDS.findIndex((c) => c.label === l), label);
  if (i < 0) throw new Error('No existe la tarjeta ' + label);
  await page.select('#sim-card', String(i));
  await page.waitForSelector('#typeans');
  await wait(150);
}
async function answer(text) {
  await page.click('#typeans', { clickCount: 3 });
  await page.keyboard.press('Backspace');
  await page.type('#typeans', text, { delay: 20 });
  await page.keyboard.press('Enter');
  await wait(250);
}
async function shot(name) {
  // El simulador no tiene reproductor: Anki muestra un botón redondo donde va [sound:…].
  const bottom = await page.evaluate(() => {
    const play = '<svg width="34" height="34" viewBox="0 0 34 34" style="vertical-align:middle"><circle cx="17" cy="17" r="16" fill="#2a7de1"/><path d="M13 10 L25 17 L13 24 Z" fill="#fff"/></svg>';
    document.querySelectorAll('.kz-audio').forEach((d) => { d.innerHTML = d.innerHTML.replace(/\[anki:play:[^\]]*\]/g, play); });
    window.scrollTo(0, 0);
    const shown = (e) => {
      const r = e.getBoundingClientRect(), s = getComputedStyle(e);
      if (!r.height || s.visibility === 'hidden' || s.display === 'none') return false;
      const d = e.closest('details:not([open])');
      return !d || e.closest('summary');
    };
    const kids = [...document.getElementById('qa').querySelectorAll('*')].filter(shown);
    return Math.max(...kids.map((e) => e.getBoundingClientRect().bottom));
  });
  await page.screenshot({ path: path.join(out, name), clip: { x: 0, y: 0, width: 390, height: Math.ceil(bottom + 20) }, captureBeyondViewport: true });
  console.log('  ' + name);
}

await open('語 · 1 · Significado');
await page.type('#typeans', 'idioma', { delay: 20 });
await shot('1-anverso-significado.png');
await page.keyboard.press('Enter');
await wait(250);
await shot('2-reverso-significado.png');

await open('語 · 2 · Lectura');
await page.type('#typeans', 'go', { delay: 20 });
await wait(100);
await shot('3-anverso-lectura.png');
await page.keyboard.press('Enter');
await wait(250);
await shot('4-reverso-lectura.png');

await open('林 · 1 · Significado');
await answer('bosque');
await shot('5-kanji-parecido.png');

await open('話 · 2 · Lectura', true);
await answer('wa');
await shot('6-modo-oscuro.png');

if (process.argv.includes('--beta')) {
  await page.setViewport({ width: 720, height: 850, isMobile: false, deviceScaleFactor: 1 });
  await open('語 · 1 · Significado');
  await page.select('#sim-plat', 'desktop');
  await answer('idioma');
  await (await page.$('#kz')).screenshot({ path: path.join(out, 'escritorio.png') });
}
await browser.close();
