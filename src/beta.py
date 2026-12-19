"""Presentación experimental. La versión estable no depende de este módulo."""
import re
import xml.etree.ElementTree as ET


def strokes(source, components):
    """Respeta el orden de KanjiVG, incluso cuando un componente se dibuja por partes."""
    text = re.sub(r"<!DOCTYPE.*?\]>", "", source.read_text(encoding="utf-8"), flags=re.S)
    root = ET.fromstring(text.replace("kvg:", "kvg_"))
    ns = "{http://www.w3.org/2000/svg}"
    paths = list(root.iter(ns + "path"))
    # No asumir que el orden visual coincide con el orden de los trazos.
    keys = list(dict.fromkeys(components))
    groups = {key: set() for key in keys}
    for g in root.iter(ns + "g"):
        key = g.get("kvg_element")
        if key in groups:
            groups[key].update(g.iter(ns + "path"))
    colors = {}
    if 2 <= len(keys) <= 4 and all(groups.values()):
        for i, group in enumerate(groups.values(), 1):
            for path in group:
                colors[path] = i
        if len(colors) != len(paths) or sum(map(len, groups.values())) != len(paths):
            colors.clear()
    assert paths and all(p.get("d") for p in paths), source
    palette = ''.join(str(keys.index(c) + 1) for c in components) if colors else ''
    return palette + '|' + '|'.join(str(colors.get(p, 0)) + p.get('d') for p in paths)


def layout(templates, script, kanji):
    for card in templates:
        for side in ('qfmt', 'afmt'):
            html = card[side]
            # Mantener la caja y el evaluador nativos de la plantilla estable.
            html = html.replace('<div class="kz-hero">', '<div class="kb-top"><div class="kz-hero">', 1)
            html = html.replace('<div class="kz-prompt">', '<div class="kb-response"><div class="kz-prompt">', 1)
            before = '<div class="kz-sections">' if side == 'afmt' else '<div class="kz-data"'
            html = html.replace(before, '</div></div>' + before, 1)
            html = html.replace('data-key="', 'data-key="beta-', 1)
            if kanji and side == 'afmt':
                html = html.replace('<div class="kz-kind">Kanji</div>', '')
                html = html.replace('</div></div><div class="kb-response">',
                    '</div><button type="button" hidden class="kb-play">▶ {{Número de trazos}} trazos</button>'
                    '<span hidden class="kb-data">{{Trazos beta}}</span></div><div class="kb-response">', 1)
                html += '<script>\n' + script + '\n</script>'
            card[side] = html
    return templates
