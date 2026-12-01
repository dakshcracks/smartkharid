"""One Gemini TTS request per reel -> per-line PCM segments + per-token word timings.

Cleans Gemini's start click / end noise burst, shortens long pauses, keeps peaks under clipping.
Raw generations are cached in tmp/ so re-renders never spend free-tier quota again.
"""
import array, hashlib, math, pathlib, re, subprocess, wave
from gemini_tts import pcm as gem_pcm, write_wav
from hindi_reel import ffmpeg

SR = 24000
MODELS = ["gemini-3.1-flash-tts-preview", "gemini-3.8-flash-lite-tts"]
STYLE = ("Fast, flowing Instagram-reel narration in natural Hinglish by a sweet, playful 25-year-old Delhi girl. "
         "She talks in one continuous casual flow: the slang and gaali words are part of the sentence, said casually "
         "and smoothly with NO pause before or after them. Only a very short breath between lines, never long gaps. "
         "Teasing, confident, a little smug while roasting. Warm, human, not robotic. "
         "The FINAL line is completely different: a very soft, breathy, intimate whisper close to the microphone, slow and teasing, like a secret.")

WHISPER_STYLE = ("ASMR whisper. Fully unvoiced breathy whisper with no vocal cord sound at all, lips very close to the microphone, "
    "slow, intimate and teasing, like telling a secret into someone's ear. Sweet 25-year-old Indian girl. Leave a small teasing pause at the dots.")
CACHE = pathlib.Path(__file__).resolve().parent.parent / "reels-v2" / "voice-cache"

def whisper(voice, dev):
    f = CACHE / f"whisper-{voice}.wav"
    if not f.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        write_wav(f, gem_pcm(tts_text(dev).replace(" ...", "..."), voice, WHISPER_STYLE, model=MODELS[0], tries=2))
    with wave.open(str(f)) as wv: a = array.array("h", wv.readframes(wv.getnframes()))
    return tidy(a[int(SR * .04):], max_gap=.5, thr=40)

def tts_text(dev):
    return re.sub(r"\s+", " ", dev.replace(",", " ").replace("،", " ")).strip()

def _frames(a, n):
    out = []
    for i in range(0, len(a) - n + 1, n):
        b = a[i:i + n]; pk = max(abs(x) for x in b)
        zc = sum(1 for k in range(1, n) if (b[k] >= 0) != (b[k - 1] >= 0))
        out.append((math.sqrt(sum(x * x for x in b) / n), pk, zc))
    return out

def clean_edges(a):
    """Drop the start click and the loud noisy burst Gemini appends at the end."""
    a = a[int(SR * .04):]
    fr = _frames(a, 480)  # 20 ms
    def junk(f): return f[0] < 250 or (f[1] > 26000 and f[2] > 100)
    e = len(fr)
    while e and junk(fr[e - 1]): e -= 1
    s = 0
    while s < e and fr[s][0] < 250: s += 1
    bad = [round(i * .02, 2) for i in range(s, e) if fr[i][1] > 26000 and fr[i][2] > 100]
    return a[s * 480:e * 480 + 480], bad

def atempo(a, f):
    raw = subprocess.run([ffmpeg(), "-loglevel", "error", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-",
                          "-af", f"atempo={f:.4f}", "-f", "s16le", "-"], input=a.tobytes(), capture_output=True, check=True).stdout
    return array.array("h", raw)

def split_lines(a, weights):
    """Pick N-1 line boundaries among silence gaps (DP over expected positions + gap length)."""
    fr = [f[0] for f in _frames(a, 240)]  # 10 ms
    loud = sorted(fr)[int(len(fr) * .9)]; thr = max(200, loud * .07)
    runs, i = [], 0
    while i < len(fr):
        if fr[i] < thr:
            j = i
            while j < len(fr) and fr[j] < thr: j += 1
            if j - i >= 5: runs.append(((i + j) / 2 * .01, j - i))
            i = j
        else: i += 1
    # cumulative voiced time: line length is judged on speech only, so pause lengths don't skew it
    cv = [0]
    for r in fr: cv.append(cv[-1] + (r >= thr))
    pos = [0] + [int(t * 100) for t, _ in runs] + [len(fr)]   # 0 = start, 1..C = gaps, C+1 = end
    rate = cv[-1] / sum(weights)
    N, C = len(weights), len(runs)
    def seg(k, i, j):  # line k spans pos[i]..pos[j]; log-ratio of voiced length vs text length
        v = max(1, cv[pos[j]] - cv[pos[i]]); sd = .6 if k == N - 1 else .22
        return (math.log(v / (rate * weights[k])) / sd) ** 2
    bonus = lambda c: -.8 * math.log(runs[c - 1][1])
    INF = float("inf"); best = [[INF] * (C + 2) for _ in range(N)]; prev = [[-1] * (C + 2) for _ in range(N)]
    for c in range(1, C + 1): best[0][c] = seg(0, 0, c) + bonus(c)
    for k in range(1, N - 1):
        for c in range(1, C + 1):
            for p in range(1, c):
                if best[k - 1][p] < INF:
                    v = best[k - 1][p] + seg(k, p, c)
                    if v < best[k][c]: best[k][c], prev[k][c] = v, p
            best[k][c] += bonus(c)
    c = min(range(1, C + 1), key=lambda c: best[N - 2][c] + seg(N - 1, c, C + 1)); picks = []
    for k in range(N - 2, -1, -1): picks.append(c - 1); c = prev[k][c]
    cuts = [0] + [int(runs[c][0] * SR) for c in reversed(picks)] + [len(a)]
    return [a[cuts[i]:cuts[i + 1]] for i in range(len(cuts) - 1)]

def tidy(seg, max_gap=.16, thr=None):
    """Trim edge silence, shorten inner pauses, 6 ms fades. Returns list[int]."""
    fr = [f[0] for f in _frames(seg, 240)]
    if not fr: return list(seg)
    thr = thr or max(200, sorted(fr)[int(len(fr) * .9)] * .07)
    s = next((i for i, r in enumerate(fr) if r >= thr), 0); e = len(fr) - next((i for i, r in enumerate(reversed(fr)) if r >= thr), 0)
    s, e = max(0, s - 4), min(len(fr), e + 4)  # 40 ms pad so word onsets/tails are never clipped
    keep, i = [], s
    while i < e:
        if fr[i] < thr:
            j = i
            while j < e and fr[j] < thr: j += 1
            n = min(j - i, int(max_gap * 100)); keep += range(i, i + n); i = j
        else: keep.append(i); i += 1
    out = []
    for i in keep: out += seg[i * 240:(i + 1) * 240]
    f = int(SR * .01)
    for k in range(min(f, len(out))): out[k] = int(out[k] * k / f); out[-1 - k] = int(out[-1 - k] * k / f)
    return out

def timings(seg, roman):
    toks = roman.split(); w = [len(re.sub(r"[^\w]", "", t)) + 2 for t in toks]
    dur = len(seg) / SR; t, ws = 0.0, []
    for x in w: ws.append((t, t + dur * x / sum(w))); t += dur * x / sum(w)
    return ws

def gemini_segs(romans, devs, voice, tmp, lo=44.0, hi=54.0):
    text = "\n".join(tts_text(d) for d in devs)
    key = hashlib.md5((voice + STYLE + text).encode()).hexdigest()[:10]
    cache = tmp / f"gemini-{voice}-{key}.wav"
    if cache.exists():
        with wave.open(str(cache)) as wv: raw = array.array("h", wv.readframes(wv.getnframes()))
    else:
        for m in MODELS:
            try: raw = array.array("h", gem_pcm(text, voice, STYLE, model=m, tries=2)); print(f"  voice: {m}/{voice}"); break
            except SystemExit as e: print(f"  {m} failed: {str(e)[:120]}")
        else: raise SystemExit("all Gemini TTS models failed")
        write_wav(cache, raw.tobytes())
    a, bad = clean_edges(raw)
    if bad: print(f"  WARNING loud noisy frames left at {bad}")
    weights = [len(tts_text(d).replace(" ", "")) for d in devs]; weights[-1] *= 1.3
    for attempt in range(2):
        segs = [tidy(s) for s in split_lines(a, weights)]
        segs[-1] = whisper(voice, devs[-1])
        total = .15 + sum(len(s) / SR + .1 for s in segs) + .6
        if total <= hi or attempt: break
        a = atempo(a, min(1.15, (total - .85) / (hi - 1.5 - .85)))
    # loudness: body to a common peak, whisper audible but soft; nothing near clipping
    body = [abs(x) for s in segs[:-1] for x in s]; p = sorted(body)[int(len(body) * .998)] or 1
    g = 21000 / p; segs = [[int(x * g) for x in s] for s in segs]
    rms = lambda s: math.sqrt(sum(x * x for x in s) / max(1, len(s)))
    wg = .55 * rms([x for s in segs[:-1] for x in s]) / max(1, rms(segs[-1])); segs[-1] = [int(x * wg) for x in segs[-1]]
    segs = [[max(-30000, min(30000, x)) for x in s] for s in segs]
    for sg in segs * 4:  # de-click (4 passes): replace single-sample spikes that jump far from both neighbours
        for i in range(1, len(sg) - 1):
            m = (sg[i - 1] + sg[i + 1]) / 2
            if abs(sg[i] - m) > 4000 and abs(sg[i] - m) > 2.5 * (abs(sg[i - 1] - sg[i + 1]) + 1): sg[i] = int(m)
    for r, s in zip(romans, segs): print(f"   {len(s) / SR:5.2f}s  {r[:60]}")
    print(f"  total {total:.1f}s")
    return [(s, timings(s, r)) for s, r in zip(segs, romans)]
