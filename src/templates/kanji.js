/* Kanji ES · validación de respuestas escritas dentro de la tarjeta (sin complementos).
 * Licencia: MIT. Funciona en Anki Desktop, AnkiDroid, AnkiMobile y AnkiWeb.
 *
 * Diseño:
 *  - La caja de respuesta es la nativa de Anki (marcador type: de la plantilla). Así la persistencia anverso→reverso
 *    y Enter→mostrar respuesta funcionan en todas las plataformas. Si este script fallase, Anki
 *    sigue mostrando su comparación nativa (alternativa funcional).
 *  - En el reverso se reevalúa la respuesta con reglas propias (sinónimos, tildes, kana/rōmaji…).
 *  - La calificación automática solo se usa donde la plataforma la expone: pycmd (Desktop) y
 *    buttonAnswerEase1..4 (AnkiDroid). En el resto, se indica qué botón pulsar.
 */
(function () {
  'use strict';

  var KZ = {};

  /* ---------------- Normalización de texto ---------------- */

  var ARTICLES = /^(el|la|los|las|un|una|unos|unas|lo)\s+/;
  // Formas sin tilde que son otra palabra española: sin la tilde no se aceptan.
  var AMBIG = ['te', 'se', 'si', 'mas', 'el', 'tu', 'mi', 'de', 'ano', 'cana', 'pena', 'papa',
    'mama', 'esta', 'este', 'esto', 'ese', 'esa', 'aun', 'continuo', 'publico', 'practico',
    'celebre', 'termino', 'limite', 'animo', 'deposito', 'transito', 'calculo', 'liquido',
    'valido', 'sueno', 'cono', 'pano', 'pina', 'una', 'sabana', 'secretaria', 'ingles'];

  function nfkc(s) { return (s || '').normalize ? s.normalize('NFKC') : (s || ''); }

  function normMeaning(s) {
    s = nfkc(s).toLowerCase().replace(/[​ ]/g, ' ');
    s = s.replace(/[.,;:!?¡¿"'«»()\[\]{}…]/g, ' ').replace(/\s+/g, ' ').trim();
    s = s.replace(ARTICLES, '');
    return s;
  }

  function stripAccents(s) {
    return s.normalize('NFD').replace(/[̀-ͯ]/g, '');
  }

  function damerau1(a, b) {
    // ¿distancia Damerau-Levenshtein exactamente <= 1?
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

  /* ---------------- Rōmaji → kana ---------------- */

  var R = {
    a: 'あ', i: 'い', u: 'う', e: 'え', o: 'お',
    ka: 'か', ki: 'き', ku: 'く', ke: 'け', ko: 'こ', ga: 'が', gi: 'ぎ', gu: 'ぐ', ge: 'げ', go: 'ご',
    sa: 'さ', si: 'し', shi: 'し', su: 'す', se: 'せ', so: 'そ', za: 'ざ', zi: 'じ', ji: 'じ', zu: 'ず', ze: 'ぜ', zo: 'ぞ',
    ta: 'た', ti: 'ち', chi: 'ち', tu: 'つ', tsu: 'つ', te: 'て', to: 'と', da: 'だ', di: 'ぢ', du: 'づ', de: 'で', do: 'ど',
    na: 'な', ni: 'に', nu: 'ぬ', ne: 'ね', no: 'の',
    ha: 'は', hi: 'ひ', hu: 'ふ', fu: 'ふ', he: 'へ', ho: 'ほ', ba: 'ば', bi: 'び', bu: 'ぶ', be: 'べ', bo: 'ぼ',
    pa: 'ぱ', pi: 'ぴ', pu: 'ぷ', pe: 'ぺ', po: 'ぽ',
    ma: 'ま', mi: 'み', mu: 'む', me: 'め', mo: 'も', ya: 'や', yu: 'ゆ', yo: 'よ',
    ra: 'ら', ri: 'り', ru: 'る', re: 'れ', ro: 'ろ', la: 'ら', li: 'り', lu: 'る', le: 'れ', lo: 'ろ',
    wa: 'わ', wi: 'うぃ', we: 'うぇ', wo: 'を', "n'": 'ん', 'n-': 'ん',
    kya: 'きゃ', kyu: 'きゅ', kyo: 'きょ', gya: 'ぎゃ', gyu: 'ぎゅ', gyo: 'ぎょ',
    sha: 'しゃ', shu: 'しゅ', she: 'しぇ', sho: 'しょ', sya: 'しゃ', syu: 'しゅ', syo: 'しょ',
    ja: 'じゃ', ju: 'じゅ', je: 'じぇ', jo: 'じょ', zya: 'じゃ', zyu: 'じゅ', zyo: 'じょ', jya: 'じゃ', jyu: 'じゅ', jyo: 'じょ',
    cha: 'ちゃ', chu: 'ちゅ', che: 'ちぇ', cho: 'ちょ', tya: 'ちゃ', tyu: 'ちゅ', tyo: 'ちょ', cya: 'ちゃ', cyu: 'ちゅ', cyo: 'ちょ',
    dya: 'ぢゃ', dyu: 'ぢゅ', dyo: 'ぢょ', nya: 'にゃ', nyu: 'にゅ', nyo: 'にょ', hya: 'ひゃ', hyu: 'ひゅ', hyo: 'ひょ',
    bya: 'びゃ', byu: 'びゅ', byo: 'びょ', pya: 'ぴゃ', pyu: 'ぴゅ', pyo: 'ぴょ', mya: 'みゃ', myu: 'みゅ', myo: 'みょ',
    rya: 'りゃ', ryu: 'りゅ', ryo: 'りょ', fa: 'ふぁ', fi: 'ふぃ', fe: 'ふぇ', fo: 'ふぉ',
    xa: 'ぁ', xi: 'ぃ', xu: 'ぅ', xe: 'ぇ', xo: 'ぉ', xya: 'ゃ', xyu: 'ゅ', xyo: 'ょ', xtu: 'っ', xtsu: 'っ', ltu: 'っ', ltsu: 'っ',
    '-': 'ー'
  };
  var MACRON = { 'ā': 'aa', 'ī': 'ii', 'ū': 'uu', 'ē': 'ei', 'ō': 'ou', 'â': 'aa', 'î': 'ii', 'û': 'uu', 'ê': 'ei', 'ô': 'ou' };

  // final=true: una «n» suelta al final se convierte en ん (al comprobar la respuesta).
  function romajiToKana(input, final) {
    var s = input.toLowerCase().replace(/[āīūēōâîûêô]/g, function (c) { return MACRON[c]; });
    var out = '', i = 0;
    while (i < s.length) {
      var c = s[i];
      if (!/[a-z'\-]/.test(c)) { out += c; i++; continue; }
      // Consonante doble → っ (salvo n)
      if (i + 1 < s.length && c === s[i + 1] && /[bcdfghjklmpqrstvwxyz]/.test(c) && c !== 'n') {
        out += 'っ'; i++; continue;
      }
      if (c === 't' && s[i + 1] === 'c' && s[i + 2] === 'h') { out += 'っ'; i++; continue; } // matcha
      // n delante de consonante (no y) → ん
      if (c === 'n' && i + 1 < s.length && /[bcdfghjkmpqrstvwxz]/.test(s[i + 1])) { out += 'ん'; i++; continue; }
      // «nn»: si sigue vocal o y, la segunda n empieza sílaba (konnichiha → こんにちは); si no, es una sola ん
      if (c === 'n' && s[i + 1] === 'n') {
        out += 'ん';
        i += (i + 2 < s.length && /[aiueoy]/.test(s[i + 2])) ? 1 : 2;
        continue;
      }
      var hit = false;
      for (var len = 4; len >= 1; len--) {
        var chunk = s.substr(i, len);
        if (chunk.length === len && R.hasOwnProperty(chunk)) {
          if (chunk === 'n-' && !final) break;
          out += R[chunk]; i += len; hit = true; break;
        }
      }
      if (hit) continue;
      if (c === 'n' && i === s.length - 1 && final) { out += 'ん'; i++; continue; }
      out += c; i++; // incompleto: se deja tal cual
    }
    return out;
  }

  function kataToHira(s) {
    return s.replace(/[ァ-ヶ]/g, function (c) { return String.fromCharCode(c.charCodeAt(0) - 0x60); });
  }

  var VOWEL_OF = {};
  'あかさたなはまやらわがざだばぱぁゃ'.split('').forEach(function (k) { VOWEL_OF[k] = 'あ'; });
  'いきしちにひみりぎじぢびぴぃ'.split('').forEach(function (k) { VOWEL_OF[k] = 'い'; });
  'うくすつぬふむゆるぐずづぶぷぅゅ'.split('').forEach(function (k) { VOWEL_OF[k] = 'う'; });
  'えけせてねへめれげぜでべぺぇ'.split('').forEach(function (k) { VOWEL_OF[k] = 'い'; }); // セー → せい
  'おこそとのほもよろをごぞどぼぽぉょ'.split('').forEach(function (k) { VOWEL_OF[k] = 'う'; }); // コー → こう

  function normReading(s, final) {
    s = nfkc(s).replace(/\s+/g, '').replace(/[.()（）・‐‑‒–—]/g, '');
    s = kataToHira(romajiToKana(s, final !== false));
    s = s.replace(/^-+|-+$/g, '');
    // Vocal larga de katakana (ー) → vocal hiragana equivalente
    s = s.replace(/(.)ー/g, function (m, prev) { return prev + (VOWEL_OF[prev] || 'ー'); });
    return s;
  }

  function isKanaOnly(s) { return /^[ぁ-ゖー]+$/.test(s); }

  // «やす(む)», «やす.む», «-ひと», «キュウ» → formas aceptables
  function readingForms(raw, kunList) {
    var t = kataToHira(nfkc(raw)).replace(/\s+/g, '').replace(/[-‐]/g, '');
    var m = t.match(/^([^(.（]+)[.(（]([^)）]*)[)）]?$/);
    var forms = {};
    if (m) { forms[m[1]] = 1; forms[m[1] + m[2]] = 1; }
    else {
      forms[t] = 1;
      (kunList || []).forEach(function (k) {
        var km = kataToHira(k).replace(/[-‐]/g, '').match(/^([^(.（]+)[.(（]([^)）]*)[)）]?$/);
        if (km && km[1] === t) forms[km[1] + km[2]] = 1;
      });
    }
    return Object.keys(forms);
  }

  function allReadingForms(list) {
    var out = {};
    list.forEach(function (r) { readingForms(r).forEach(function (f) { out[f] = 1; }); });
    return out;
  }

  /* ---------------- Evaluación ---------------- */

  // Devuelve {status: 'correct'|'wrong'|'warn'|'empty', msg, typo}
  KZ.evalMeaning = function (typed, d) {
    var u = normMeaning(typed);
    if (!u) return { status: 'empty', msg: 'No escribiste ninguna respuesta.' };
    var acc = d.accepted.concat(d.personal);
    var i, a;
    for (i = 0; i < acc.length; i++) if (normMeaning(acc[i]) === u) return { status: 'correct' };
    var us = stripAccents(u);
    for (i = 0; i < acc.length; i++) {
      a = normMeaning(acc[i]);
      if (stripAccents(a) === us) {
        if (AMBIG.indexOf(us) >= 0 || (d.ambig || []).indexOf(us) >= 0)
          return { status: 'wrong', msg: 'Ojo con la tilde: se esperaba «' + acc[i] + '».' };
        return { status: 'correct', msg: 'Correcto (sin tildes: «' + acc[i] + '»).' };
      }
    }
    // ¿Es el significado de un kanji parecido?
    var sim = d.similar || [];
    for (i = 0; i < sim.length; i++) {
      for (var j = 0; j < sim[i].acc.length; j++) {
        if (stripAccents(normMeaning(sim[i].acc[j])) === us)
          return { status: 'wrong', msg: '«' + typed.trim() + '» es ' + sim[i].k + '. Fíjate en la diferencia.' };
      }
    }
    // ¿Ha escrito una lectura japonesa?
    var asReading = normReading(typed, true);
    if (isKanaOnly(asReading) && d.validReadings[asReading])
      return { status: 'warn', msg: 'Eso es una lectura. Aquí se pide el significado en español.' };
    // Errata leve en respuestas largas
    for (i = 0; i < acc.length; i++) {
      a = stripAccents(normMeaning(acc[i]));
      if (a.length >= 7 && damerau1(us, a))
        return { status: 'correct', typo: true, msg: 'Aceptado con una errata: «' + acc[i] + '».' };
    }
    return { status: 'wrong' };
  };

  KZ.evalReading = function (typed, d, slot) {
    var raw = (typed || '').trim();
    if (!raw) return { status: 'empty', msg: 'No escribiste ninguna respuesta.' };
    var u = normReading(raw, true);
    var target = d['r' + slot], other = d['r' + (slot === 1 ? 2 : 1)];
    if (!isKanaOnly(u)) {
      var asMeaning = normMeaning(raw);
      for (var i = 0; i < d.accepted.length; i++)
        if (stripAccents(normMeaning(d.accepted[i])) === stripAccents(asMeaning))
          return { status: 'warn', msg: 'Eso es el significado. Aquí se pide la lectura.' };
      return { status: 'warn', msg: 'Escribe la lectura en kana o en rōmaji.' };
    }
    if (target.forms.indexOf(u) >= 0) return { status: 'correct' };
    var label = target.type === 'on' ? "on'yomi" : "kun'yomi";
    if (other && other.forms.indexOf(u) >= 0)
      return { status: 'warn', msg: 'Es correcta, pero en esta tarjeta se pide la ' + label + ' principal.' };
    if (d.validReadings[u])
      return { status: 'warn', msg: 'Es una lectura válida de este kanji, pero no la que se pide (' + label + ' principal).' };
    return { status: 'wrong' };
  };

  /* ---------------- Datos de la tarjeta ---------------- */

  function txt(id) { var e = document.getElementById(id); return e ? e.textContent : ''; }

  KZ.readData = function (root) {
    var v = {};
    try { v = JSON.parse(txt('kz-val') || '{}'); } catch (e) { v = {}; }
    var on = splitList(txt('kz-on')), kun = splitList(txt('kz-kun'));
    var d = {
      kind: root.getAttribute('data-card'),
      slot: parseInt(root.getAttribute('data-slot') || '1', 10),
      accepted: splitList(txt('kz-acc')),
      personal: splitList(txt('kz-pers')),
      similar: v.sim || [],
      ambig: v.ambig || []
    };
    var valid = allReadingForms(on.concat(kun));
    (v.variants || []).forEach(function (x) { valid[x] = 1; });
    d.validReadings = valid;
    var t1 = txt('kz-r1').trim(), t2 = txt('kz-r2').trim();
    if (t1) d.r1 = { forms: readingForms(t1, kun), type: (v.types || [])[0] || 'on' };
    if (t2) d.r2 = { forms: readingForms(t2, kun), type: (v.types || [])[1] || 'kun' };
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
    var out = '', node, arrowSeen = false;
    for (var i = 0; i < el.childNodes.length; i++) {
      node = el.childNodes[i];
      if (node.id === 'typearrow') { arrowSeen = true; break; }
      if (node.nodeType === 1 && node.classList &&
          (node.classList.contains('typeGood') || node.classList.contains('typeBad'))) out += node.textContent;
    }
    return out;
  };

  /* ---------------- Plataforma y calificación ---------------- */

  function platform() {
    var cls = (document.documentElement.className + ' ' + document.body.className).toLowerCase();
    var ua = navigator.userAgent || '';
    if (typeof window.buttonAnswerEase1 === 'function' || /android/.test(cls) || /Android/.test(ua)) return 'android';
    if (/iphone|ipad/.test(cls) || /iPhone|iPad|iPod/.test(ua)) return 'ios';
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

  function onKey(ev) {
    var st = window.__kanjiESState;
    if (!st) return;
    if (st.side === 'front' && ev.target && ev.target.id === 'typeans') {
      if (ev.key === 'Enter' && !ev.isComposing) st.onEnter(ev);
      return;
    }
    if (st.side === 'back' && ev.target && ev.target.id === 'kz-trap') {
      var k = ev.key;
      if (k === 'Enter' || k === ' ') { ev.preventDefault(); st.trapGrade(); }
      else if (/^[1-4]$/.test(k)) { ev.preventDefault(); grade(parseInt(k, 10)); }
      else { ev.target.blur(); }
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

  KZ.front = function () {
    var root = document.getElementById('kz');
    if (!root) return;
    var d = KZ.readData(root);
    var input = document.getElementById('typeans');
    var msg = document.getElementById('kz-msg');
    var key = root.getAttribute('data-key');
    var warned = false;
    root.classList.add('kz-js');
    var rtype = document.getElementById('kz-rtype');
    if (rtype && d['r' + d.slot]) rtype.textContent = d['r' + d.slot].type === 'on' ? "on'yomi" : "kun'yomi";
    save({ key: key, value: '', warned: false });

    if (input && input.tagName === 'INPUT') {
      input.setAttribute('autocomplete', 'off');
      input.setAttribute('autocorrect', 'off');
      input.setAttribute('autocapitalize', 'off');
      input.setAttribute('spellcheck', 'false');
      var isReading = d.kind === 'reading';
      input.setAttribute('lang', isReading ? 'ja' : 'es');
      input.setAttribute('placeholder', isReading ? 'かな / rōmaji' : 'Significado en español');
      var composing = false;
      input.addEventListener('compositionstart', function () { composing = true; });
      input.addEventListener('compositionend', function () { composing = false; });
      input.addEventListener('input', function () {
        if (isReading && !composing && /[a-zA-Z]/.test(input.value)) {
          var conv = romajiToKana(input.value, false);
          if (conv !== input.value) input.value = conv;
        }
        if (msg) { msg.textContent = ''; msg.className = 'kz-msg'; }
        save({ key: key, value: input.value, warned: warned });
      });
    }

    window.__kanjiESState = {
      side: 'front',
      onEnter: function (ev) {
        if (isReadingCard() && /[a-zA-Z]/.test(input.value)) input.value = normReading(input.value, true);
        var r = d.kind === 'reading' ? KZ.evalReading(input.value, d, d.slot) : KZ.evalMeaning(input.value, d);
        if (r.status === 'empty' || r.status === 'warn') {
          ev.preventDefault();
          ev.stopPropagation();
          warned = warned || r.status === 'warn';
          if (msg) { msg.textContent = r.msg || ''; msg.className = 'kz-msg kz-msg-warn'; }
          shake(input);
          save({ key: key, value: input.value, warned: warned });
          return;
        }
        save({ key: key, value: input.value, warned: warned });
      }
    };
    function isReadingCard() { return d.kind === 'reading'; }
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
    var rtype = document.getElementById('kz-rtype');
    if (rtype && d['r' + d.slot]) rtype.textContent = d['r' + d.slot].type === 'on' ? "on'yomi" : "kun'yomi";

    var box = document.getElementById('kz-result');
    if (!box) return;
    if (typed === null) { root.classList.add('kz-noeval'); return; } // sin respuesta disponible: modo manual

    var r = d.kind === 'reading' ? KZ.evalReading(typed, d, d.slot) : KZ.evalMeaning(typed, d);
    var shown = d.kind === 'reading' ? normReading(typed, true) : typed.trim();
    var icon = { correct: '✓', wrong: '✗', warn: '!', empty: '–' }[r.status];
    var title = { correct: 'Correcto', wrong: 'Incorrecto', warn: 'Revisa', empty: 'Sin respuesta' }[r.status];
    box.className = 'kz-result kz-' + r.status;
    box.innerHTML = '<div class="kz-typed"><span class="kz-icon">' + icon + '</span>' +
      '<span class="kz-typed-text" lang="' + (d.kind === 'reading' ? 'ja' : 'es') + '">' + (shown ? esc(shown) : '&nbsp;') + '</span></div>' +
      '<div class="kz-verdict">' + title + (r.msg ? ' · ' + esc(r.msg) : '') + '</div>';
    root.classList.add('kz-st-' + r.status);

    // Calificación
    var p = platform();
    var g = document.getElementById('kz-grade');
    var auto = r.status === 'correct' ? 3 : r.status === 'wrong' ? 1 : 0;
    var html = '';
    if (canGrade(p)) {
      if (auto) {
        html += '<button type="button" class="kz-btn kz-go kz-go-' + (auto === 3 ? 'good' : 'again') + '" data-ease="' + auto + '">' +
          (auto === 3 ? 'Bien' : 'Otra vez') + ' <kbd>⏎</kbd></button>';
        html += '<button type="button" class="kz-btn kz-override" data-ease="' + (auto === 3 ? 1 : 3) + '">' +
          (auto === 3 ? 'Contar como fallo' : 'Contar como acierto') + '</button>';
      } else {
        html += '<span class="kz-hint">Elige tú: <kbd>1</kbd> Otra vez · <kbd>3</kbd> Bien</span>';
      }
    } else if (auto) {
      html += '<span class="kz-hint">Pulsa <b>' + (auto === 3 ? 'Bien' : 'Otra vez') + '</b>.</span>';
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
    window.__kanjiESState = { side: 'back', trapGrade: function () { grade(1); } };
    if (p === 'desktop' && auto === 1 && canGrade(p)) {
      var trap = document.createElement('input');
      trap.id = 'kz-trap';
      trap.className = 'kz-trap';
      trap.setAttribute('aria-hidden', 'true');
      trap.setAttribute('tabindex', '-1');
      trap.setAttribute('autocomplete', 'off');
      root.appendChild(trap);
      setTimeout(function () { try { trap.focus({ preventScroll: true }); } catch (e) { trap.focus(); } }, 0);
    }

    openSections(root);
  };

  /* ---------------- Secciones desplegables (recordar estado) ---------------- */

  function openSections(root) {
    var store = {};
    try { store = JSON.parse(localStorage.getItem('kanjiES.sections') || '{}'); } catch (e) { store = {}; }
    var ds = root.querySelectorAll('details[data-sec]');
    for (var i = 0; i < ds.length; i++) {
      var id = ds[i].getAttribute('data-sec');
      if (store.hasOwnProperty(id)) ds[i].open = !!store[id];
      ds[i].addEventListener('toggle', function (e) {
        var el = e.currentTarget;
        store[el.getAttribute('data-sec')] = el.open;
        try { localStorage.setItem('kanjiES.sections', JSON.stringify(store)); } catch (err) { /* opcional */ }
      });
    }
  }

  KZ._ = { normMeaning: normMeaning, normReading: normReading, romajiToKana: romajiToKana,
    readingForms: readingForms, stripAccents: stripAccents, damerau1: damerau1, splitList: splitList };
  window.KanjiES = KZ;
  if (typeof module !== 'undefined') module.exports = KZ;
})();
