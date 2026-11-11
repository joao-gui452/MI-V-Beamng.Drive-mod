# Whistle tracking: strongest tone 1.5-10 kHz per 0.5 s, its A level vs total A, with rpm/spool from the log.
import sys, json, wave, numpy as np
wav, log, off = sys.argv[1], sys.argv[2], float(sys.argv[3])
w = wave.open(wav); sr = w.getframerate()
x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(float).reshape(-1, 2).mean(1) / 32768
rows = np.array(json.load(open(log)))
def aw(f):
    f2 = np.maximum(f, 1) ** 2
    ra = 12194**2 * f2**2 / ((f2 + 20.6**2) * np.sqrt((f2 + 107.7**2) * (f2 + 737.9**2)) * (f2 + 12194**2))
    return 20 * np.log10(ra + 1e-20) + 2.0
nfft = 8192; win = np.hanning(nfft); f = np.fft.rfftfreq(nfft, 1 / sr); W = 10 ** (aw(f) / 10)
m = (f > 1500) & (f < 10000)
step = sr // 2
for i in range(0, len(x) - nfft, step):
    t = i / sr + nfft / 2 / sr - off  # wall time of the script
    if t < -1 or t > rows[-1, 8] + 1: continue
    P = np.abs(np.fft.rfft(x[i:i + nfft] * win)) ** 2
    L = 10 * np.log10(P[m] + 1e-30); loc = L - np.convolve(L, np.ones(61) / 61, 'same')
    j = np.argmax(loc)
    k = np.where(m)[0][j]
    tone = (P[k - 3:k + 4] * W[k - 3:k + 4]).sum(); tot = (P * W).sum()
    r = rows[np.argmin(np.abs(rows[:, 8] - t))]
    print("t=%5.1f rpm %5.0f gear %d thr %.0f spool %.2f | tone %5.0f Hz +%4.1f dB, toneA/totalA %6.1f dB | LA %6.1f" % (
        t, r[1], r[3], r[5], r[6] / 0.25, f[k], loc[j], 10 * np.log10(tone / tot), 10 * np.log10(tot / nfft**2 * 2 / 0.375)))
