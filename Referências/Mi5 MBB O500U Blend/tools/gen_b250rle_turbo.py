"""Gera o loop dos assobios do Volvo D8C (configuracao B250RLE).

Quem toca e o controlador lua/controller/mi5_turbo_d8c.lua, com duas fontes deste mesmo
loop: o assobio de marcha lenta (segue a rotacao do motor e so aparece perto da lenta;
lembra o cambio) e o do turbo (segue a rotacao da turbina). O som do motor em si e o do
jogo (I6D_3_engine no motor, i6dt_12800cc_stock_2014_01_mn_exh no escape; ver
gen_volvo_jbeam.py). Na gravacao do B250RLE real (de dentro do onibus, 24/10/2026)
aparecem tons de ~4,4 e ~7,4 kHz.

No pitch 1.0 o loop tem:
  - tom principal em 4.400 Hz e um segundo tom em 1,68 x (7.400 Hz), 8 dB abaixo, cada
    um com uma parte firme e uma parte espalhada (~3 Hz), que da o "brilho" do assobio;
  - sopro de ar em volta (1,5-9 kHz, pico perto do tom), 12 dB abaixo do assobio: e o que
    faz o "aspirador".
O loop tem 4,8 s e todos os componentes caem em bins exatos, entao a emenda nao aparece.

Uso (Python com numpy e ffmpeg no PATH ou em FFMPEG):
  python gen_b250rle_turbo.py [--wav <arquivo.wav>]
Grava vehicles/mi5_o500u/sounds/b250rle/turbo_assobio.ogg (e a copia em mod/).
"""
import os
import shutil
import subprocess
import sys
import tempfile
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))  # .../mi_v2
SUB = "sounds/b250rle"
OUTS = [
    os.path.join(ROOT, "vehicles", "mi5_o500u", SUB),
    os.path.normpath(os.path.join(HERE, "..", "mod", "vehicles", "mi5_o500u", SUB)),
]
FILE = "turbo_assobio.ogg"
GAME_FILE = "vehicles/mi5_o500u/" + SUB + "/" + FILE  # o gen_volvo_jbeam.py passa isso ao controlador
WHISTLE_HZ = 4400.0  # frequencia do tom principal no pitch 1.0 (o controlador conta com ela)

SR = 44100
LOOP_S = 4.8
N = int(round(SR * LOOP_S))
SEED = 250
TONES = [(WHISTLE_HZ, 0.0), (WHISTLE_HZ * 1.68, -8.0)]  # Hz, dB
STEADY = 0.45  # fracao de energia do tom no bin exato; o resto espalhado
SPREAD_HZ = 3.0
AIR_DB = -12.0  # sopro em relacao ao assobio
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
    hp = (f / 1500.0) ** 4 / (1 + (f / 1500.0) ** 4)
    lp = 1 / (1 + (f / 9000.0) ** 4)
    pk = 1 / (1 + 1.5 ** 2 * (f / WHISTLE_HZ - WHISTLE_HZ / f) ** 2)
    air = np.fft.irfft(np.sqrt(hp * lp) * (0.4 + pk) * (rng.normal(size=f.size) + 1j * rng.normal(size=f.size)), N)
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
    for out in OUTS[1:]:  # mesma copia (o Vorbis sorteia o numero de serie a cada codificacao)
        os.makedirs(out, exist_ok=True)
        shutil.copy(os.path.join(OUTS[0], FILE), out)
    for out in OUTS:
        print("gravado:", os.path.join(out, FILE))
    if "--wav" in args:
        write_wav(args[args.index("--wav") + 1], x)


if __name__ == "__main__":
    main()
