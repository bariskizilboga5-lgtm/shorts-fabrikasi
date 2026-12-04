"""Türkçe seslendirme: Google Cloud TTS (en doğal) > Microsoft Edge TTS (ücretsiz) > espeak (yedek).

Üretilen sesler onbellek/ses klasöründe saklanır; aynı cümle için tekrar ücret ödenmez.
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import os
import shutil
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

KOK = Path(__file__).resolve().parent
ONBELLEK = KOK / "onbellek" / "ses"


def _ayar() -> dict:
    return json.loads((KOK / "ayarlar.json").read_text(encoding="utf-8"))


def google_anahtari() -> str | None:
    return os.environ.get("GOOGLE_TTS_API_KEY") or _ayar().get("google_tts_api_anahtari") or None


def _google(metin: str, hedef: Path, ses: str, hiz: float) -> None:
    """Önce seçilen ses + hız; reddedilirse hızsız, sonra yedek WaveNet sesi denenir."""
    denemeler = [(ses, hiz), (ses, None), ("tr-TR-Wavenet-E", hiz)]
    son_hata = None
    for s_ad, s_hiz in denemeler:
        try:
            return _google_istek(metin, hedef, s_ad, s_hiz)
        except RuntimeError as e:
            son_hata = e
            if " 400" not in str(e):
                raise
    raise son_hata


def _google_istek(metin: str, hedef: Path, ses: str, hiz: float | None) -> None:
    anahtar = google_anahtari()
    ayar = {"audioEncoding": "LINEAR16", "sampleRateHertz": 48000}
    if hiz:
        ayar["speakingRate"] = hiz
    govde = {
        "input": {"text": metin},
        "voice": {"languageCode": "tr-TR", "name": ses},
        "audioConfig": ayar,
    }
    basliklar = {"Content-Type": "application/json"}
    if anahtar:
        basliklar["X-Goog-Api-Key"] = anahtar
    istek = urllib.request.Request("https://texttospeech.googleapis.com/v1/text:synthesize",
                                   data=json.dumps(govde).encode(), headers=basliklar)
    try:
        with urllib.request.urlopen(istek, timeout=60) as r:
            veri = json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Google TTS hatası  {e.code}: {e.read().decode()[:400]}") from e
    hedef.write_bytes(base64.b64decode(veri["audioContent"]))


def _edge(metin: str, hedef: Path, ses: str, hiz: float) -> None:
    import edge_tts

    async def calis():
        oran = f"{int(round((hiz - 1) * 100)):+d}%"
        await edge_tts.Communicate(metin, ses, rate=oran, proxy=os.environ.get("HTTPS_PROXY") or None).save(str(hedef) + ".mp3")
    asyncio.run(calis())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(hedef) + ".mp3", "-ar", "48000", str(hedef)], check=True)
    Path(str(hedef) + ".mp3").unlink()


def _espeak(metin: str, hedef: Path, hiz: float) -> None:
    subprocess.run(["espeak-ng", "-v", "tr", "-s", str(int(165 * hiz)), "-w", str(hedef), metin], check=True)


def sure(yol: Path) -> float:
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                 str(yol)], capture_output=True, text=True, check=True).stdout)


def seslendir(metin: str) -> tuple[Path, float, str]:
    """(wav yolu, süre saniye, kullanılan motor) döner."""
    a = _ayar()
    sira = a.get("ses_motorlari", ["google", "edge", "espeak"])
    ONBELLEK.mkdir(parents=True, exist_ok=True)
    hatalar = []
    for motor in sira:
        ses = {"google": a.get("google_ses", "tr-TR-Chirp3-HD-Charon"),
               "edge": a.get("edge_ses", "tr-TR-AhmetNeural"), "espeak": "tr"}[motor]
        hiz = float(a.get("konusma_hizi", 1.08))
        anahtar = hashlib.sha1(f"{motor}|{ses}|{hiz}|{metin}".encode()).hexdigest()[:16]
        yol = ONBELLEK / f"{anahtar}.wav"
        if yol.exists():
            return yol, sure(yol), motor
        try:
            if motor == "google":
                if not google_anahtari():
                    raise RuntimeError("Google API anahtarı yok")
                _google(metin, yol, ses, hiz)
            elif motor == "edge":
                _edge(metin, yol, ses, hiz)
            elif motor == "espeak":
                if not shutil.which("espeak-ng"):
                    raise RuntimeError("espeak-ng kurulu değil")
                _espeak(metin, yol, hiz)
            return yol, sure(yol), motor
        except Exception as e:
            yol.unlink(missing_ok=True)
            hatalar.append(f"{motor}: {e}")
    raise RuntimeError("Hiçbir seslendirme motoru çalışmadı:\n" + "\n".join(hatalar))
