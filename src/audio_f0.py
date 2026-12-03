"""Tono medio (F0, Hz) de cada MP3 de una carpeta → JSON. Sirve para separar las dos voces del audio de WaniKani.

Uso: python src/audio_f0.py sources/audio/wanikani sources/audio/wk_f0.json
"""
import sys, json, subprocess, os
from multiprocessing import Pool
import numpy as np
SR = 16000
def f0(path):
    raw = subprocess.run(["ffmpeg", "-v", "quiet", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True).stdout
    x = np.frombuffer(raw, dtype=np.float32)
    if len(x) < SR // 10:
        return None
    n, hop = 640, 320
    lo, hi = SR // 400, SR // 70
    thr = 0.1 * np.max(np.abs(x))
    out = []
    for i in range(0, len(x) - n, hop):
        fr = x[i:i + n] - x[i:i + n].mean()
        if np.max(np.abs(fr)) < thr:
            continue
        ac = np.correlate(fr, fr, "full")[n - 1:]
        if ac[0] <= 0:
            continue
        ac = ac / ac[0]
        lag = lo + int(np.argmax(ac[lo:hi]))
        if ac[lag] > 0.5:
            out.append(SR / lag)
    return float(np.median(out)) if len(out) >= 3 else None
def job(p):
    return os.path.basename(p), f0(p)
if __name__ == "__main__":
    d = sys.argv[1]
    files = [os.path.join(d, f) for f in os.listdir(d) if f.endswith(".mp3")]
    with Pool(8) as pool:
        res = dict(pool.map(job, files, chunksize=20))
    json.dump(res, open(sys.argv[2], "w"), ensure_ascii=False)
    v = np.array([r for r in res.values() if r])
    print(len(files), "files;", len(v), "with F0; histogram (Hz):")
    h, e = np.histogram(v, bins=range(60, 360, 20))
    for c, a in zip(h, e): print(f"{a:3d} {'#' * (c // 40)} {c}")
