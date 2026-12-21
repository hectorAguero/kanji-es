/* Kanji ES · validación de respuestas escritas dentro de la tarjeta (sin complementos).
 * Licencia: MIT. Pensado para Anki Desktop, AnkiDroid, AnkiMobile y AnkiWeb.
 *
 * Diseño:
 *  - La caja de respuesta es la nativa de Anki (marcador type: de la plantilla). Así la persistencia
 *    anverso→reverso y Enter→mostrar respuesta funcionan en cada plataforma. Si este script
 *    fallase, Anki sigue mostrando su comparación nativa (alternativa funcional).
 *  - Si la plataforma no genera ninguna caja (AnkiWeb), el script crea la suya.
 *  - En el reverso se reevalúa la respuesta con reglas propias (sinónimos, tildes, kana/rōmaji…).
 *  - La calificación automática solo se usa donde la plataforma la expone: pycmd (Desktop) y
 *    buttonAnswerEase1..4 (AnkiDroid). En el resto, se indica qué botón pulsar.
 */
(function () {
  'use strict';

  var KZ = {};

  /* ---------------- Normalización de texto ---------------- */

  var ARTICLES = /^(el|la|los|las|un|una|unos|unas|lo)\s+/;

  function nfkc(s) { return (s || '').normalize ? (s || '').normalize('NFKC') : (s || ''); }

  function normMeaning(s) {
    s = nfkc(s).toLowerCase().replace(/[​ ]/g, ' ');
    s = s.replace(/[.,;:!?¡¿"'«»()\[\]{}…]/g, ' ').replace(/\s+/g, ' ').trim();
    return s.replace(ARTICLES, '');
  }

  function stripAccents(s) {
    return s.normalize('NFD').replace(/n\u0303/g, '\u00f1').replace(/N\u0303/g, '\u00d1').replace(/[\u0300-\u036f]/g, '');
  }

  // Sin ninguna marca: tildes, diéresis y la virgulilla de la ñ (montana = montaña).
  function noMarks(s) { return s.normalize('NFD').replace(/[\u0300-\u036f]/g, ''); }

  function damerau1(a, b) {
    // ¿distancia Damerau-Levenshtein <= 1?
    if (a === b) return true;
    var la = a.length, lb = b.length;
    if (Math.abs(la - lb) > 1) return false;
    var i = 0;
    while (i < la && i < lb && a[i] === b[i]) i++;
    if (la === lb) {
      if (a.slice(i + 1) === b.slice(i + 1)) return true; // sustitución
      return a[i] === b[i + 1] && a[i + 1] === b[i] && a.slice(i + 2) === b.slice(i + 2); // transposición
    }
    return la > lb ? a.slice(i + 1) === b.slice(i) : a.slice(i) === b.slice(i + 1);
  }

  function splitList(s) {
    return (s || '').replace(/<[^>]*>/g, ' ').split(/[;,、\n]/).map(function (x) { return x.trim(); })
      .filter(function (x) { return x; });
  }

  /* ---------------- Rōmaji → kana (convenciones de los IME japoneses) ---------------- */

  var R = {
    a: 'あ', i: 'い', u: 'う', e: 'え', o: 'お',
    ka: 'か', ki: 'き', ku: 'く', ke: 'け', ko: 'こ', ga: 'が', gi: 'ぎ', gu: 'ぐ', ge: 'げ', go: 'ご',
    sa: 'さ', si: 'し', shi: 'し', su: 'す', se: 'せ', so: 'そ', za: 'ざ', zi: 'じ', ji: 'じ', zu: 'ず', ze: 'ぜ', zo: 'ぞ',
    ta: 'た', ti: 'ち', chi: 'ち', tu: 'つ', tsu: 'つ', te: 'て', to: 'と', da: 'だ', di: 'ぢ', du: 'づ', dzu: 'づ', de: 'で', do: 'ど',
    na: 'な', ni: 'に', nu: 'ぬ', ne: 'ね', no: 'の',
    ha: 'は', hi: 'ひ', hu: 'ふ', fu: 'ふ', he: 'へ', ho: 'ほ', ba: 'ば', bi: 'び', bu: 'ぶ', be: 'べ', bo: 'ぼ',
    pa: 'ぱ', pi: 'ぴ', pu: 'ぷ', pe: 'ぺ', po: 'ぽ',
    ma: 'ま', mi: 'み', mu: 'む', me: 'め', mo: 'も', ya: 'や', yu: 'ゆ', yo: 'よ',
    ra: 'ら', ri: 'り', ru: 'る', re: 'れ', ro: 'ろ',
    wa: 'わ', wi: 'うぃ', we: 'うぇ', wo: 'を', "n'": 'ん',
    kya: 'きゃ', kyu: 'きゅ', kyo: 'きょ', gya: 'ぎゃ', gyu: 'ぎゅ', gyo: 'ぎょ',
    sha: 'しゃ', shu: 'しゅ', she: 'しぇ', sho: 'しょ', sya: 'しゃ', syu: 'しゅ', syo: 'しょ',
    ja: 'じゃ', ju: 'じゅ', je: 'じぇ', jo: 'じょ', zya: 'じゃ', zyu: 'じゅ', zyo: 'じょ', jya: 'じゃ', jyu: 'じゅ', jyo: 'じょ',
    cha: 'ちゃ', chu: 'ちゅ', che: 'ちぇ', cho: 'ちょ', tya: 'ちゃ', tyu: 'ちゅ', tyo: 'ちょ', cya: 'ちゃ', cyu: 'ちゅ', cyo: 'ちょ',
    dya: 'ぢゃ', dyu: 'ぢゅ', dyo: 'ぢょ', nya: 'にゃ', nyu: 'にゅ', nyo: 'にょ', hya: 'ひゃ', hyu: 'ひゅ', hyo: 'ひょ',
    bya: 'びゃ', byu: 'びゅ', byo: 'びょ', pya: 'ぴゃ', pyu: 'ぴゅ', pyo: 'ぴょ', mya: 'みゃ', myu: 'みゅ', myo: 'みょ',
    rya: 'りゃ', ryu: 'りゅ', ryo: 'りょ', fa: 'ふぁ', fi: 'ふぃ', fe: 'ふぇ', fo: 'ふぉ',
    // Pequeñas: x… y l… como en los IME
    xa: 'ぁ', xi: 'ぃ', xu: 'ぅ', xe: 'ぇ', xo: 'ぉ', la: 'ぁ', li: 'ぃ', lu: 'ぅ', le: 'ぇ', lo: 'ぉ',
    xya: 'ゃ', xyu: 'ゅ', xyo: 'ょ', lya: 'ゃ', lyu: 'ゅ', lyo: 'ょ', xtu: 'っ', xtsu: 'っ', ltu: 'っ', ltsu: 'っ',
    '-': 'ー'
  };

  // final=true: una «n» o «nn» al final se convierte en ん (al comprobar la respuesta).
  // final=false (mientras se escribe): se dejan sin convertir porque pueden empezar una sílaba.
  function romajiToKana(input, final) {
    var edges = /^(-*)([\s\S]*?)(-*)$/.exec(input);
    if (edges[1] || edges[3]) return edges[1] + romajiToKana(edges[2], final) + edges[3];
    var s = input.toLowerCase();
    var out = '', i = 0;
    while (i < s.length) {
      var c = s[i];
      if (!/[a-z'\-]/.test(c)) { out += c; i++; continue; }
      // Consonante doble → っ (salvo n)
      if (i + 1 < s.length && c === s[i + 1] && /[bcdfghjklmpqrstvwxyz]/.test(c)) { out += 'っ'; i++; continue; }
      if (c === 't' && s[i + 1] === 'c' && s[i + 2] === 'h') { out += 'っ'; i++; continue; } // matcha
      if (c === 'n') {
        var nx = s[i + 1];
        if (nx === undefined) { if (final) { out += 'ん'; i++; continue; } out += 'n'; i++; continue; }
        if (/[bcdfghjklmpqrstvwxz]/.test(nx)) { out += 'ん'; i++; continue; } // n + consonante → ん
        if (nx === 'n') {
          var after = s[i + 2];
          if (after === undefined && !final) { out += 'nn'; i += 2; continue; } // aún no se sabe
          out += 'ん';
          i += (after !== undefined && /[aiueoy]/.test(after)) ? 1 : 2; // konnichiha → こんにちは
          continue;
        }
      }
      var hit = false;
      for (var len = 4; len >= 1; len--) {
        var chunk = s.substr(i, len);
        if (chunk.length === len && R.hasOwnProperty(chunk)) { out += R[chunk]; i += len; hit = true; break; }
      }
      if (hit) continue;
      out += c; i++; // incompleto: se deja tal cual
    }
    return out;
  }

  function kataToHira(s) {
    return s.replace(/[ァ-ヶ]/g, function (c) { return String.fromCharCode(c.charCodeAt(0) - 0x60); });
  }

  // Vocales largas ambiguas: ō puede ser おう u おお; ー tras fila o, おう u おお; tras fila e, えい o ええ.
  var ROW = {};
  'あかさたなはまやらわがざだばぱぁゃ'.split('').forEach(function (k) { ROW[k] = ['あ']; });
  'いきしちにひみりぎじぢびぴぃ'.split('').forEach(function (k) { ROW[k] = ['い']; });
  'うくすつぬふむゆるぐずづぶぷぅゅ'.split('').forEach(function (k) { ROW[k] = ['う']; });
  'えけせてねへめれげぜでべぺぇ'.split('').forEach(function (k) { ROW[k] = ['い', 'え']; });
  'おこそとのほもよろをごぞどぼぽぉょ'.split('').forEach(function (k) { ROW[k] = ['う', 'お']; });
  var MACRON = { 'ā': ['aa'], 'ī': ['ii'], 'ū': ['uu'], 'ē': ['ei', 'ee'], 'ō': ['ou', 'oo'],
    'â': ['aa'], 'î': ['ii'], 'û': ['uu'], 'ê': ['ei', 'ee'], 'ô': ['ou', 'oo'] };

  function expand(list, re, alts) {
    var out = [];
    list.forEach(function (s) {
      var m = s.match(re);
      if (!m) { out.push(s); return; }
      alts(m).forEach(function (rep) { out.push(s.slice(0, m.index) + rep + s.slice(m.index + m[0].length)); });
    });
    return out;
  }

  // Todas las lecturas posibles de lo tecleado (normalmente una sola).
  function readingCandidates(s, final) {
    // Guiones de afijo en los extremos (-bi, ao-) fuera; un ー final es vocal larga (カー ≠ か).
    s = nfkc(s).toLowerCase().replace(/\s+/g, '').replace(/[.()（）・‐‑‒–—]/g, '').replace(/^[-ー]+|-+$/g, '');
    var list = [s];
    for (var guard = 0; guard < 6 && /[āīūēōâîûêô]/.test(list[0]); guard++)
      list = expand(list, /[āīūēōâîûêô]/, function (m) { return MACRON[m[0]]; });
    list = list.map(function (x) { return kataToHira(romajiToKana(x, final !== false)); });
    for (guard = 0; guard < 6 && /.ー/.test(list[0]); guard++)
      list = expand(list, /(.)ー/, function (m) { return (ROW[m[1]] || ['ー']).map(function (v) { return m[1] + v; }); });
    var seen = {};
    return list.filter(function (x) { if (seen[x]) return false; seen[x] = 1; return true; }).slice(0, 16);
  }

  function normReading(s, final) { return readingCandidates(s, final)[0]; }

  function isKanaOnly(s) { return /^[ぁ-ゖー]+$/.test(s); }

  var OKU = /^([^(.（]+)[.(（]([^)）]*)[)）]?$/;
  // Solo los objetivos con okurigana explícito necesitan completarse.
  // あお es una respuesta completa aunque el diccionario también incluya あお(い).
  function readingForms(raw) {
    var t = kataToHira(nfkc(raw)).replace(/\s+/g, '').replace(/[-‐]/g, '');
    var m = t.match(OKU);
    return m ? [m[1], m[1] + m[2]] : [t];
  }

  function allReadingForms(list) {
    var out = {};
    list.forEach(function (r) {
      readingForms(r).forEach(function (f) {
        out[f] = 1;
        // Compara ダース, だあす y daasu con la misma expansión que usa la entrada.
        if (f.indexOf('ー') >= 0) readingCandidates(f, true).forEach(function (v) { out[v] = 1; });
      });
    });
    return out;
  }

  function anyIn(cands, arr) { for (var i = 0; i < cands.length; i++) if (arr.indexOf(cands[i]) >= 0) return true; return false; }
  function anyKey(cands, obj) { for (var i = 0; i < cands.length; i++) if (obj[cands[i]]) return true; return false; }

  /* ---------------- Evaluación ---------------- */

  // Devuelve {status: 'correct'|'wrong'|'warn'|'empty', msg (anverso), msgBack (reverso)}.
  // 'warn' = no se penaliza: en el anverso deja reintentar; en el reverso no hay calificación automática.
  KZ.evalMeaning = function (typed, d) {
    var u = normMeaning(typed);
    if (!u) return { status: 'empty', msg: 'Escribe una respuesta.' };
    var acc = d.accepted.concat(d.personal);
    var i, a;
    for (i = 0; i < acc.length; i++) if (normMeaning(acc[i]) === u) return { status: 'correct' };
    // Las tildes nunca se exigen (río = rio, año = ano, árbol = arbol = arból): se compara sin ellas.
    var us = noMarks(u);
    for (i = 0; i < acc.length; i++) {
      if (noMarks(normMeaning(acc[i])) === us) return { status: 'correct' };
    }
    // ¿Es el significado de un kanji parecido?
    var sim = d.similar || [];
    for (i = 0; i < sim.length; i++) {
      for (var j = 0; j < sim[i].acc.length; j++) {
        if (noMarks(normMeaning(sim[i].acc[j])) === us)
          return { status: 'wrong', msgBack: '«' + typed.trim() + '» es ' + sim[i].k + '. Fíjate en la diferencia.' };
      }
    }
    // ¿Ha escrito una lectura japonesa? (d.words exige kana para no chocar con español en rōmaji.)
    var rc = readingCandidates(typed, true);
    if (anyKey(rc, d.validReadings) || (d.words && isKanaOnly(kataToHira(nfkc(typed).replace(/\s+/g, ''))) && anyKey(rc, d.words)))
      return { status: 'warn', msg: 'Eso es una lectura. Aquí se pide el significado en español.',
        msgBack: 'Escribiste una lectura; se pedía el significado.' };
    // ¿Posible errata en una palabra larga? No se da por buena: se avisa.
    for (i = 0; i < acc.length; i++) {
      a = noMarks(normMeaning(acc[i]));
      if (a.length >= 7 && damerau1(us, a))
        return { status: 'warn', typo: true, msg: 'Casi: revisa la ortografía.',
          msgBack: '¿Errata? Se esperaba «' + acc[i] + '». Decide tú si cuenta.' };
    }
    // ¿Ha escrito una expresión más larga que ya contiene el significado?
    var NEGS = /(?:^|\s)(no|sin|ni|nunca|jamas|poco|menos|nada|anti)(?:\s|$)/;
    var STOP = /^(a|al|asi|aun|con|de|del|el|en|es|eso|ex|la|las|lo|los|ma|mas|mi|muy|ni|no|nos|o|por|que|se|si|sin|su|sub|sus|tal|tu|un|una|y|ya)$/;
    if (us.indexOf(' ') >= 0) {
      var padded = ' ' + us + ' ';
      var item = d.isComp ? 'este componente' : 'este kanji';
      for (i = 0; i < acc.length; i++) {
        a = noMarks(normMeaning(acc[i]));
        if (a.length < 2 || STOP.test(a)) continue;
        var idx = padded.indexOf(' ' + a + ' ');
        if (idx >= 0) {
          var rest = padded.slice(0, idx) + ' ' + padded.slice(idx + a.length + 2);
          if (NEGS.test(rest)) continue;
          return { status: 'warn',
            msg: 'Escribiste una expresión más larga. Aquí se pide solo el significado de ' + item + '.',
            msgBack: 'Tu respuesta incluye el significado; aquí se pedía solo el de ' + item + '.' };
        }
      }
    }
    return { status: 'wrong' };
  };

  var I_ADJ = /^(く|くて|くない|くなかった|かった|かったら|ければ|さ|そう|すぎる)$/;
  var ICHI_SUF = /^(|ます|ました|ません|ませんでした|ましょう|たい|たくない|ながら|た|て|ている|てる|ていた|てた|ない|なかった|よう|られる|させる|れば|ろ|よ)$/;
  var GODAN = {
    う: ['わ', 'い', 'え', 'お', 'った', 'って'],
    く: ['か', 'き', 'け', 'こ', 'いた', 'いて'],
    ぐ: ['が', 'ぎ', 'げ', 'ご', 'いだ', 'いで'],
    す: ['さ', 'し', 'せ', 'そ', 'した', 'して'],
    つ: ['た', 'ち', 'て', 'と', 'った', 'って'],
    ぬ: ['な', 'に', 'ね', 'の', 'んだ', 'んで'],
    ぶ: ['ば', 'び', 'べ', 'ぼ', 'んだ', 'んで'],
    む: ['ま', 'み', 'め', 'も', 'んだ', 'んで'],
    る: ['ら', 'り', 'れ', 'ろ', 'った', 'って']
  };
  var MASU_SUF = /^(|ます|ました|ません|ませんでした|ましょう|たい|たくない|ながら)$/;
  var NAI_SUF = /^(ない|なかった|れる|せる)$/;
  var TE_CONT = /^(|いる|る|いた|た)$/;
  var KURU_SUF = /^(きます|きました|きません|きませんでした|きましょう|きたい|きたくない|きながら|きた|きて|きている|きてる|きていた|きてた|こない|こなかった|こられる|こさせる|こよう|くれば|こい)$/;

  function isInflection(cands, full, cls) {
    if (!cls || full.length < 2) return false;
    if (cls === 'vk') {
      var kbase = full.slice(0, -2); // quita «くる» (来 es el único objetivo vk)
      return cands.some(function (c) {
        return c.indexOf(kbase) === 0 && KURU_SUF.test(c.slice(kbase.length));
      });
    }
    var base = full.slice(0, -1), last = full.slice(-1), g = GODAN[last];
    return cands.some(function (c) {
      if (c.indexOf(base) !== 0) return false;
      var suf = c.slice(base.length);
      if (cls === 'ai') return last === 'い' && I_ADJ.test(suf);
      if (cls === 'v1') return last === 'る' && ICHI_SUF.test(suf);
      if ((cls === 'v5' || cls === 'v5s' || cls === 'v5u') && g) {
        var ta = cls === 'v5s' ? 'った' : (cls === 'v5u' ? 'うた' : g[4]);
        var te = cls === 'v5s' ? 'って' : (cls === 'v5u' ? 'うて' : g[5]);
        if (suf === ta) return true;
        if (suf.indexOf(te) === 0 && TE_CONT.test(suf.slice(te.length))) return true;
        if (suf.indexOf(g[1]) === 0 && MASU_SUF.test(suf.slice(g[1].length))) return true;
        if (suf.indexOf(g[0]) === 0 && NAI_SUF.test(suf.slice(g[0].length))) return true;
        if (suf === g[2] + 'ば' || suf === g[2] + 'る' || suf === g[3] + 'う') return true;
      }
      return false;
    });
  }

  function typeLabel(t) { return t === 'on' ? "on'yomi" : "kun'yomi"; }

  KZ.evalReading = function (typed, d, slot) {
    var raw = (typed || '').trim();
    if (!raw) return { status: 'empty', msg: 'Escribe una respuesta.' };
    var target = d['r' + slot], other = d['r' + (slot === 1 ? 2 : 1)];
    var cands = readingCandidates(raw, true);
    var label = typeLabel(target.type);
    var ask = other || target.type === 'on' ? ' (' + label + ')' : '';
    // ¿Ha escrito el significado? (antes o después de convertir a kana)
    var meaningSeen = false, rawNorm = stripAccents(normMeaning(raw));
    var meanings = d.accepted.concat(d.personal);
    for (var i = 0; i < meanings.length; i++) {
      var m = normMeaning(meanings[i]);
      var mc = m.replace(/\s+/g, '');
      if (stripAccents(m) === rawNorm || stripAccents(raw.toLowerCase().replace(/\s+/g, '')) === stripAccents(kataToHira(romajiToKana(mc, true))) ||
          anyIn(cands, [kataToHira(romajiToKana(stripAccents(mc), true)), kataToHira(romajiToKana(mc, true))]))
        meaningSeen = true;
    }
    var full = target.forms[target.forms.length - 1];
    if (cands.indexOf(full) >= 0) return { status: 'correct' };
    if (anyIn(cands, target.forms))
      return { status: 'warn', msg: 'Falta el okurigana. Escribe la palabra completa.',
        msgBack: 'Solo la raíz; se pedía la palabra completa.' };
    if (meaningSeen)
      return { status: 'warn', msg: 'Eso es el significado. Aquí se pide la lectura.',
        msgBack: 'Escribiste el significado; se pedía la lectura.' };
    if (!cands.some(isKanaOnly))
      return { status: 'warn', msg: 'Escribe la lectura en kana o en rōmaji.', msgBack: 'La respuesta no es una lectura en kana.' };
    if (other && anyIn(cands, other.forms))
      return { status: 'warn', msg: 'Es correcta, pero en esta tarjeta se pide la ' + label + '.',
        msgBack: 'Es la otra lectura objetivo; aquí se pedía la ' + label + '.' };
    var stem = target.forms[0];
    if (stem !== full && cands.some(function (c) { return c.indexOf(stem) === 0 && d.validReadings[c]; }))
      return { status: 'warn', msg: 'Es otra forma de la misma palabra. Prueba con la forma que se pide.',
        msgBack: 'Otra forma de la misma palabra; se pedía «' + full + '».' };
    if (!anyKey(cands, d.baseReadings || d.validReadings) && anyIn(cands, d.variants || []))
      return { status: 'warn', msg: 'Esa forma solo aparece en compuestos o derivados. Aquí se pide la lectura base' + ask + '.',
        msgBack: 'Es una forma de compuesto o derivado de una lectura de este kanji, no la que se pedía.' };
    if (target.type === 'kun' && stem === full && cands.some(function (c) {
      return c.indexOf(stem) === 0 && d.validReadings[c];
    })) return { status: 'warn', msg: 'Es una lectura válida. Aquí se pide otra forma.',
      msgBack: 'Es una lectura válida, pero se pedía otra forma.' };
    if (anyKey(cands, d.validReadings))
      return { status: 'warn', msg: ask ? 'Es una lectura válida de este kanji, pero aquí se pide otra' + ask + '.'
        : 'Es una lectura válida de este kanji, pero no la que pide esta tarjeta.',
        msgBack: 'Es una lectura válida, pero no la que se pedía.' };
    if (stem !== full && isInflection(cands, full, target.cls))
      return { status: 'warn', msg: 'Es otra forma de la misma palabra. Prueba con la forma que se pide.',
        msgBack: 'Otra forma de la misma palabra; se pedía «' + full + '».' };
    if (other && other.cls && isInflection(cands, other.forms[other.forms.length - 1], other.cls))
      return { status: 'warn', msg: 'Es una forma de la otra lectura objetivo, pero en esta tarjeta se pide la ' + label + '.',
        msgBack: 'Es una forma de la otra lectura objetivo; aquí se pedía la ' + label + '.' };
    if (d.words && anyKey(cands, d.words))
      return { status: 'warn',
        msg: ask ? 'Escribiste una palabra completa. Aquí se pide solo la lectura de este kanji' + ask + '.'
          : 'Escribiste una palabra completa. Aquí se pide solo la lectura de este kanji.',
        msgBack: 'Escribiste una palabra completa; aquí se pedía solo la lectura de este kanji.' };
    return { status: 'wrong' };
  };

  /* ---------------- Datos de la tarjeta ---------------- */

  function txt(id) { var e = document.getElementById(id); return e ? e.textContent : ''; }

  KZ.readData = function (root) {
    var v = {}, ve = document.getElementById('kz-val');
    var vtxt = ve ? ((ve.getAttribute && ve.getAttribute('data-v')) || ve.textContent || '') : '';
    try { v = JSON.parse(vtxt || '{}'); } catch (e) { v = {}; }
    var on = splitList(txt('kz-on')), kun = splitList(txt('kz-kun'));
    var d = {
      kind: root.getAttribute('data-card'),
      isComp: !!(root.classList && root.classList.contains('kz-comp')),
      slot: parseInt(root.getAttribute('data-slot') || '1', 10),
      accepted: splitList(txt('kz-acc')),
      personal: splitList(txt('kz-pers')),
      similar: v.sim || [],
      ambig: v.ambig || []
    };
    var valid = allReadingForms(on.concat(kun));
    d.baseReadings = allReadingForms(on.concat(kun));
    d.variants = v.variants || [];
    (v.variants || []).forEach(function (x) { valid[x] = 1; });
    d.validReadings = valid;
    var words = {};
    (v.w ? v.w.split(' ') : []).forEach(function (w) {
      if (!w) return;
      words[w] = 1;
      if (w.indexOf('ー') >= 0) readingCandidates(w, true).forEach(function (x) { words[x] = 1; });
    });
    d.words = words;
    var types = v.types || [], classes = v.c || [];
    var t1 = txt('kz-r1').trim(), t2 = txt('kz-r2').trim();
    if (t1) d.r1 = { forms: readingForms(t1), type: types[0] || 'on', cls: classes[0] || '' };
    if (t2) d.r2 = { forms: readingForms(t2), type: types[1] || 'kun', cls: classes[1] || '' };
    return d;
  };

  /* ---------------- Persistencia anverso → reverso ---------------- */

  var SKEY = 'kanjiES.answer';
  function save(obj) {
    window.__kanjiES = obj;
    try { sessionStorage.setItem(SKEY, JSON.stringify(obj)); } catch (e) { /* sin sessionStorage */ }
  }
  function load() {
    var w = window.__kanjiES;
    if (w) return w;
    try { return JSON.parse(sessionStorage.getItem(SKEY) || 'null'); } catch (e) { return null; }
  }

  // Texto tecleado según la comparación nativa de Anki (#typeans en el reverso).
  KZ.parseTypeans = function (el) {
    if (!el) return null;
    var out = '', node;
    for (var i = 0; i < el.childNodes.length; i++) {
      node = el.childNodes[i];
      if (node.id === 'typearrow') break;
      if (node.nodeType === 1 && node.classList &&
          (node.classList.contains('typeGood') || node.classList.contains('typeBad'))) out += node.textContent;
    }
    return out;
  };

  /* ---------------- Plataforma y calificación ---------------- */

  function platform() {
    var cls = (document.documentElement.className + ' ' + document.body.className).toLowerCase();
    // Anki añade la plataforma como clase (.android, .iphone, .ipad…); AnkiWeb no.
    if (typeof window.buttonAnswerEase1 === 'function' || typeof window.AnkiDroidJS !== 'undefined' ||
        /(^|\s)android(\s|$)/.test(cls)) return 'android';
    if (/(^|\s)(iphone|ipad)(\s|$)/.test(cls)) return 'ios';
    if (typeof window.pycmd === 'function') return 'desktop';
    return 'web';
  }

  function canGrade(p) {
    return (p === 'desktop' && typeof window.pycmd === 'function') ||
      (p === 'android' && typeof window.buttonAnswerEase1 === 'function');
  }

  function grade(ease) {
    try {
      if (typeof window.buttonAnswerEase1 === 'function') { window['buttonAnswerEase' + ease](); return; }
      if (typeof window.pycmd === 'function') window.pycmd('ease' + ease);
    } catch (e) { /* la calificación manual sigue disponible */ }
  }

  /* ---------------- Teclado (un único manejador global) ---------------- */

  // El manejador vive mientras dure la sesión de repaso, así que solo actúa sobre la tarjeta
  // Kanji ES que está en pantalla. En las tarjetas de otros mazos no hace nada.
  function onKey(ev) {
    var st = window.__kanjiESState;
    if (!st || !st.root || !document.body.contains(st.root) || !ev.target || !st.root.contains(ev.target)) return;
    if (ev.repeat && (ev.key === 'Enter' || ev.key === ' ')) { ev.preventDefault(); ev.stopPropagation(); return; }
    if (st.side === 'front' && ev.target.id === 'typeans') {
      if (ev.key === 'Enter' && !ev.isComposing) st.onEnter(ev);
      return;
    }
    if (st.side === 'back' && ev.target.id === 'kz-trap') {
      var k = ev.key;
      if (ev.ctrlKey || ev.metaKey || ev.altKey) { ev.target.blur(); return; }
      var scroll = { ArrowDown: 60, ArrowUp: -60, PageDown: 0.85, PageUp: -0.85 };
      if (k === 'Enter' || k === ' ') { ev.preventDefault(); grade(1); }
      else if (/^[1-4]$/.test(k)) { ev.preventDefault(); grade(parseInt(k, 10)); }
      else if (k === 'e' || k === 'E') { ev.preventDefault(); if (typeof window.pycmd === 'function') window.pycmd('edit'); }
      else if (scroll.hasOwnProperty(k)) {
        ev.preventDefault();
        var dy = Math.abs(scroll[k]) < 1 ? scroll[k] * window.innerHeight : scroll[k];
        window.scrollBy(0, dy);
      } else if (k === 'Tab' || k === 'Escape' || (k.length === 1 && !ev.ctrlKey && !ev.metaKey)) {
        ev.target.blur(); // devuelve los atajos nativos de Anki
      }
    }
  }
  if (!window.__kanjiESKeys) {
    window.__kanjiESKeys = true;
    document.addEventListener('keydown', onKey, true);
  }

  /* ---------------- Anverso ---------------- */

  function shake(el) {
    if (!el) return;
    el.classList.remove('kz-shake');
    void el.offsetWidth;
    el.classList.add('kz-shake');
  }

  function setRType(d) {
    var els = document.querySelectorAll('.kz-rtype');
    var r = d['r' + d.slot];
    if (!r) return;
    // Forma y prefijo, no solo color: on = etiqueta sólida 音, kun = contorno 訓.
    for (var i = 0; i < els.length; i++) {
      els[i].textContent = (r.type === 'on' ? '音 ' : '訓 ') + typeLabel(r.type);
      els[i].classList.add(r.type === 'on' ? 'kz-on' : 'kz-kun');
    }
    var hints = document.querySelectorAll('.kz-rhint');
    for (i = 0; i < hints.length; i++)
      hints[i].textContent = r.type === 'on' ? "On'yomi: lectura de origen chino, habitual en compuestos."
        : "Kun'yomi: lectura japonesa, habitual sola o con okurigana.";
  }

  KZ.front = function () {
    var root = document.getElementById('kz');
    if (!root) return;
    var d = KZ.readData(root);
    var msg = document.getElementById('kz-msg');
    var key = root.getAttribute('data-key');
    var isReading = d.kind === 'reading';
    var lastWarn = null;
    root.classList.add('kz-js');
    setRType(d);
    save({ key: key, value: '' });

    var input = document.getElementById('typeans');
    if (!input && platform() === 'web') {
      // AnkiWeb no genera la caja de respuesta: se crea una propia.
      var box = root.querySelector('.kz-input');
      if (box) {
        input = document.createElement('input');
        input.type = 'text';
        input.id = 'typeans';
        input.className = 'kz-own-input';
        box.appendChild(input);
        root.classList.add('kz-own');
      }
    }

    if (input && input.tagName === 'INPUT') {
      input.setAttribute('autocomplete', 'off');
      input.setAttribute('autocorrect', 'off');
      input.setAttribute('autocapitalize', 'off');
      input.setAttribute('spellcheck', 'false');
      input.setAttribute('lang', isReading ? 'ja' : 'es');
      input.setAttribute('placeholder', isReading ? 'かな / rōmaji'
        : root.classList.contains('kz-comp') ? 'Nombre del componente' : 'Significado en español');
      var composing = false;
      input.addEventListener('compositionstart', function () { composing = true; });
      input.addEventListener('compositionend', function () { composing = false; });
      input.addEventListener('input', function () {
        if (isReading && !composing && /[a-zA-Z]/.test(input.value)) {
          var conv = romajiToKana(input.value, false);
          if (conv !== input.value) input.value = conv;
        }
        lastWarn = null;
        if (msg) { msg.textContent = ''; msg.className = 'kz-msg'; }
        save({ key: key, value: input.value });
      });
    } else {
      // AnkiDroid/AnkiMobile con la caja fuera de la tarjeta: la evaluación se hace igualmente en el reverso.
      root.classList.add('kz-native-box');
    }

    window.__kanjiESState = {
      side: 'front',
      root: root,
      onEnter: function (ev) {
        if (isReading && /[a-zA-Z]/.test(input.value)) input.value = romajiToKana(input.value, true);
        var r = isReading ? KZ.evalReading(input.value, d, d.slot) : KZ.evalMeaning(input.value, d);
        save({ key: key, value: input.value });
        var blocked = r.status === 'empty' || (r.status === 'warn' && input.value !== lastWarn);
        if (blocked) {
          ev.preventDefault();
          ev.stopPropagation();
          if (r.status === 'warn') lastWarn = input.value; // si repite la misma respuesta, se envía
          if (msg) {
            msg.textContent = (r.msg || '') + (r.status === 'warn' ? ' (Enter otra vez para enviarla igualmente)' : '');
            msg.className = 'kz-msg kz-msg-warn';
          }
          shake(input);
          return;
        }
        if (input.className === 'kz-own-input' && msg) {
          msg.textContent = 'Pulsa «Mostrar respuesta».';
          msg.className = 'kz-msg';
        }
      }
    };
  };

  /* ---------------- Reverso ---------------- */

  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; });
  }

  KZ.back = function () {
    var root = document.getElementById('kz');
    if (!root) return;
    var d = KZ.readData(root);
    var key = root.getAttribute('data-key');
    var typeEl = document.getElementById('typeans');
    var stored = load();
    var typed = KZ.parseTypeans(typeEl && typeEl.tagName !== 'INPUT' ? typeEl : null);
    if (typed === null) typed = stored && stored.key === key ? stored.value : null;
    root.classList.add('kz-js');
    setRType(d);
    // ▶ en las palabras de ejemplo: reproduce su <audio> solo al pulsar. Lo que suena al abrir
    // el reverso es el [sound:] de la respuesta, que gestiona Anki.
    root.addEventListener('click', function (e) {
      var b = e.target.closest && e.target.closest('.kz-play');
      if (!b) return;
      var a = b.parentNode.querySelector('audio');
      if (!a) return;
      try {
        a.currentTime = 0;
        var pr = a.play();
        if (pr && pr.catch) pr.catch(function () { /* el sistema bloqueó el audio */ });
      } catch (err) { /* sin audio */ }
    });
    window.__kanjiESState = { side: 'back', root: root };

    var box = document.getElementById('kz-result');
    openSections(root);
    if (!box) return;
    if (typed === null) { root.classList.add('kz-noeval'); return; } // sin respuesta disponible: modo manual

    var isReading = d.kind === 'reading';
    var r = isReading ? KZ.evalReading(typed, d, d.slot) : KZ.evalMeaning(typed, d);
    var shown = typed.trim();
    if (isReading) {
      var cs = readingCandidates(typed, true), tf = d['r' + d.slot].forms;
      shown = cs.filter(function (c) { return tf.indexOf(c) >= 0; })[0] || cs[0];
    }
    var icon = { correct: '✓', wrong: '✗', warn: '!', empty: '–' }[r.status];
    var title = { correct: 'Correcto', wrong: 'Incorrecto', warn: 'Revisa', empty: 'Sin respuesta' }[r.status];
    var note = r.msgBack || '';
    box.className = 'kz-result kz-' + r.status;
    if (r.status === 'correct') {
      // Acierto: tira «✓ Correcto»; lo escrito solo se repite si no es la respuesta principal (sinónimo, variante).
      var mainEl = root.querySelector('.kz-answer .kz-main');
      var flat = function (s) { return kataToHira(stripAccents((s || '').toLowerCase())).replace(/[\s()（）・.\-]/g, ''); };
      var same = mainEl && flat(mainEl.textContent) === flat(shown);
      box.innerHTML = '<div class="kz-typed"><span class="kz-icon">✓</span><span>Correcto</span>' +
        (same ? '' : '<span class="kz-typed-text" lang="' + (isReading ? 'ja' : 'es') + '">· ' + esc(shown) + '</span>') + '</div>' +
        '<div class="kz-verdict">' + (note ? esc(note) : '') + '</div>';
    } else {
      box.innerHTML = '<div class="kz-typed"><span class="kz-icon">' + icon + '</span>' +
        '<span class="kz-typed-text" lang="' + (isReading ? 'ja' : 'es') + '">' + (shown ? esc(shown) : '&nbsp;') + '</span></div>' +
        '<div class="kz-verdict">' + title + (note ? ' · ' + esc(note) : '') + '</div>';
    }
    root.classList.add('kz-st-' + r.status);

    // Calificación
    var p = platform();
    var g = document.getElementById('kz-grade');
    var auto = r.status === 'correct' ? 3 : r.status === 'wrong' ? 1 : 0;
    var html = '';
    var kbd = p === 'desktop' ? ' <kbd class="kz-enter">⏎</kbd>' : '';
    if (canGrade(p)) {
      if (auto) {
        html += '<button type="button" class="kz-btn kz-go kz-go-' + (auto === 3 ? 'good' : 'again') + '" data-ease="' + auto + '">' +
          (auto === 3 ? 'Bien' : 'Otra vez') + kbd + '</button>';
        html += '<button type="button" class="kz-btn kz-override" data-ease="' + (auto === 3 ? 1 : 3) + '">' +
          (auto === 3 ? 'Contar como fallo' : 'Contar como acierto') + '</button>';
        if (p === 'desktop' && auto === 1) html += '<span class="kz-hint kz-trap-lost">Enter ya no marca «Otra vez»: pulsa <kbd>1</kbd> o haz clic en la tarjeta.</span>';
      } else if (p === 'android') {
        html += '<button type="button" class="kz-btn kz-go kz-go-again" data-ease="1">Otra vez</button>' +
          '<button type="button" class="kz-btn kz-go kz-go-good" data-ease="3">Bien</button>';
      } else {
        html += '<span class="kz-hint">Elige tú: <kbd>1</kbd> Otra vez · <kbd>3</kbd> Bien</span>';
      }
    } else if (auto) {
      html += '<span class="kz-hint">Pulsa <b>' + (auto === 3 ? 'Bien' : 'Otra vez') + '</b>.</span>';
    } else {
      html += '<span class="kz-hint">Elige tú: <b>Otra vez</b> o <b>Bien</b>.</span>';
    }
    if (g) {
      g.innerHTML = html;
      var btns = g.querySelectorAll('button[data-ease]');
      for (var i = 0; i < btns.length; i++) {
        btns[i].addEventListener('click', function (e) { grade(parseInt(e.currentTarget.getAttribute('data-ease'), 10)); });
      }
    }

    // Desktop: Enter ya registra «Bien» de forma nativa. Para «Otra vez», el foco va a un campo
    // invisible: con el foco en un campo de texto, Anki no aplica sus atajos y Enter llega aquí.
    if (p === 'desktop' && auto === 1 && canGrade(p)) {
      var trap = document.createElement('input');
      trap.id = 'kz-trap';
      trap.className = 'kz-trap';
      trap.setAttribute('aria-hidden', 'true');
      trap.setAttribute('tabindex', '-1');
      trap.setAttribute('autocomplete', 'off');
      root.appendChild(trap);
      var focusTrap = function () {
        var sel = window.getSelection && window.getSelection();
        if (sel && String(sel).length) return; // el usuario está seleccionando texto
        try { trap.focus({ preventScroll: true }); } catch (e) { trap.focus(); }
      };
      trap.addEventListener('focus', function () { root.classList.remove('kz-trap-off'); });
      trap.addEventListener('blur', function () { root.classList.add('kz-trap-off'); });
      // Pulsar un botón o abrir una sección no debe quitar el foco al campo: el aviso que aparecería
      // al perderlo desplaza los botones entre mousedown y mouseup y el clic se pierde.
      root.addEventListener('mousedown', function (e) { if (e.target.closest && e.target.closest('button, summary')) e.preventDefault(); });
      // Al abrir una sección o hacer clic en la tarjeta, el foco vuelve al campo invisible.
      root.addEventListener('click', function (e) {
        if (e.target.closest && e.target.closest('button, a, input, textarea')) return;
        setTimeout(focusTrap, 0);
      });
      setTimeout(focusTrap, 0);
    }
  };

  /* ---------------- Secciones desplegables (recordar estado) ---------------- */

  function openSections(root) {
    var store = {};
    // v2: las secciones fijas ya no se pliegan; el estado antiguo se descarta.
    try { store = JSON.parse(localStorage.getItem('kanjiES.sections.v2') || '{}'); } catch (e) { store = {}; }
    var ds = root.querySelectorAll('details[data-sec]');
    var i;
    for (i = 0; i < ds.length; i++) {
      var id = ds[i].getAttribute('data-sec');
      if (store.hasOwnProperty(id)) ds[i].open = !!store[id];
    }
    // Se escucha después del primer ciclo: el evento «toggle» inicial no es una acción del usuario.
    setTimeout(function () {
      for (var j = 0; j < ds.length; j++) {
        ds[j].addEventListener('toggle', function (e) {
          var el = e.currentTarget;
          store[el.getAttribute('data-sec')] = el.open;
          try { localStorage.setItem('kanjiES.sections.v2', JSON.stringify(store)); } catch (err) { /* opcional */ }
        });
      }
    }, 0);
  }

  KZ._ = { normMeaning: normMeaning, normReading: normReading, readingCandidates: readingCandidates,
    romajiToKana: romajiToKana, readingForms: readingForms, stripAccents: stripAccents, damerau1: damerau1,
    splitList: splitList };
  window.KanjiES = KZ;
  if (typeof module !== 'undefined') module.exports = KZ;
})();
