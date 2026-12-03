#!/usr/bin/env bash
# Descarga las fuentes abiertas en sources/ (no se incluyen en el repositorio por tamaño).
# Versiones usadas en el prototipo: KANJIDIC2 2026-337, KanjiVG r20260714, JmdictFurigana 2.3.1+2026-11-25.
set -euo pipefail
cd "$(dirname "$0")/../sources" 2>/dev/null || { mkdir -p "$(dirname "$0")/../sources"; cd "$(dirname "$0")/../sources"; }
KVG=r20260714
FURI="2.3.1%2B2026-11-25"
curl -fsSLO https://www.edrdg.org/kanjidic/kanjidic2.xml.gz
curl -fsSLO http://ftp.edrdg.org/pub/Nihongo/JMdict.gz
curl -fsSLO "https://github.com/KanjiVG/kanjivg/releases/download/$KVG/kanjivg-${KVG#r}-main.zip"
curl -fsSL -o JmdictFurigana.json "https://github.com/Doublevil/JmdictFurigana/releases/download/$FURI/JmdictFurigana.json"
for f in aozora news wikipedia; do
  curl -fsSL -o "freq_${f}_characters.csv" "https://raw.githubusercontent.com/scriptin/kanji-frequency/master/data/${f}_characters.csv"
done
curl -fsSL -o kanjidata-kanji.json https://raw.githubusercontent.com/davidluzgouveia/kanji-data/master/kanji.json
rm -rf kvg && mkdir kvg && (cd kvg && unzip -q "../kanjivg-${KVG#r}-main.zip")
# Audio (opcional; src/audio.py)
mkdir -p audio
curl -fsSL -o audio/ka-mp3.zip https://media.kanjialive.com/examples_audio/audio-mp3.zip
curl -fsSL -o audio/ka_data.csv https://raw.githubusercontent.com/kanjialive/kanji-data-media/master/language-data/ka_data.csv
curl -fsSL -o audio/wk.zip https://codeload.github.com/tofugu/japanese-vocabulary-pronunciation-audio/zip/refs/heads/master
# Descomprime con Python (unzip de macOS estropea los nombres japoneses) y separa las voces de WaniKani:
#   ka-mp3.zip → audio/ka/audio-mp3/   ·   wk.zip (lib/mp3/*) → audio/wanikani/   ·   tono medio → audio/wk_f0.json
# Motor VOICEVOX (macOS arm64): https://github.com/VOICEVOX/voicevox_engine/releases (archivo .vvpp = zip; respeta los enlaces simbólicos)
echo "Fuentes descargadas en $(pwd)"
