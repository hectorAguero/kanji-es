// Pruebas de extremo a extremo en Chrome (headless) sobre build/sim/index.html,
// que reproduce cómo el revisor de Anki inserta la caja de respuesta y la comparación.
// Requiere: python tests/test_mazo.py (genera el simulador) y Google Chrome instalado.
import puppeteer from 'puppeteer-core';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const sim = 'file://' + path.join(root, 'build/sim/index.html');
const shots = path.join(root, 'build/capturas');
fs.mkdirSync(shots, { recursive: true });
const chrome = process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

const browser = await puppeteer.launch({ executablePath: chrome, headless: true, args: ['--allow-file-access-from-files'] });
const page = await browser.newPage();
await page.setViewport({ width: 720, height: 1100 });
const errors = [];
page.on('pageerror', (e) => errors.push(String(e)));
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
await page.goto(sim);

let failed = 0;
function ok(cond, msg) { console.log((cond ? '  ✔ ' : '  ✖ ') + msg); if (!cond) failed++; }

const cardIndex = async (label) => page.evaluate((l) => CARDS.findIndex((c) => c.label === l), label);
async function open(label, platform = 'desktop') {
  await page.select('#sim-plat', platform);
  const i = await cardIndex(label);
  if (i < 0) throw new Error('No existe la tarjeta ' + label);
  await page.select('#sim-card', String(i));
  if (platform !== 'droidclassic') await page.waitForSelector('#typeans');
}
async function typeAndEnter(text) {
  await page.click('#typeans', { clickCount: 3 });
  await page.keyboard.press('Backspace');
  if (text) await page.type('#typeans', text);
  await page.keyboard.press('Enter');
  await new Promise((r) => setTimeout(r, 120));
}
const state = () => page.evaluate(() => state);
const lastEase = () => page.evaluate(() => window.__lastEase);
const text = (sel) => page.$eval(sel, (e) => e.textContent).catch(() => '');
const resetEase = () => page.evaluate(() => { window.__lastEase = undefined; });

console.log('Significado (Desktop)');
await open('人 · 1 · Significado');
await page.screenshot({ path: path.join(shots, '01-anverso-significado.png') });
await typeAndEnter('');
ok(await state() === 'question', 'Enter con la caja vacía no muestra la respuesta');
ok((await text('#kz-msg')).length > 0, 'muestra un aviso: ' + (await text('#kz-msg')));
await typeAndEnter('Persona');
ok(await state() === 'answer', 'Enter con respuesta muestra el reverso');
ok((await page.$eval('#kz-result', (e) => e.className)).includes('kz-correct'), 'evalúa «Persona» como correcta');
await page.screenshot({ path: path.join(shots, '02-reverso-correcto.png'), fullPage: true });
await resetEase();
await page.keyboard.press('Enter');
ok(await lastEase() === 3, 'Enter en el reverso registra «Bien» (nativo)');

await open('人 · 1 · Significado');
await typeAndEnter('gente');
ok((await page.$eval('#kz-result', (e) => e.className)).includes('kz-correct'), 'acepta el sinónimo «gente»');

await open('川 · 1 · Significado');
await typeAndEnter('rio');
ok((await page.$eval('#kz-result', (e) => e.className)).includes('kz-correct'), '川: «rio» sin tilde es correcta (las tildes nunca se exigen)');

await open('末 · 1 · Significado');
await typeAndEnter('todavia no');
ok((await page.$eval('#kz-result', (e) => e.className)).includes('kz-wrong'), '末: «todavia no» es incorrecta');
ok((await text('#kz-result')).includes('未'), 'explica que es el significado de 未');
await page.screenshot({ path: path.join(shots, '03-reverso-incorrecto.png'), fullPage: true });
ok(await page.evaluate(() => document.activeElement && document.activeElement.id === 'kz-trap'), 'el foco está en el campo invisible');
await resetEase();
await page.keyboard.press('Enter');
ok(await lastEase() === 1, 'Enter en el reverso registra «Otra vez» tras un fallo');

await open('末 · 1 · Significado');
await typeAndEnter('perro');
await resetEase();
await page.keyboard.press('3');
ok(await lastEase() === 3, 'tras un fallo, la tecla 3 sigue registrando «Bien» (corrección manual)');

await open('末 · 1 · Significado');
await typeAndEnter('xyz');
await resetEase();
await page.click('.kz-override');
ok(await lastEase() === 3, 'botón «Contar como acierto» registra «Bien»');

await open('木 · 1 · Significado');
await typeAndEnter('ki');
ok(await state() === 'question', '木: escribir una lectura en la tarjeta de significado avisa y deja reintentar');
ok((await text('#kz-msg')).includes('lectura'), 'mensaje: ' + (await text('#kz-msg')));

await open('休 · 1 · Significado');
await typeAndEnter('descanasr');
ok(await state() === 'question' && (await text('#kz-msg')).includes('Casi'), 'posible errata: avisa y deja corregir');
await page.keyboard.press('Enter');
await new Promise((r) => setTimeout(r, 120));
ok(await state() === 'answer', 'Enter otra vez con el mismo texto la envía igualmente');
ok((await page.$eval('#kz-result', (e) => e.className)).includes('kz-warn'), 'la errata queda como «decide tú», sin calificación automática');

await open('木 · 1 · Significado');
await typeAndEnter('ki');
await page.evaluate(() => document.getElementById('typeans').dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', repeat: true, bubbles: true, cancelable: true })));
await new Promise((r) => setTimeout(r, 120));
ok(await state() === 'question', 'mantener Enter pulsado no confirma el aviso');

await open('末 · 1 · Significado');
await typeAndEnter('perro');
await page.click('details summary');
await new Promise((r) => setTimeout(r, 80));
ok(await page.$eval('#kz', (e) => !e.classList.contains('kz-trap-off')), 'abrir una sección no hace parpadear el aviso de foco perdido');
await resetEase();
await page.keyboard.down('Control'); await page.keyboard.press('1'); await page.keyboard.up('Control');
ok(await lastEase() === undefined, 'Ctrl+1 (bandera) no califica la tarjeta');
await page.click('.kz-answer');
await new Promise((r) => setTimeout(r, 80));
ok(await page.evaluate(() => document.activeElement && document.activeElement.id === 'kz-trap'), 'tras abrir una sección, el foco vuelve al campo invisible');
await resetEase();
await page.keyboard.press('Enter');
ok(await lastEase() === 1, 'y Enter sigue registrando «Otra vez»');

console.log('Lectura (Desktop)');
await open('人 · 2 · Lectura');
await page.screenshot({ path: path.join(shots, '04-anverso-lectura.png') });
ok((await text('.kz-rtype')).includes("on'yomi"), 'el anverso indica que se pide la on\'yomi');
ok(await page.$eval('.kz-rtype', (e) => e.classList.contains('kz-on') && e.textContent.startsWith('音')), 'la etiqueta on\'yomi es sólida y lleva 音 (no depende solo del color)');
await page.click('#typeans');
await page.type('#typeans', 'ni');
ok(await page.$eval('#typeans', (e) => e.value) === 'に', 'convierte rōmaji a kana mientras se escribe');
await page.type('#typeans', 'n');
await page.keyboard.press('Enter');
await new Promise((r) => setTimeout(r, 120));
ok(await state() === 'question', '人: «にん» (lectura válida no objetivo) avisa y deja reintentar');
await page.screenshot({ path: path.join(shots, '05-aviso-lectura.png') });
await typeAndEnter('jin');
ok((await page.$eval('#kz-result', (e) => e.className)).includes('kz-correct'), '«jin» → じん es correcta');
await page.screenshot({ path: path.join(shots, '06-reverso-lectura.png'), fullPage: true });

await open('川 · 2 · Lectura');
const tagShown = () => page.$eval('.kz-prompt .kz-rtype', (e) => getComputedStyle(e).display !== 'none').catch(() => false);
ok(!(await tagShown()), '川 (kun, una sola tarjeta): el anverso dice solo «Lectura»');

await open('青 · 2 · Lectura');
await typeAndEnter('aoi');
ok(await state() === 'question' && (await text('#kz-msg')).includes('otra forma'), '青: あおい permite reintentar');
await typeAndEnter('ao');
ok((await page.$eval('#kz-result', (e) => e.className)).includes('kz-correct'), '青: あお es correcta');
await page.screenshot({ path: path.join(shots, 'azul.png') });

await open('晴 · 2 · Lectura');
await typeAndEnter('ha');
ok(await state() === 'question' && (await text('#kz-msg')).includes('okurigana'), '晴: solo la raíz «は» avisa y pide la forma completa');
ok(!(await text('#kz-msg')).includes('はれる'), '晴: el aviso no revela la respuesta');
await page.screenshot({ path: path.join(shots, 'aviso-okurigana.png') });
await typeAndEnter('hareru');
ok((await page.$eval('#kz-result', (e) => e.className)).includes('kz-correct'), '晴: «hareru» es correcta');

await open('人 · 3 · Segunda lectura');
ok(!(await tagShown()), 'la segunda tarjeta de 人 (kun) dice solo «Lectura»; la primera lleva 音 on\'yomi (anversos distintos)');
await typeAndEnter('hito');
ok((await page.$eval('#kz-result', (e) => e.className)).includes('kz-correct'), '«hito» → ひと es correcta');

await open('木 · 2 · Lectura');
await page.click('#typeans');
await page.type('#typeans', 'arbol'); // se convierte en vivo a «あrぼl»; aun así se reconoce como significado
await page.keyboard.press('Enter');
await new Promise((r) => setTimeout(r, 120));
ok(await state() === 'question' && (await text('#kz-msg')).includes('significado'), 'escribir el significado en la de lectura avisa: ' + (await text('#kz-msg')));

await open('休 · 3 · Segunda lectura');
if (process.argv.includes('--beta')) {
  ok(await page.$eval('.kz-prompt', e => getComputedStyle(e).backgroundColor === 'rgb(64, 49, 102)'), 'barra de lectura kun');
}
ok(!(await tagShown()), 'la segunda tarjeta de 休 (kun) dice solo «Lectura»');
await typeAndEnter('やすむ');
ok((await page.$eval('#kz-result', (e) => e.className)).includes('kz-correct'), '«やすむ» es correcta para やす(む)');

await open('日 · 2 · Lectura');
await page.click('#typeans', { clickCount: 3 });
await page.keyboard.press('Backspace');
await page.type('#typeans', '-bi');
await page.keyboard.press('Enter');
await new Promise((r) => setTimeout(r, 120));
ok(await state() === 'question' && (await text('#kz-msg')).length > 0, '日: «-bi» escrito en vivo (-び) avisa como lectura válida no objetivo');
await typeAndEnter('ジツ');
ok(await state() === 'question', '日: «ジツ» (lectura válida no objetivo) avisa');
await typeAndEnter('にちx');
ok(await state() === 'question', 'texto no convertible a kana avisa');
await typeAndEnter('ni');
ok((await page.$eval('#kz-result', (e) => e.className)).includes('kz-wrong'), '«に» para 日 es incorrecta');

console.log('Otro mazo');
await open('人 · 2 · Lectura');
await open('Otro mazo · Escribir');
await page.click('#typeans');
await page.type('#typeans', 'París');
ok(await page.$eval('#typeans', (e) => e.value) === 'París', 'una tarjeta de otro mazo no recibe la conversión a kana');
await page.keyboard.press('Enter');
await new Promise((r) => setTimeout(r, 120));
ok(await state() === 'answer', 'en otro mazo, Enter muestra la respuesta de forma nativa');
await resetEase();
await page.keyboard.press('Enter');
ok(await lastEase() === 3, 'en otro mazo, Enter en el reverso sigue siendo «Bien» nativo');

console.log('Componente');
await open('亻 · Componente · Nombre');
await page.screenshot({ path: path.join(shots, '07-anverso-componente.png') });
await typeAndEnter('persona');
ok((await page.$eval('#kz-result', (e) => e.className)).includes('kz-correct'), 'componente 亻: «persona» correcta');
if (process.argv.includes('--beta')) {
  ok(await page.$('.kz-comp .kb-top .kb-response .kz-answer') && !await page.$('.kb-play'), 'componente sin botón de trazos');
}

console.log('AnkiDroid y AnkiMobile');
await open('山 · 1 · Significado', 'android');
await typeAndEnter('monte');
await resetEase();
ok(await page.$('.kz-go') !== null, 'AnkiDroid: botón de calificación automática');
await page.click('.kz-go');
ok(await lastEase() === 3, 'AnkiDroid: el botón llama a buttonAnswerEase3()');
await open('休 · 1 · Significado', 'android');
await typeAndEnter('descanasr');
await page.keyboard.press('Enter');
await new Promise((r) => setTimeout(r, 120));
ok((await page.$$('.kz-go')).length === 2, 'AnkiDroid: si hay que decidir, muestra «Otra vez» y «Bien»');
await open('山 · 1 · Significado', 'ios');
await typeAndEnter('lago');
ok(await page.$('.kz-go') === null && (await text('#kz-grade')).includes('Otra vez'), 'AnkiMobile: indica qué botón pulsar');
ok(await page.evaluate(() => !document.getElementById('kz-trap')), 'AnkiMobile: sin campo invisible (no abre el teclado)');

console.log('AnkiDroid clásico (caja fuera de la tarjeta)');
await open('山 · 1 · Significado', 'droidclassic');
ok(await page.$('input.kz-own-input') === null, 'AnkiDroid clásico: no duplica la caja dentro de la tarjeta');
ok(await page.$eval('#kz', (e) => e.classList.contains('kz-native-box')), 'AnkiDroid clásico: modo de caja nativa');
await page.type('#sim-native', 'montaña');
await page.click('#sim-show');
await new Promise((r) => setTimeout(r, 120));
ok((await page.$eval('#kz-result', (e) => e.className)).includes('kz-correct'), 'AnkiDroid clásico: el reverso evalúa lo escrito en la caja nativa');

console.log('AnkiWeb (sin caja nativa)');
await open('口 · 1 · Significado', 'web');
ok(await page.$('input.kz-own-input') !== null, 'AnkiWeb: la tarjeta crea su propia caja');
await typeAndEnter('boca');
ok((await text('#kz-msg')).includes('Mostrar respuesta'), 'AnkiWeb: indica pulsar «Mostrar respuesta»');
await page.click('#sim-bottom button');
await new Promise((r) => setTimeout(r, 120));
ok((await page.$eval('#kz-result', (e) => e.className)).includes('kz-correct'), 'AnkiWeb: el reverso evalúa la respuesta guardada');

console.log('Visual');
await page.select('#sim-plat', 'desktop');
await page.click('#sim-night');
await open('青 · 1 · Significado');
await page.screenshot({ path: path.join(shots, '08-oscuro-anverso.png') });
await typeAndEnter('azul');
await page.screenshot({ path: path.join(shots, '09-oscuro-reverso.png'), fullPage: true });
await page.click('#sim-night');
await page.setViewport({ width: 390, height: 844, isMobile: true, deviceScaleFactor: 2 });
await open('語 · 2 · Lectura');
ok(await tagShown() && (await text('.kz-prompt .kz-rtype')).includes("on'yomi"), '語 (on, una sola tarjeta): el anverso lleva siempre 音 on\'yomi');
await page.screenshot({ path: path.join(shots, '10-movil-anverso.png') });
await typeAndEnter('nihongo');
ok(await state() === 'question' && (await text('#kz-msg')).includes('palabra completa'), '語: «nihongo» (palabra completa) avisa y deja reintentar');
await typeAndEnter('go');
ok(await state() === 'answer' && (await page.$eval('#kz-result', (e) => e.className)).includes('kz-correct'), '語: tras el aviso, «go» → ご es correcta');
await page.screenshot({ path: path.join(shots, '11-movil-reverso.png'), fullPage: true });
await open('語 · 1 · Significado');
await typeAndEnter('idioma japonés');
ok(await state() === 'question' && (await text('#kz-msg')).includes('expresión más larga'), '語 significado: «idioma japonés» avisa y deja reintentar');
await typeAndEnter('idioma');
ok(await state() === 'answer' && (await page.$eval('#kz-result', (e) => e.className)).includes('kz-correct'), '語 significado: tras el aviso, «idioma» es correcta');
if (process.argv.includes('--beta')) {
  await open('語 · 1 · Significado');
  const geometry = () => page.$$eval('.kz-hero svg path', ps => ps.map(p => p.getAttribute('d')).join('|'));
  const frontGeometry = await geometry();
  ok(frontGeometry && !await page.$('.kb-play, .kz-hero path[class], .kz-sections') &&
    await page.$$eval('.kz-hero path', ps => ps.every(p => getComputedStyle(p).stroke === 'rgb(255, 255, 255)')),
    'anverso monocromo sin pistas ni controles de trazos');
  await typeAndEnter('idioma');
  ok(frontGeometry === await geometry(), 'mismo dibujo de 語 en ambas caras');
  ok((await text('[data-sec="m-comp"]')).includes('吾 → ゴ') &&
    !(await text('.kz-more')).includes('吾 → ゴ'), 'pista fonética visible sin duplicar');
  ok(await page.$eval('.kz-c.kb-c2 .kz-cimg', img => img.complete && img.naturalWidth &&
    getComputedStyle(img).filter.includes('#kb-f2') && !!document.getElementById('kb-f2') && img.offsetWidth === 30),
    'imagen de 吾 en color mediante filtro SVG');
  ok(await page.$$eval('[data-sec="m-comp"] .kz-c', cs => cs.length === 2 &&
    Math.abs(cs[0].getBoundingClientRect().top - cs[1].getBoundingClientRect().top) <= 2 &&
    Math.abs(cs[0].getBoundingClientRect().height - cs[1].getBoundingClientRect().height) <= 4),
    'componentes alineados verticalmente');
  ok(await page.$eval('.kz-override', b => getComputedStyle(b).textDecorationLine === 'none'),
    'corrección sin subrayado');
  for (const width of [320, 390, 540]) {
    await page.setViewport({width, height: 844, isMobile: true, deviceScaleFactor: 2});
    ok(await page.$eval('.kz-hero', hero => hero.offsetHeight <= 150 &&
      hero.querySelector('svg').getBoundingClientRect().right <= hero.querySelector('button').getBoundingClientRect().left),
      'cabecera compacta sin solapamiento a ' + width + ' px');
  }
  await page.setViewport({width: 390, height: 844, isMobile: true, deviceScaleFactor: 2});
  ok(await page.$$eval('.kz-hero svg path', ps => ps.length === 14 &&
    ps.every((p, i) => p.classList.contains(i < 7 ? 'kb-c1' : 'kb-c2'))), '語 divide los trazos de 言 y 吾');
  ok(await page.$('.kz-c.kb-c1') && await page.$('.kz-c.kb-c2'), 'leyenda de componentes');
  ok(await page.$$eval('.kz-mnemo strong', x => x.length === 2), 'referencias de la historia en color');
  const hero = await page.$('.kz-hero');
  const ax = await page.accessibility.snapshot({root: hero, interestingOnly: false});
  ok(JSON.stringify(ax).includes('語'), 'el lector de pantalla conserva el kanji');
  ok(await page.$$eval('.kb-play, .kz-grade button', els => els.every(e => e.offsetHeight >= 44)), 'botones táctiles de 44 px');
  await page.emulateMediaFeatures([{name: 'prefers-reduced-motion', value: 'no-preference'}]);
  await page.click('.kb-play');
  await page.waitForFunction(() => document.querySelector('.kb-play').textContent.includes('2 / 14'));
  ok(await state() === 'answer', 'reproducir trazos no califica la tarjeta');
  await page.screenshot({ path: path.join(shots, '12-beta-trazos.png') });
  await page.click('.kb-play');
  ok((await text('.kb-play')).includes('14 trazos'), 'se puede detener la secuencia');
  await page.emulateMediaFeatures([{name: 'prefers-reduced-motion', value: 'reduce'}]);
  await page.click('.kb-play');
  await new Promise(r => setTimeout(r, 500));
  ok(await text('.kb-play') === '1 / 14', 'sin avance automático con movimiento reducido');
  await page.click('.kb-play');
  ok(await text('.kb-play') === '2 / 14', 'avance manual de un trazo');
  await page.emulateMediaFeatures([]);
}
const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
ok(!overflow, 'sin desplazamiento horizontal en móvil');
ok(await page.$$eval('#kz details', (d) => d.length) === 1, 'reverso: un único desplegable «Más»; el resto, fijo');
ok(await page.$('#answer') === null, 'el reverso no tiene ancla #answer (Anki no lo desplaza y el ✓/✗ queda a la vista)');
ok(await page.$eval('#kz-result', (e) => e.getBoundingClientRect().bottom <= window.innerHeight), 'móvil: el resultado ✓/✗ se ve sin desplazar');

// Recorrer todas las tarjetas: ninguna debe producir errores de JavaScript
await page.setViewport({ width: 720, height: 1100 });
const n = await page.evaluate(() => CARDS.length);
for (let i = 0; i < n; i++) {
  await page.select('#sim-card', String(i));
  await page.waitForSelector('#typeans');
  await typeAndEnter('a');
}
ok(errors.length === 0, `sin errores de JavaScript en las ${n} tarjetas` + (errors.length ? ': ' + errors.slice(0, 3).join(' | ') : ''));

await browser.close();
console.log(failed ? `\n${failed} comprobaciones fallidas` : '\nTodas las comprobaciones E2E superadas');
process.exit(failed ? 1 : 0);
