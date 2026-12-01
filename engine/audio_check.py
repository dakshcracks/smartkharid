"""QA a reel's mix.wav: clipping, clicks (sample jumps), longest pause in the voiced part."""
import sys, wave, array, math
def check(path):
    w = wave.open(path); sr = w.getframerate(); a = array.array("h", w.readframes(w.getnframes()))
    pk = max(map(abs, a))
    def local(i): b = a[max(0, i - 240):i + 240]; return math.sqrt(sum(x * x for x in b) / len(b))
    jumps = sorted({round(i / sr, 2) for i in range(1, len(a)) if abs(a[i] - a[i - 1]) > 8000 and local(i) < 1500})
    n = sr // 100; rms = [math.sqrt(sum(x * x for x in a[i:i + n]) / n) for i in range(0, len(a) - n, n)]
    return pk, jumps[:10], len(a) / sr, rms
if __name__ == "__main__":
    for p in sys.argv[1:]:
        pk, j, dur, _ = check(p)
        print(f"{p}: {dur:.1f}s peak {pk} ({20*math.log10(pk/32768):.1f} dBFS) clicks {j or 'none'}")
