"""Gera o loop do "aspirador" do OM 926 LA (O 500 U rigido).

O usuario pediu em 08/11/2026 o zumbido caracteristico do motor real, "parecido com um
aspirador de po": e o ronco de ar da admissao/compressor do turbo, um tom que sobe com a
rotacao misturado com muito sopro de ar. O motor em si continua sendo o som do jogo
(i6dt_12800cc_stock_2014_01_mn_eng/_exh); este loop e so uma camada por cima, tocada pelo
controlador lua/controller/mi5_aspirador.lua (o pitch segue a rotacao e a turbina).

No pitch 1.0 o loop tem:
  - tom do rotor em 1.100 Hz, harmonicos 2x (-7 dB) e 3x (-14 dB), cada um com uma parte
    firme e uma parte espalhada (~6 Hz), para nao soar como um apito eletronico;
  - um zumbido de motor eletrico de aspirador em 0,5x (-10 dB), que da o "corpo" grave;
  - sopro de ar largo (300 Hz-8 kHz, pico perto de 1,6 kHz), 3 dB abaixo dos tons: e o que
    faz soar como aspirador e nao como apito.
O loop tem 4,8 s e todos os componentes caem em bins exatos, entao a emenda nao aparece.

Uso (Python com numpy e ffmpeg no PATH ou em FFMPEG):
  python gen_om926_aspirador.py [--wav <arquivo.wav>]
Grava vehicles/mi5_o500u/sounds/om926/aspirador.ogg (e a copia em mod/).
"""
import os
import shutil
import subprocess
import sys
import tempfile
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BLEND = os.path.dirname(HERE)  # .../Referências/Mi5 MBB O500U Blend


def find_root():
    # o projeto ja morou em mi_v2/Mi5 MBB O500U Blend e hoje mora em mi_v2/Referências/...
    d = BLEND
    for _ in range(3):
        d = os.path.dirname(d)
        if os.path.isdir(os.path.join(d, "vehicles", "mi5_o500u")):
            return d
    sys.exit("pasta vehicles/mi5_o500u nao encontrada acima de " + BLEND)


ROOT = find_root()
SUB = "sounds/om926"
OUTS = [
    os.path.join(ROOT, "vehicles", "mi5_o500u", SUB),
    os.path.join(BLEND, "mod", "vehicles", "mi5_o500u", SUB),
]
FILE = "aspirador.ogg"
ROTOR_HZ = 1100.0  # tom principal no pitch 1.0 (o controlador conta com ela)

SR = 44100
LOOP_S = 4.8
N = int(round(SR * LOOP_S))
SEED = 926
TONES = [(ROTOR_HZ * 0.5, -10.0), (ROTOR_HZ, 0.0), (ROTOR_HZ * 2, -7.0), (ROTOR_HZ * 3, -14.0)]  # Hz, dB
STEADY = 0.5
SPREAD_HZ = 6.0
AIR_DB = -3.0
LOOP_RMS_DB = -14.0


def rms(x):
    return np.sqrt(np.mean(x * x))


def synth():
    rng = np.random.default_rng(SEED)
    freqs = np.fft.rfftfreq(N, 1 / SR)
    df = freqs[1]
    tone = np.zeros(freqs.size, complex)
    for fc, db in TONES:
        a = 10 ** (db / 20)
        c = int(round(fc / df))
        tone[c] += a * np.sqrt(STEADY) * np.exp(2j * np.pi * rng.random())
        idx = np.arange(c - int(5 * SPREAD_HZ / df), c + int(5 * SPREAD_HZ / df) + 1)
        g = np.exp(-0.5 * ((freqs[idx] - fc) / SPREAD_HZ) ** 2)
        z = (rng.normal(size=idx.size) + 1j * rng.normal(size=idx.size)) * g
        tone[idx] += a * np.sqrt(1 - STEADY) * z / np.sqrt(np.sum(np.abs(z) ** 2))
    t = np.fft.irfft(tone, N)
    t /= rms(t)

    f = np.maximum(freqs, 1.0)
    hp = (f / 300.0) ** 4 / (1 + (f / 300.0) ** 4)
    lp = 1 / (1 + (f / 8000.0) ** 4)
    pk = 1 / (1 + 0.8 ** 2 * (f / 1600.0 - 1600.0 / f) ** 2)
    air = np.fft.irfft(np.sqrt(hp * lp) * (0.3 + pk) * (rng.normal(size=f.size) + 1j * rng.normal(size=f.size)), N)
    x = t + 10 ** (AIR_DB / 20) * air / rms(air)
    return x * 10 ** (LOOP_RMS_DB / 20) / rms(x)


def write_wav(path, x):
    pcm = np.clip(np.round(x * 32767), -32768, 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def find_ffmpeg():
    exe = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    if not exe:
        sys.exit("ffmpeg nao encontrado (defina FFMPEG)")
    return exe


def main():
    args = sys.argv[1:]
    x = synth()
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "loop.wav")
        write_wav(wav, x)
        os.makedirs(OUTS[0], exist_ok=True)
        subprocess.run([find_ffmpeg(), "-v", "error", "-y", "-i", wav, "-c:a", "libvorbis", "-q:a", "6",
                        os.path.join(OUTS[0], FILE)], check=True)
    for out in OUTS[1:]:
        os.makedirs(out, exist_ok=True)
        shutil.copy(os.path.join(OUTS[0], FILE), out)
    for out in OUTS:
        print("gravado:", os.path.join(out, FILE))
    if "--wav" in args:
        write_wav(args[args.index("--wav") + 1], x)


if __name__ == "__main__":
    main()
