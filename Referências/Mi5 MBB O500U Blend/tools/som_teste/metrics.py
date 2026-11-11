# Per capture: A-weighted level, firing-order AM ("estouro") and order balance, for idle and load windows.
# usage: metrics.py <capdir> <logdir> name [name...] ; windows in script time: idle 0.5-4.5, load 7-17
import sys, json, wave, numpy as np
capdir, logdir = sys.argv[1], sys.argv[2]
def aw(f):
    f2 = np.maximum(f, 1) ** 2
    ra = 12194**2 * f2**2 / ((f2 + 20.6**2) * np.sqrt((f2 + 107.7**2) * (f2 + 737.9**2)) * (f2 + 12194**2))
    return 20 * np.log10(ra + 1e-20) + 2.0
def laeq(seg, sr):
    S = np.abs(np.fft.rfft(seg)) ** 2; f = np.fft.rfftfreq(len(seg), 1 / sr)
    return 10 * np.log10((S * 10 ** (aw(f) / 10)).sum() / len(seg) ** 2 * 2 + 1e-30)
def tracked(x, sr, lt, lrpm, t0, t1, off):
    t = np.arange(int((t0 + off) * sr), int((t1 + off) * sr)) / sr
    rpm = np.interp(t - off, lt, lrpm)
    ph = np.cumsum(rpm / 120.0) / sr; npc = 2048
    u = np.arange(ph[0], ph[-1], 1 / npc)
    seg = x[int((t0 + off) * sr):int((t1 + off) * sr)]
    y = np.interp(u, ph, seg); n = len(y) - len(y) % npc
    s = np.abs(np.fft.rfft(y[:n] * np.hanning(n))); o = np.fft.rfftfreq(n, 1 / npc)
    return seg, ph, u, n, s, o
def am(seg, ph, u, n, o, sr, lo, hi, k=6):
    A = np.fft.fft(seg); N = len(seg); hh = np.zeros(N); hh[0] = 1; hh[1:(N + 1) // 2] = 2
    ff = np.fft.fftfreq(N, 1 / sr); A[(np.abs(ff) < lo) | (np.abs(ff) > hi)] = 0
    env = np.abs(np.fft.ifft(A * hh)); e = np.interp(u, ph, env)[:n]
    es = np.abs(np.fft.rfft((e - e.mean()) * np.hanning(n))) / n * 4
    return es[np.abs(o - k) < 0.1].max() / e.mean()
def knock(seg, ph, u, n, o, sr):
    S = np.abs(np.fft.rfft(seg)) ** 2; f = np.fft.rfftfreq(len(seg), 1 / sr); W = 10 ** (aw(f) / 10)
    band = (S * W)[(f > 800) & (f < 5000)].sum() / (S * W).sum()
    return 10 * np.log10(band) + 20 * np.log10(am(seg, ph, u, n, o, sr, 800, 5000) + 1e-9)
print("%-10s %6s %6s | %5s %5s %5s | %5s %5s | orders@load (rel max): 1.5  3  4.5  6  9  12 | HF/total A dB" % ("name", "LAidl", "LAld", "AMi2k", "AMi.8", "AMi.3", "AMl2k", "AMl.8"))
for name in sys.argv[3:]:
    w = wave.open("%s/%s.wav" % (capdir, name)); sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(float).reshape(-1, 2).mean(1) / 32768
    rows = np.array(json.load(open("%s/%s.json" % (logdir, name))))
    lt, lrpm = rows[:, 8], rows[:, 1]  # wall clock
    g2w = lambda g: float(np.interp(g, rows[:, 0], rows[:, 8]))
    best = None
    for off in np.arange(0.2, 2.5, 0.05):
        seg, ph, u, n, s, o = tracked(x, sr, lt, lrpm, g2w(7), g2w(17), off)
        e = sum(s[np.abs(o - k) < 0.1].max() for k in (6, 12, 18))
        if best is None or e > best[0]: best = (e, off)
    off = best[1]
    res = {}
    for tag, (t0, t1) in (("i", (0.5, 4.5)), ("l", (7, 17))):
        seg, ph, u, n, s, o = tracked(x, sr, lt, lrpm, g2w(t0), g2w(t1), off)
        res[tag] = (laeq(seg, sr), am(seg, ph, u, n, o, sr, 2000, 5000), am(seg, ph, u, n, o, sr, 800, 2000), am(seg, ph, u, n, o, sr, 300, 800), s, o, seg, knock(seg, ph, u, n, o, sr))
    s, o, seg = res["l"][4], res["l"][5], res["l"][6]
    ref = max(s[np.abs(o - k) < 0.1].max() for k in range(2, 30))
    ords = " ".join("%3.0f" % (20 * np.log10(s[np.abs(o - k) < 0.1].max() / ref)) for k in (3, 6, 9, 12, 18, 24))
    S = np.abs(np.fft.rfft(seg)) ** 2; f = np.fft.rfftfreq(len(seg), 1 / sr); W = 10 ** (aw(f) / 10)
    hf = 10 * np.log10((S * W)[f > 1500].sum() / (S * W).sum())
    print("%-10s %6.1f %6.1f | %5.2f %5.2f %5.2f | %5.2f %5.2f | %s | %5.1f | KI idle %5.1f load %5.1f" % (name, res["i"][0], res["l"][0], res["i"][1], res["i"][2], res["i"][3], res["l"][1], res["l"][2], ords, hf, res["i"][7], res["l"][7]))
