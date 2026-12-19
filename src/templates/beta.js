/* KanjiVG, Ulrich Apel y colaboradores. Trazos adaptados en color, CC BY-SA 3.0. */
(function () {
  var root = document.getElementById('kz');
  var dataEl = root && root.querySelector('.kb-data');
  if (!dataEl) return;
  var data = (dataEl.getAttribute('data-s') || '').trim().split('|');
  var palette = data.shift(), ns = 'http://www.w3.org/2000/svg';
  var glyph = root.querySelector('.kz-char'), button = root.querySelector('.kb-play');
  var svg = document.createElementNS(ns, 'svg');
  svg.setAttribute('viewBox', '0 0 109 109');
  svg.setAttribute('aria-hidden', 'true');
  var paths = data.map(function (part) {
    var path = document.createElementNS(ns, 'path');
    path.setAttribute('d', part.slice(1));
    if (button) path.setAttribute('class', 'kb-c' + part[0]);
    svg.appendChild(path);
    return path;
  });
  if (!data[0] || !svg.createSVGRect) return;
  glyph.parentNode.insertBefore(svg, glyph);
  glyph.classList.add('kb-original');
  if (!button) return; // El anverso conserva el mismo dibujo en blanco.
  var chips = root.querySelectorAll('.kz-c');
  if (palette && palette.length === chips.length) {
    var hasImg = false;
    for (var i = 0; i < chips.length; i++) {
      chips[i].classList.add('kb-c' + palette[i]);
      if (chips[i].querySelector('.kz-cimg')) hasImg = true;
    }
    if (hasImg) {
      var defs = document.createElementNS(ns, 'defs');
      ['--pink', '--purple', '--mint', '--gold'].forEach(function (v, idx) {
        var f = document.createElementNS(ns, 'filter');
        f.id = 'kb-f' + (idx + 1);
        var flood = document.createElementNS(ns, 'feFlood');
        flood.setAttribute('style', 'flood-color:var(' + v + ')');
        flood.setAttribute('result', 'c');
        var comp = document.createElementNS(ns, 'feComposite');
        comp.setAttribute('in', 'c');
        comp.setAttribute('in2', 'SourceAlpha');
        comp.setAttribute('operator', 'in');
        f.appendChild(flood);
        f.appendChild(comp);
        defs.appendChild(f);
      });
      svg.appendChild(defs);
    }
  }
  // También marcar las referencias literales de la historia sin reinterpretar su HTML.
  var story = root.querySelector('[data-sec="m-mnemo"] .kz-mnemo');
  if (story && !story.children.length && palette && palette.length === chips.length) {
    var refs = Object.create(null);
    for (var j = 0; j < chips.length; j++) {
      var image = chips[j].querySelector('img'), char = chips[j].querySelector('.kz-ja');
      if (image || char) refs[image ? image.alt : char.textContent] = palette[j];
    }
    var text = story.textContent;
    story.textContent = '';
    text.split(/(\([^()]+\))/).forEach(function (part) {
      var color = part[0] === '(' && refs[part.slice(1, -1)];
      if (color) {
        var tag = document.createElement('strong');
        tag.className = 'kb-c' + color;
        tag.textContent = part;
        story.appendChild(tag);
      } else story.appendChild(document.createTextNode(part));
    });
  }
  // El número del diccionario puede diferir de la variante gráfica de KanjiVG.
  var count = button.textContent.match(/[0-9]+/);
  if (!count || Number(count[0]) !== paths.length) button.textContent = '▶ Ver trazos';
  else if (paths.length === 1) button.textContent = '▶ 1 trazo';
  button.hidden = false;
  var label = button.textContent, timer = null, index = 0;
  function reset() {
    clearInterval(timer);
    timer = null;
    index = 0;
    button.textContent = label;
    paths.forEach(function (p) { p.style.opacity = '1'; });
  }
  function next() {
    if (!document.body.contains(svg) || index === paths.length) return reset();
    paths[index++].style.opacity = '1';
    button.textContent = index + ' / ' + paths.length;
  }
  button.onclick = function () {
    if (timer !== null) return reset();
    if (!index) paths.forEach(function (p) { p.style.opacity = '0.15'; });
    next();
    // Sin movimiento automático, cada pulsación revela un solo trazo.
    if (index && getComputedStyle(root).getPropertyValue('--kz-motion').trim() !== '0') {
      timer = setInterval(next, 350);
    }
  };
})();
