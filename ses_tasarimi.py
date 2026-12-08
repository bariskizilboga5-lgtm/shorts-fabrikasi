"""Kodla sentezlenen ses efektleri, ortam müziği ve son miks.

Hiçbir dış ses dosyası gerekmez; tüm efektler matematiksel olarak üretilir.
muzik/ klasöründe dosya varsa ortam müziği yerine o kullanılır.
"""
from __future__ import annotations

import random
import subprocess
import wave
from pathlib import Path

import numpy as np
from scipy import signal

SR = 48000


# ----------------------------------------------------------------- yardımcılar
def _t(sure): return np.arange(int(sure * SR)) / SR


def _zarf(n, atak=0.01, birakma=0.2, egri=3.0):
    t = np.linspace(0, 1, n)
    a = max(1, int(atak * SR))
    z = np.ones(n)
    z[:a] = np.linspace(0, 1, a)
    b = max(1, int(birakma * SR))
    if b < n:
        z[-b:] *= np.linspace(1, 0, b) ** egri
    return z


def _bant(x, alt, ust, derece=2):
    sos = signal.butter(derece, [alt, ust], btype="band", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def _alcak(x, kesim, derece=2):
    return signal.sosfilt(signal.butter(derece, kesim, btype="low", fs=SR, output="sos"), x)


def _yuksek(x, kesim, derece=2):
    return signal.sosfilt(signal.butter(derece, kesim, btype="high", fs=SR, output="sos"), x)


def _norm(x, tepe=0.9):
    m = np.max(np.abs(x)) or 1
    return x / m * tepe


def _stereo(x, pan=0.0):
    sol, sag = np.sqrt(0.5 * (1 - pan)), np.sqrt(0.5 * (1 + pan))
    return np.stack([x * sol, x * sag], axis=1)


def _kayan_filtre(gurultu, f0, f1, q=2.0, parca=256):
    """Merkez frekansı f0'dan f1'e kayan bant geçiren (whoosh için)."""
    cikti = np.zeros_like(gurultu)
    n = len(gurultu)
    zi = None
    for i in range(0, n, parca):
        f = f0 * (f1 / f0) ** (i / n)
        bw = f / q
        sos = signal.butter(2, [max(30, f - bw / 2), min(SR / 2 - 100, f + bw / 2)], btype="band", fs=SR, output="sos")
        if zi is None:
            zi = signal.sosfilt_zi(sos) * 0
        cikti[i:i + parca], zi = signal.sosfilt(sos, gurultu[i:i + parca], zi=zi)
    return cikti


# ----------------------------------------------------------------- efektler
def whoosh(sure=0.75, yukari=True):
    n = int(sure * SR)
    g = np.random.randn(n)
    f0, f1 = (300, 4500) if yukari else (4000, 250)
    x = _kayan_filtre(g, f0, f1, q=1.6)
    t = np.linspace(0, 1, n)
    zarf = np.sin(np.pi * t ** 0.7) ** 2
    x = _norm(x * zarf, 0.8)
    pan = np.linspace(-0.7, 0.7, n)
    return np.stack([x * np.sqrt(0.5 * (1 - pan)), x * np.sqrt(0.5 * (1 + pan))], axis=1)


def darbe(sure=1.6):
    """Sinematik 'boom': alçak frekans gövde + parlak çıt."""
    t = _t(sure)
    frek = 38 + 50 * np.exp(-t * 18)
    govde = np.sin(2 * np.pi * np.cumsum(frek) / SR) * np.exp(-t * 3.2)
    gurultu = _alcak(np.random.randn(len(t)), 900) * np.exp(-t * 14) * 0.6
    cit = _yuksek(np.random.randn(len(t)), 2500) * np.exp(-t * 60) * 0.35
    x = govde + gurultu + cit
    x = np.tanh(x * 1.6)
    return _stereo(_norm(x, 0.95))


def yukselis(sure=2.0):
    """Gerilim yükselişi (riser) - cevap açıklanmadan önce."""
    n = int(sure * SR)
    t = np.linspace(0, 1, n)
    g = _kayan_filtre(np.random.randn(n), 400, 7000, q=3)
    frek = 180 * (5 ** t)
    ton = signal.sawtooth(2 * np.pi * np.cumsum(frek) / SR) * 0.25
    ton = _alcak(ton, 3000)
    zarf = t ** 2.2
    x = (g * 0.8 + ton) * zarf
    x[-int(0.02 * SR):] *= np.linspace(1, 0, int(0.02 * SR))
    return _stereo(_norm(x, 0.7))


def tik(yuksek=True):
    t = _t(0.09)
    f = 2400 if yuksek else 1600
    x = np.sin(2 * np.pi * f * t) * np.exp(-t * 70)
    x += _yuksek(np.random.randn(len(t)), 3000) * np.exp(-t * 300) * 0.5
    return _stereo(_norm(x, 0.6))


def zil():
    """Doğru cevap: iki notalı parlak çan."""
    cikti = np.zeros((int(1.6 * SR), 2))
    for gecikme, temel in ((0.0, 880.0), (0.11, 1318.5)):
        t = _t(1.6 - gecikme)
        x = sum(a * np.sin(2 * np.pi * temel * k * t) * np.exp(-t * (3 + k * 2))
                for k, a in ((1, 1), (2.0, 0.5), (3.0, 0.25), (4.2, 0.12)))
        b = int(gecikme * SR)
        cikti[b:b + len(x)] += _stereo(x * 0.5)
    return cikti / np.max(np.abs(cikti)) * 0.75


def pop():
    t = _t(0.12)
    frek = 500 + 900 * (1 - np.exp(-t * 60))
    x = np.sin(2 * np.pi * np.cumsum(frek) / SR) * np.exp(-t * 35)
    return _stereo(_norm(x, 0.5))


def damga():
    """Efsane/Gerçek damgası: darbe + metalik çınlama."""
    d = darbe(1.2)
    t = _t(1.2)
    metal = sum(np.sin(2 * np.pi * f * t) for f in (310, 742, 1210, 1876)) * np.exp(-t * 6) * 0.15
    d[:, 0] += metal
    d[:, 1] += metal
    return d / np.max(np.abs(d)) * 0.95


def kaydir():
    """Kısa arayüz 'swish'."""
    n = int(0.28 * SR)
    x = _kayan_filtre(np.random.randn(n), 2000, 6000, q=2)
    x *= np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    return _stereo(_norm(x, 0.45), 0.2)


EFEKTLER = {
    "whoosh": whoosh, "whoosh_asagi": lambda: whoosh(0.8, False), "darbe": darbe,
    "yukselis": yukselis, "tik": tik, "tok": lambda: tik(False), "zil": zil,
    "pop": pop, "damga": damga, "kaydir": kaydir,
}


# ----------------------------------------------------------------- ortam müziği
def ortam(sure: float, tohum: int = 0, ruh: str = "gizem") -> np.ndarray:
    """Yavaş değişen akorlardan sinematik ortam katmanı + yumuşak nabız."""
    r = random.Random(tohum)
    akorlar = {
        "gizem": [[50, 57, 62, 65, 69], [46, 53, 58, 62, 65], [43, 50, 55, 58, 62], [45, 52, 57, 61, 64]],
        "epik":  [[45, 52, 57, 60, 64], [41, 48, 53, 57, 60], [43, 50, 55, 59, 62], [40, 47, 52, 55, 59]],
    }[ruh]
    r.shuffle(akorlar)
    n = int(sure * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    akor_suresi = 6.0
    for i in range(int(sure / akor_suresi) + 2):
        akor = akorlar[i % len(akorlar)]
        bas = int((i * akor_suresi - 1.5) * SR)
        uz = int((akor_suresi + 3) * SR)
        b0, b1 = max(0, bas), min(n, bas + uz)
        if b1 <= b0:
            continue
        tt = np.arange(b1 - b0) / SR
        zarf = np.sin(np.pi * np.clip((np.arange(b0, b1) - bas) / uz, 0, 1)) ** 1.5
        for nota in akor:
            f = 440 * 2 ** ((nota - 69) / 12)
            for detune in (-0.12, 0.12):
                ff = f * 2 ** (detune / 12)
                x[b0:b1] += (np.sin(2 * np.pi * ff * tt + r.random() * 6) * 0.6
                             + np.sin(4 * np.pi * ff * tt) * 0.15) * zarf
    x = _alcak(x, 1800)
    # yumuşak nabız (dakikada 90 vuruş, alçak tom)
    vurus = 60 / 90
    nabiz = np.zeros(n)
    tt = _t(0.4)
    kick = np.sin(2 * np.pi * (45 + 40 * np.exp(-tt * 25)) * tt) * np.exp(-tt * 9)
    for k in range(int(sure / vurus)):
        b = int(k * vurus * SR)
        e = min(n, b + len(kick))
        nabiz[b:e] += kick[:e - b] * (1.0 if k % 4 == 0 else 0.55)
    # hafif hava katmanı (cızırtısız: yumuşak alçak geçiren)
    hava = _bant(np.random.randn(n), 150, 900) * (0.5 + 0.5 * np.sin(2 * np.pi * t / 9)) * 0.08
    x = _norm(x, 0.5) + nabiz * 0.28 + hava
    giris = min(n, int(1.5 * SR))
    x[:giris] *= np.linspace(0, 1, giris)
    cikis = min(n, int(2.0 * SR))
    x[-cikis:] *= np.linspace(1, 0, cikis)
    return _stereo(x)


def modern_beat(sure: float, tohum: int = 0, ruh: str = "gizem", drop_sn: float = 3.0, bpm: float = 100) -> np.ndarray:
    """Modern, ritimli arka plan müziği: pad akorları + sub bas + kick/clap/hi-hat.
    drop_sn'den önce sadece filtreli pad ve hafif hi-hat (gerilim), sonra tam beat."""
    r = random.Random(tohum)
    n = int(sure * SR)
    t = np.arange(n) / SR
    adim = 60 / bpm / 4  # 16'lık nota
    akorlar = {
        "gizem": [[57, 60, 64, 67], [53, 57, 60, 64], [48, 52, 55, 59], [55, 59, 62, 66]],
        "epik":  [[50, 57, 62, 65], [46, 53, 58, 62], [48, 55, 60, 64], [45, 52, 57, 61]],
    }.get(ruh, [[57, 60, 64, 67], [53, 57, 60, 64], [48, 52, 55, 59], [55, 59, 62, 66]])
    olcu = adim * 16
    pad = np.zeros(n)
    bas = np.zeros(n)
    for i in range(int(sure / olcu) + 1):
        akor = akorlar[i % len(akorlar)]
        b0 = int(i * olcu * SR)
        b1 = min(n, int((i + 1) * olcu * SR))
        if b0 >= n:
            break
        tt = np.arange(b1 - b0) / SR
        zarf = np.minimum(1, tt / 0.08) * np.minimum(1, (tt[::-1]) / 0.15)
        for nota in akor:
            f = 440 * 2 ** ((nota - 69) / 12)
            for d in (-0.08, 0.08):
                ff = f * 2 ** (d / 12)
                pad[b0:b1] += signal.sawtooth(2 * np.pi * ff * tt + r.random() * 6) * 0.12 * zarf
        kok = 440 * 2 ** ((akor[0] - 12 - 69) / 12)
        bas[b0:b1] += np.tanh(np.sin(2 * np.pi * kok * tt) * 1.8) * zarf
    pad = _alcak(pad, 2200)
    # davullar
    kick = np.zeros(n); clap = np.zeros(n); hat = np.zeros(n)
    tk = _t(0.45)
    k1 = np.sin(2 * np.pi * np.cumsum(45 + 110 * np.exp(-tk * 28)) / SR) * np.exp(-tk * 7)
    k1 = np.tanh(k1 * 2.2)
    tc = _t(0.25)
    c1 = _bant(np.random.randn(len(tc)), 900, 4500) * (np.exp(-tc * 22) + 0.4 * np.exp(-np.maximum(0, tc - 0.012) * 30) * (tc > 0.012))
    th = _t(0.06)
    h1 = _yuksek(np.random.randn(len(th)), 7000) * np.exp(-th * 90)
    ho = _yuksek(np.random.randn(len(_t(0.22))), 6500) * np.exp(-_t(0.22) * 14)
    def koy(iz, ses, sn, kaz=1.0):
        b = int(sn * SR)
        if b >= n:
            return
        e = min(n, b + len(ses))
        iz[b:e] += ses[:e - b] * kaz
    adimlar = int(sure / adim)
    for k in range(adimlar):
        sn = k * adim
        p16 = k % 16
        sonra = sn >= drop_sn
        if sonra and p16 in (0, 6, 8, 11):
            koy(kick, k1, sn, 1.0 if p16 in (0, 8) else 0.7)
        if sonra and p16 in (4, 12):
            koy(clap, c1, sn, 0.9)
        if p16 % 2 == 0 and (sonra or p16 % 4 == 0):
            koy(hat, h1, sn, 0.55 if p16 % 4 == 0 else 0.35)
        if sonra and p16 == 14 and (k // 16) % 2 == 1:
            koy(hat, ho, sn, 0.4)
    # sidechain: kick vurunca pad ve bas kısılır (modern "pompalama" etkisi)
    zarf_k = np.convolve(np.abs(kick), np.ones(int(0.01 * SR)) / int(0.01 * SR), mode="same")
    duck = 1 - 0.6 * np.clip(zarf_k * 3, 0, 1)
    duck = np.convolve(duck, np.ones(int(0.03 * SR)) / int(0.03 * SR), mode="same")
    once = t < drop_sn
    # drop öncesi: pad alçak geçiren filtreyle boğuk, bas yok
    pad_once = _alcak(pad, 700)
    pad_son = np.where(once, pad_once, pad)
    bas = np.where(once, 0, bas)
    x = _norm(pad_son, 0.35) * duck + _norm(bas, 0.45) * duck + _norm(kick, 0.9) * 0.9 + _norm(clap, 0.5) * 0.55 + _norm(hat, 0.3) * 0.5
    g = min(n, int(1.0 * SR)); x[:g] *= np.linspace(0, 1, g)
    c = min(n, int(2.0 * SR)); x[-c:] *= np.linspace(1, 0, c)
    return _stereo(np.tanh(x * 1.1) * 0.8)


# ----------------------------------------------------------------- dosya işlemleri
def wav_oku(yol: Path) -> np.ndarray:
    """Herhangi bir ses dosyasını 48k stereo float olarak okur (ffmpeg ile)."""
    ham = subprocess.run(["ffmpeg", "-v", "error", "-i", str(yol), "-f", "s16le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(ham, dtype="<i2").reshape(-1, 2).astype(np.float32) / 32768


def wav_yaz(yol: Path, x: np.ndarray) -> None:
    v = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(str(yol), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(v.tobytes())


def miksle(sure: float, konusmalar: list[tuple[float, Path]], efektler: list[tuple[float, str, float]],
           muzik: Path | None, hedef: Path, tohum: int = 0, ruh: str = "gizem", muzik_seviye: float = 0.22,
           drop_sn: float = 3.0) -> None:
    """konusmalar: (saniye, wav); efektler: (saniye, ad, kazanç). Müzik konuşma sırasında otomatik kısılır."""
    n = int(sure * SR) + SR
    ses = np.zeros((n, 2), np.float32)
    efekt = np.zeros((n, 2), np.float32)
    for bas, yol in konusmalar:
        x = wav_oku(yol)
        b = int(bas * SR)
        e = min(n, b + len(x))
        ses[b:e] += x[:e - b]
    onbellek = {}
    for bas, ad, kazanc in efektler:
        if ad not in onbellek:
            onbellek[ad] = EFEKTLER[ad]().astype(np.float32)
        x = onbellek[ad]
        b = int(bas * SR)
        e = min(n, b + len(x))
        if b < n:
            efekt[b:e] += x[:e - b] * kazanc

    if muzik:
        m = wav_oku(muzik)
        tekrar = int(np.ceil(n / len(m)))
        m = np.tile(m, (tekrar, 1))[:n]
        f = min(n, int(2 * SR))
        m[-f:] *= np.linspace(1, 0, f)[:, None]
        m = m / (np.max(np.abs(m)) or 1) * 0.6
    else:
        m = modern_beat(n / SR, tohum, ruh, drop_sn).astype(np.float32)
    if len(m) < n:
        m = np.pad(m, ((0, n - len(m)), (0, 0)))
    m = m[:n]

    # ducking: konuşma varken müzik ~%45'e iner
    zarf = np.abs(ses).max(axis=1)
    pencere = int(0.25 * SR)
    zarf = np.convolve(zarf, np.ones(pencere) / pencere, mode="same")
    zarf = np.clip(zarf * 12, 0, 1)
    duck = 1 - 0.55 * zarf
    toplam = ses * 1.0 + efekt * 0.55 + m * muzik_seviye * duck[:, None]
    toplam = toplam[: int(sure * SR)]
    ara = hedef.with_suffix(".ham.wav")
    wav_yaz(ara, toplam / max(1.0, np.max(np.abs(toplam)) / 0.98))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(ara), "-af", "loudnorm=I=-14:TP=-1.5:LRA=9",
                    "-ar", str(SR), "-ac", "2", str(hedef)], check=True)
    ara.unlink()
