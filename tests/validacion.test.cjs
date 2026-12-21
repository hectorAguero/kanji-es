// Pruebas de la lógica de validación (node --test tests/)
const test = require('node:test');
const assert = require('node:assert/strict');

global.window = global;
global.document = { addEventListener() {}, documentElement: { className: '' }, body: { className: '' } };
global.navigator = { userAgent: 'node' };
const KZ = require('../src/templates/kanji.js');
const { normReading, romajiToKana, readingForms } = KZ._;

function readingData({ on, kun, r1, r2, types, variants = [], accepted = [] }) {
  const valid = {};
  [...on, ...kun].forEach((r) => readingForms(r).forEach((f) => { valid[f] = 1; }));
  variants.forEach((v) => { valid[v] = 1; });
  return {
    accepted, personal: [], similar: [], ambig: [], validReadings: valid,
    r1: { forms: readingForms(r1), type: types[0] },
    r2: r2 ? { forms: readingForms(r2), type: types[1] } : undefined,
  };
}

test('rōmaji → kana', () => {
  const cases = {
    kyuu: 'きゅう', yasumu: 'やすむ', shinbun: 'しんぶん', gakkou: 'がっこう', kon: 'こん',
    "kon'ya": 'こんや', konnichiha: 'こんにちは', kann: 'かん', shinnen: 'しんねん', chotto: 'ちょっと', tsuki: 'つき', jin: 'じん', nin: 'にん',
    hito: 'ひと', fuji: 'ふじ', matcha: 'まっちゃ', ou: 'おう',
    nanni: 'なんに', sen: 'せん', zyu: 'じゅ', 'ichi-': 'いち-', 'to-kyo-': 'とーきょ-', '-bi': '-び', dzuki: 'づき', la: 'ぁ', ltsu: 'っ', nla: 'んぁ',
  };
  for (const [r, k] of Object.entries(cases)) assert.equal(romajiToKana(r, true), k, r);
  // Mientras se escribe, una «n» final no se convierte todavía (podría ser «na», «ni»…)
  assert.equal(romajiToKana('kan', false), 'かn');
  assert.equal(romajiToKana('kana', false), 'かな');
  // «nn» al final, mientras se escribe, tampoco: puede ser «nne» (しんねん)
  assert.equal(romajiToKana('shinn', false), 'しnn');
  assert.equal(romajiToKana('shinne', false), 'しんね');
  assert.equal(romajiToKana('shinn', true), 'しん');
});

test('vocales largas ambiguas y guiones de afijo', () => {
  const { readingCandidates } = KZ._;
  assert.ok(readingCandidates('ōkii').includes('おおきい'));
  assert.ok(readingCandidates('ōkii').includes('おうきい'));
  assert.deepEqual(readingCandidates('コー').sort(), ['こう', 'こお']);
  assert.ok(readingCandidates('ーび').includes('び'));
  assert.deepEqual(readingCandidates('ao-'), ['あお']);
  assert.ok(readingCandidates('kyō').includes('きょう'));
  assert.equal(normReading('-bi'), 'び');
  assert.equal(normReading('あお-'), 'あお');
});

test('normalización de lecturas', () => {
  assert.equal(normReading('キュウ'), 'きゅう');
  assert.equal(normReading(' Kyuu '), 'きゅう');
  assert.equal(normReading('ｷｭｳ'), 'きゅう'); // ancho medio
  assert.equal(normReading('コー'), 'こう');
  assert.equal(normReading('やす.む'), 'やすむ');
  assert.equal(normReading('やす(む)'), 'やすむ');
});

test('formas de una lectura objetivo', () => {
  assert.deepEqual(readingForms('やす(む)').sort(), ['やす', 'やすむ']);
  assert.deepEqual(readingForms('あお'), ['あお']);
  assert.deepEqual(readingForms('キュウ'), ['きゅう']);
});

test('lecturas: 休 (きゅう / やす(む))', () => {
  const d = readingData({ on: ['キュウ'], kun: ['やす(む)', 'やす(まる)', 'やす(める)'], r1: 'きゅう', r2: 'やす(む)',
    types: ['on', 'kun'], accepted: ['descansar', 'descanso'] });
  assert.equal(KZ.evalReading('kyuu', d, 1).status, 'correct');
  assert.equal(KZ.evalReading('キュウ', d, 1).status, 'correct');
  assert.equal(KZ.evalReading('きゅう', d, 1).status, 'correct');
  assert.equal(KZ.evalReading('yasumu', d, 1).status, 'warn'); // es la otra lectura objetivo
  assert.equal(KZ.evalReading('やすめる', d, 1).status, 'warn'); // válida pero no objetivo
  assert.equal(KZ.evalReading('きゅ', d, 1).status, 'wrong');
  assert.equal(KZ.evalReading('kyu', d, 1).status, 'wrong'); // vocal larga obligatoria
  assert.equal(KZ.evalReading('やす', d, 2).status, 'warn'); // solo la raíz: falta el okurigana
  for (const input of ["やす", "やすめる"]) assert.doesNotMatch(KZ.evalReading(input, d, 2).msg, /やすむ/);
  assert.equal(KZ.evalReading('yasumu', d, 2).status, 'correct');
  assert.equal(KZ.evalReading('kyuu', d, 2).status, 'warn');
  assert.equal(KZ.evalReading('descansar', d, 1).status, 'warn'); // escribió el significado
  assert.equal(KZ.evalReading('', d, 1).status, 'empty');
  assert.equal(KZ.evalReading('xyz', d, 1).status, 'warn'); // no es kana
});

test('lecturas: una on\'yomi no acepta el verbo kun con la misma raíz', () => {
  const d = readingData({ on: ['シ'], kun: ['し(ぬ)', 'し(に-)'], r1: 'し', types: ['on'] });
  assert.equal(KZ.evalReading('shi', d, 1).status, 'correct');
  assert.equal(KZ.evalReading('しぬ', d, 1).status, 'warn');
});

test('lecturas: significado escrito en la tarjeta de lectura (aunque se convierta a kana)', () => {
  const d = readingData({ on: ['イチ', 'イツ'], kun: ['ひと-', 'ひと(つ)'], r1: 'いち', types: ['on'], accepted: ['uno', '1'] });
  assert.equal(KZ.evalReading('uno', d, 1).status, 'warn');
  assert.equal(KZ.evalReading('うの', d, 1).status, 'warn');
  const p = readingData({ on: ['ケン'], kun: ['いぬ'], r1: 'いぬ', r2: 'けん', types: ['kun', 'on'], accepted: ['perro', 'can'] });
  assert.equal(KZ.evalReading('ぺっろ', p, 1).status, 'warn'); // «perro» convertido en vivo
  const k = readingData({ on: ['モク', 'ボク'], kun: ['き', 'こ-'], r1: 'き', types: ['kun'], accepted: ['árbol', 'madera'] });
  assert.equal(KZ.evalReading('árぼl', k, 1).status, 'warn'); // «árbol» con tilde, convertido en vivo
  assert.equal(KZ.evalReading('Árbol', k, 1).status, 'warn');
  const y = readingData({ on: ['サン'], kun: ['やま'], r1: 'やま', types: ['kun'], accepted: ['montaña'] });
  assert.equal(KZ.evalReading('もんたñあ', y, 1).status, 'warn');
});

test('lecturas: una vocal larga no vale por una corta', () => {
  const d = readingData({ on: ['カ'], kun: ['ひ', '-び', 'ほ-'], r1: 'か', types: ['on'] });
  assert.equal(KZ.evalReading('か', d, 1).status, 'correct');
  assert.equal(KZ.evalReading('カー', d, 1).status, 'wrong');
  assert.equal(KZ.evalReading('kaa', d, 1).status, 'wrong');
  assert.equal(KZ.evalReading('-bi', d, 1).status, 'warn'); // afijo válido, no objetivo
});

test('lecturas: variantes con cambio de sonido tienen su propio aviso', () => {
  const d = readingData({ on: ['ニ', 'ジ'], kun: ['ふた', 'ふた(つ)', 'ふたた(び)'], r1: 'に', types: ['on'], variants: ['ぷた'] });
  d.baseReadings = {}; ['ニ', 'ジ', 'ふた', 'ふた(つ)', 'ふたた(び)'].forEach((r) => readingForms(r).forEach((f) => { d.baseReadings[f] = 1; }));
  d.variants = ['ぷた'];
  const r = KZ.evalReading('ぷた', d, 1);
  assert.equal(r.status, 'warn');
  assert.match(r.msg, /compuestos/);
  assert.doesNotMatch(KZ.evalReading('ふた', d, 1).msg, /compuestos/);
});

test('lecturas: otra forma de la misma palabra (はれ por はれる)', () => {
  const d = readingData({ on: ['セイ'], kun: ['は(れる)', 'は(れ)', 'は(らす)'], r1: 'は(れる)', types: ['kun'] });
  assert.equal(KZ.evalReading('hareru', d, 1).status, 'correct');
  const r = KZ.evalReading('はれ', d, 1);
  assert.equal(r.status, 'warn');
  assert.match(r.msg, /misma palabra/);
});

test('lecturas: con una sola tarjeta kun, el aviso no nombra on/kun', () => {
  const d = readingData({ on: ['セン'], kun: ['かわ'], r1: 'かわ', types: ['kun'] });
  const r = KZ.evalReading('せん', d, 1);
  assert.equal(r.status, 'warn');
  assert.doesNotMatch(r.msg, /on'yomi|kun'yomi/);
});

test('lecturas: macrones', () => {
  const d = readingData({ on: ['ダイ', 'タイ'], kun: ['おお-', 'おお(きい)', '-おお(いに)'], r1: 'だい', r2: 'おお(きい)', types: ['on', 'kun'] });
  assert.equal(KZ.evalReading('ōkii', d, 2).status, 'correct');
  assert.equal(KZ.evalReading('ookii', d, 2).status, 'correct');
  assert.equal(KZ.evalReading('おうきい', d, 2).status, 'wrong');
});

test('lecturas: variantes fonéticas avisan, no se aceptan', () => {
  const d = readingData({ on: ['ニチ', 'ジツ'], kun: ['ひ', '-び', '-か'], r1: 'にち', r2: 'ひ', types: ['on', 'kun'],
    variants: ['にっ'] });
  assert.equal(KZ.evalReading('nichi', d, 1).status, 'correct');
  assert.equal(KZ.evalReading('にっ', d, 1).status, 'warn');
  assert.equal(KZ.evalReading('jitsu', d, 1).status, 'warn');
  assert.equal(KZ.evalReading('hi', d, 2).status, 'correct');
  assert.equal(KZ.evalReading('bi', d, 2).status, 'warn');
  assert.equal(KZ.evalReading('ni', d, 1).status, 'wrong');
});

function meaningData(accepted, extra = {}) {
  return { accepted, personal: [], similar: [], ambig: [], validReadings: {}, ...extra };
}

test('significados: sinónimos, mayúsculas, tildes, artículos y espacios', () => {
  const d = meaningData(['todavía no', 'aún no']);
  for (const a of ['todavía no', 'Todavía No', 'todavia no', '  aun   no ', 'aún no.']) assert.equal(KZ.evalMeaning(a, d).status, 'correct', a);
  assert.equal(KZ.evalMeaning('todavía', d).status, 'wrong'); // sin coincidencias parciales
  assert.equal(KZ.evalMeaning('no', d).status, 'wrong');
  const r = meaningData(['río', 'arroyo']);
  assert.equal(KZ.evalMeaning('el río', r).status, 'correct');
  assert.equal(KZ.evalMeaning('rio', r).status, 'correct'); // las tildes nunca se exigen
  assert.equal(KZ.evalMeaning('ríos', r).status, 'wrong');
});

test('significados: las tildes y la ñ nunca se exigen', () => {
  const d = meaningData(['té']);
  assert.equal(KZ.evalMeaning('té', d).status, 'correct');
  assert.equal(KZ.evalMeaning('te', d).status, 'correct');
  const a = meaningData(['año']);
  assert.equal(KZ.evalMeaning('ano', a).status, 'correct');
  const b = meaningData(['árbol'], { ambig: [] });
  assert.equal(KZ.evalMeaning('arbol', b).status, 'correct');
  assert.equal(KZ.evalMeaning('arból', b).status, 'correct');
  assert.equal(KZ.evalMeaning('ÁRBOL', b).status, 'correct');
});

test('significados: una posible errata avisa (no se da por buena)', () => {
  const d = meaningData(['descansar']);
  const r = KZ.evalMeaning('descanasr', d);
  assert.equal(r.status, 'warn');
  assert.ok(r.typo);
  assert.equal(KZ.evalMeaning('descansa', d).status, 'warn');
  assert.equal(KZ.evalMeaning('despojado', meaningData(['despejado'])).status, 'warn');
  assert.equal(KZ.evalMeaning('personal', meaningData(['persona'])).status, 'warn');
  assert.equal(KZ.evalMeaning('montana', meaningData(['montaña'])).status, 'correct'); // la ñ tampoco se exige
  assert.equal(KZ.evalMeaning('MONTAÑA', meaningData(['montaña'])).status, 'correct');
  const s = meaningData(['boca']);
  assert.equal(KZ.evalMeaning('bica', s).status, 'wrong'); // palabra corta: sin tolerancia
  assert.equal(KZ.evalMeaning('bocas', s).status, 'wrong');
});

test('significados: kanji parecidos y lecturas escritas por error', () => {
  const d = meaningData(['final', 'fin', 'extremo', 'punta'], {
    similar: [{ k: '未', acc: ['todavía no', 'aún no'] }],
    validReadings: { まつ: 1, すえ: 1 },
  });
  const r = KZ.evalMeaning('todavia no', d);
  assert.equal(r.status, 'wrong');
  assert.match(r.msgBack, /未/);
  assert.equal(KZ.evalMeaning('matsu', d).status, 'warn');
  assert.equal(KZ.evalMeaning('すえ', d).status, 'warn');
});

test('significados: sinónimos personales', () => {
  const d = meaningData(['perro'], { personal: ['chucho'] });
  assert.equal(KZ.evalMeaning('chucho', d).status, 'correct');
  assert.equal(KZ.evalMeaning('', d).status, 'empty');
});

test('respuesta tecleada desde la comparación nativa de Anki', () => {
  const span = (cls, t) => ({ nodeType: 1, id: '', classList: { contains: (c) => c === cls }, textContent: t });
  const arrow = { nodeType: 1, id: 'typearrow', classList: { contains: () => false }, textContent: '↓' };
  const br = { nodeType: 1, id: '', classList: { contains: () => false }, textContent: '' };
  const el = (nodes) => ({ childNodes: nodes });
  // <code id=typeans><span class=typeMissed>---</span><span class=typeGood>a</span><span class=typeBad>bertura</span><br>↓<br>…
  assert.equal(KZ.parseTypeans(el([span('typeMissed', '---'), span('typeGood', 'a'), span('typeBad', 'bertura'), br, arrow,
    br, span('typeMissed', 'boc'), span('typeGood', 'a')])), 'abertura');
  assert.equal(KZ.parseTypeans(el([span('typeGood', 'boca')])), 'boca');
  assert.equal(KZ.parseTypeans(el([{ nodeType: 3, textContent: 'boca' }])), ''); // respuesta vacía
  assert.equal(KZ.parseTypeans(null), null);
});

test('mazo completo: cada objetivo se acepta y las demás lecturas permiten reintentar', () => {
  const deck = require('../dist/kanji-es.json');
  const variants = {
    '打': ['ダース', 'だあす', 'da-su', 'daasu'],
    '粉': ['デシメートル', 'でしめえとる', 'deshime-toru', 'deshimeetoru'],
  };
  const failures = [];
  let count = 0;
  for (const note of deck.elementos.filter(n => n.Kanji)) {
    const fields = {
      val: note['Datos de validación'], acc: note['Respuestas aceptadas'],
      on: note["On'yomi"], kun: note["Kun'yomi"],
      r1: note['Lectura objetivo'], r2: note['Lectura objetivo 2'],
    };
    document.getElementById = id => ({ textContent: fields[id.slice(3)] || '' });
    const d = KZ.readData({ getAttribute() { return null; } });
    for (const slot of [1, 2]) {
      const raw = fields['r' + slot];
      if (!raw) continue;
      count++;
      const target = raw.replace(/[()]/g, '');
      for (const input of new Set([target, ...Object.keys(d.validReadings), ...(variants[note.Kanji] || [])])) {
        const r = KZ.evalReading(input, d, slot);
        if (r.status !== (input === target ? 'correct' : 'warn'))
          failures.push([note.Kanji, target, input, r.status]);
      }
    }
  }
  delete document.getElementById;
  assert.deepEqual(failures, []);
  assert.equal(count, 2636);
});

test('audio: la lectura exacta tiene prioridad incluso en la segunda tarjeta', () => {
  const { elementos } = require('../dist/kanji-es.json');
  for (const [kanji, suffix, word] of [['出', '', '外出'], ['決', '', '解決'], ['恵', ' 2', '恵む'], ['好', ' 2', '好き']]) {
    const note = elementos.find(n => n.Kanji === kanji);
    const example = note['Ejemplos de vocabulario' + suffix].split('</li>').find(li => li.includes('>' + word + '<'));
    const file = example.match(/<audio [^>]*src="([^"]+)"/)[1];
    assert.equal(note['Audio lectura' + suffix], '[sound:' + file + ']', kanji);
  }
});

test('componentes: palabras cotidianas y nombres anteriores', () => {
  const { elementos } = require('../dist/kanji-es.json');
  for (const [ch, name, old] of [['云', 'nube', 'nubecilla'], ['幺', 'hilo', 'hilillo'], ['隹', 'pájaro', 'pajarito']]) {
    const note = elementos.find(n => n.Componente === ch);
    assert.equal(note.Nombre, name);
    const data = meaningData(KZ._.splitList(note['Respuestas aceptadas']));
    for (const answer of [name, old, KZ._.stripAccents(name)]) assert.equal(KZ.evalMeaning(answer, data).status, 'correct');
  }
});

test('orden inicial: como máximo 20 parejas parecidas a seis posiciones o menos', () => {
  const { elementos, orden } = require('../dist/kanji-es.json');
  const positions = new Map(orden.map((k, i) => [k, i]));
  const pairs = new Set();
  for (const note of elementos.filter(n => n.Kanji)) {
    for (const { k } of JSON.parse(note['Datos de validación']).sim) {
      if (Math.abs(positions.get(k) - positions.get(note.Kanji)) <= 6)
        pairs.add([k, note.Kanji].sort().join(''));
    }
  }
  assert.ok(pairs.size <= 20, [...pairs].join(' '));
});

test('respuestas breves: pares revisados, alternativas anteriores y límites', () => {
  const { elementos } = require('../dist/kanji-es.json');
  for (const [key, answers, wrong] of [
    ['用', ['uso', 'usar', 'utilizar'], 'usuario'],
    ['使', ['uso', 'usar', 'utilizacion'], 'usado'],
    ['以', ['desde', 'a partir de', 'por medio de'], 'a partir'],
    ['方', ['manera', 'forma', 'modo'], 'formar'],
    ['挨', ['saludar', 'saludo'], 'salud'],
    ['拶', ['saludar', 'saludo'], 'salud'],
    ['払', ['pagar', 'pago'], 'pagado'],
    ['尗', ['chico', 'nino', 'pequenin'], 'chica'],
  ]) {
    const note = elementos.find(n => (n.Kanji || n.Componente) === key);
    if (key === '以') assert.equal(note['Significado principal'], 'desde');
    const data = meaningData(KZ._.splitList(note['Respuestas aceptadas']));
    for (const answer of answers) assert.equal(KZ.evalMeaning(answer, data).status, 'correct', key + answer);
    assert.notEqual(KZ.evalMeaning(wrong, data).status, 'correct', key + wrong);
  }
});

test('las palabras clave breves conservan las respuestas largas de 1.2', () => {
  const { elementos } = require('../dist/kanji-es.json');
  const principal = n => n.Kanji ? n['Significado principal'] : n.Nombre;
  const largas = elementos.filter(n => principal(n).trim().split(/\s+/).length >= 3);
  assert.ok(largas.length <= 17, largas.map(principal).join(', '));
  for (const [key, breve, anterior] of [
    ['立', 'de pie', 'ponerse de pie'],
    ['喝', 'reñir', 'reprender'],
    ['窯', 'horno cerámico', 'horno de cerámica'],
    ['悼', 'guardar duelo', 'llorar una pérdida'],
    ['践', 'aplicar', 'practicar'],
    ['帆', 'vela', 'vela de barco'],
    ['帰', 'regresar', 'regresar a casa'],
    ['錦', 'brocado', 'tejido con relieve'],
    ['丰', 'espigas', 'haz de espigas'],
    ['妾', 'dama', 'mujer de pie'],
  ]) {
    const note = elementos.find(n => (n.Kanji || n.Componente) === key);
    assert.equal(principal(note), breve);
    const data = meaningData(KZ._.splitList(note['Respuestas aceptadas']));
    if (note.Kanji) assert.ok(note['Mnemotecnia de significado'].toLowerCase().includes(breve), key);
    for (const answer of [breve, anterior, KZ._.stripAccents(breve)])
      assert.equal(KZ.evalMeaning(answer, data).status, 'correct', key + answer);
  }
});

test('lecturas: palabra completa y formas conjugadas avisan sin falsos positivos', () => {
  const { elementos } = require('../dist/kanji-es.json');
  function loadKanji(ch) {
    const note = elementos.find(n => n.Kanji === ch);
    const fields = {
      val: note['Datos de validación'], acc: note['Respuestas aceptadas'],
      on: note["On'yomi"], kun: note["Kun'yomi"],
      r1: note['Lectura objetivo'], r2: note['Lectura objetivo 2'],
    };
    document.getElementById = id => ({ textContent: fields[id.slice(3)] || '' });
    try { return KZ.readData({ getAttribute() { return null; } }); }
    finally { delete document.getElementById; }
  }
  for (const [ch, slot, warns, wrongs] of [
    ['語', 1, ['nihongo', 'にほんご', 'えいご', 'たんご'], ['りんご', 'しごと']],
    ['休', 1, ['きゅうけい', 'なつやすみ', 'きゅうじつ', 'やすみます', 'やすんだ'], ['きゅ']],
    ['休', 2, ['やすみます', 'やすんだ', 'やすみましょう', 'やすんでいる', 'なつやすみ'], ['やむ']],
    ['学', 1, ['だいがく', 'がくせい', 'がっこう'], ['かぐ']],
    ['電', 1, ['でんわ', 'でんしゃ', 'でんき'], ['てん']],
    ['日', 1, ['まいにち', 'にほん', 'にちようび', 'きょう'], ['に', 'ひと']],
    ['食', 1, ['しょくじ', 'たべます', 'たべた'], ['たべります']],
    ['食', 2, ['たべもの', 'たべます', 'たべた', 'たべながら', 'たべましょう', 'たべている', 'しょくじ'], ['ため', 'たべります']],
    ['見', 1, ['みます', 'みた', 'みている'], ['みった', 'みります']],
    ['帰', 2, ['かえった', 'かえります'], ['かえた', 'かえない']],
    ['切', 1, ['きった', 'きります'], ['きた', 'きて', 'きます']],
    ['知', 2, ['しった', 'しります'], ['した', 'しろ', 'します']],
    ['入', 2, ['はいった', 'はいります'], ['はいた']],
    ['滑', 2, ['すべった', 'すべります'], ['すべて']],
    ['着', 2, ['きます', 'きた', 'きている'], ['きった', 'きります']],
    ['居', 2, ['います', 'いた', 'いない'], ['いった', 'いります']],
    ['行', 1, ['りょこう', 'いきます', 'いった'], ['いいて', 'いいた']],
    ['行', 2, ['いきます', 'いった', 'いって', 'いっている'], ['いいて', 'いいた']],
    ['来', 2, ['きます', 'きた', 'きて', 'こない', 'きている'], ['くった', 'くれる']],
    ['互', 2, [], ['たがかった', 'たがく']],
    ['大', 1, ['だいがく', 'おおきく', 'おおきかった'], ['おうきい', 'いぬ']],
    ['大', 2, ['おおきな', 'おおきく', 'おおきかった', 'だいがく'], ['おうきい', 'いぬ']],
    ['火', 1, ['かじ', 'はなび', 'かようび'], ['かわ', 'なか', 'あか', 'カー']],
    ['木', 1, ['もくようび', 'なみき'], ['おおきい', 'えき']],
    ['人', 2, ['にほんじん', 'おとな', 'ひとり'], ['ひとつ']],
  ]) {
    const d = loadKanji(ch);
    const target = d['r' + slot].forms[d['r' + slot].forms.length - 1];
    for (const w of warns) {
      const r = KZ.evalReading(w, d, slot);
      assert.equal(r.status, 'warn', `${ch} slot ${slot}: esperaba warn para ${w}, dio ${r.status}`);
      assert.ok(!r.msg.includes(target), `${ch}: el aviso no debe revelar ${target}: ${r.msg}`);
    }
    for (const bad of wrongs) {
      const r = KZ.evalReading(bad, d, slot);
      assert.equal(r.status, 'wrong', `${ch} slot ${slot}: esperaba wrong para ${bad}, dio ${r.status}`);
    }
  }
});

test('significados: expresión más larga avisa sin falsos positivos ni negaciones', () => {
  const g = meaningData(['idioma', 'lengua', 'palabra'], { validReadings: { ご: 1 }, words: { にほんご: 1 } });
  assert.equal(KZ.evalMeaning('idioma japonés', g).status, 'warn');
  assert.equal(KZ.evalMeaning('el idioma japonés', g).status, 'warn');
  assert.equal(KZ.evalMeaning('にほんご', g).status, 'warn');
  assert.equal(KZ.evalMeaning('japonés', g).status, 'wrong');
  assert.equal(KZ.evalMeaning('esto no es un idioma', g).status, 'wrong');

  const h = meaningData(['descansar', 'descanso']);
  assert.equal(KZ.evalMeaning('día de descanso', h).status, 'warn');
  assert.equal(KZ.evalMeaning('no descansar', h).status, 'wrong');
  assert.equal(KZ.evalMeaning('sin descanso', h).status, 'wrong');
  assert.equal(KZ.evalMeaning('día sin descanso', h).status, 'wrong');

  const f = meaningData(['profundo', 'hondo']);
  assert.equal(KZ.evalMeaning('poco profundo', f).status, 'wrong');
  assert.equal(KZ.evalMeaning('mar profundo', f).status, 'warn');

  const sh = meaningData(['poco profundo', 'superficial']);
  assert.equal(KZ.evalMeaning('no es poco profundo', sh).status, 'wrong');
  assert.equal(KZ.evalMeaning('mar poco profundo', sh).status, 'warn');

  const comp = meaningData(['varita'], { isComp: true });
  const rc = KZ.evalMeaning('varita grande', comp);
  assert.equal(rc.status, 'warn');
  assert.match(rc.msg, /componente/);
  assert.doesNotMatch(rc.msg, /kanji/);

  const tea = meaningData(['té']);
  assert.equal(KZ.evalMeaning('té verde', tea).status, 'warn');
  assert.equal(KZ.evalMeaning('te verde', tea).status, 'warn');

  const p = meaningData(['pie', 'pierna']);
  assert.equal(KZ.evalMeaning('piedra', p).status, 'wrong');
  assert.equal(KZ.evalMeaning('pie izquierdo', p).status, 'warn');

  const n = meaningData(['no', 'negación']);
  assert.equal(KZ.evalMeaning('no saber', n).status, 'wrong');
  const un = meaningData(['uno', 'un', 'una']);
  assert.equal(KZ.evalMeaning('una casa', un).status, 'wrong');
  assert.equal(KZ.evalMeaning('un perro', un).status, 'wrong');
});
