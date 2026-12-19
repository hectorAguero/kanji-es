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
    result = palette + '|' + '|'.join(str(colors.get(p, 0)) + p.get('d') for p in paths)
    assert '"' not in result and '<' not in result, source
    return result


def insert(html, anchor, replacement):
    if html.count(anchor) != 1:
        raise ValueError(f"Plantilla beta incompatible con {anchor!r}")
    return html.replace(anchor, replacement, 1)


def layout(templates, script, kanji):
    for card in templates:
        for side in ('qfmt', 'afmt'):
            html = card[side].replace('kanjiES.sections.v2', 'kanjiES.beta.sections.v2')
            # Mantener la caja y el evaluador nativos de la plantilla estable.
            html = insert(html, '<div class="kz-hero">', '<div class="kb-top"><div class="kz-hero">')
            html = insert(html, '<div class="kz-prompt">', '<div class="kb-response"><div class="kz-prompt">')
            before = '<div class="kz-sections">' if side == 'afmt' else '<div class="kz-data"'
            html = insert(html, before, '</div></div>' + before)
            html = insert(html, 'data-key="', 'data-key="beta-')
            if kanji:
                play = ('<button type="button" hidden class="kb-play">▶ {{Número de trazos}} trazos</button>'
                        if side == 'afmt' else '')
                html = insert(html, '</div></div><div class="kb-response">',
                    '</div>' + play +
                    '<span hidden class="kb-data" data-s="{{Trazos beta}}"></span></div><div class="kb-response">')
                html = insert(html, '</script>', '</script><script>\n' + script + '\n</script>')
            card[side] = html
    return templates
