"""Sürekli çalışan otomatik üretim.

ayarlar.json'daki "uretim_saatleri"nde birer video üretir (sırayla sıralama / quiz / efsane).
Senaryo stoğu azalınca Claude ile yenilerini yazdırır (ANTHROPIC_API_KEY varsa).
"youtube_otomatik_yukle": true ise videoyu YouTube'a da yükler.

Çalıştır:  python otomatik.py           (açık kaldığı sürece çalışır)
Tek tur:   python otomatik.py --simdi   (hemen 1 video üretip çıkar; Görev Zamanlayıcı / cron için)
"""
import argparse
import json
import os
import subprocess
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

KOK = Path(__file__).resolve().parent
AYAR = json.loads((KOK / "ayarlar.json").read_text(encoding="utf-8"))
KAYIT = KOK / "otomatik.log"

import video_yap  # noqa: E402


def log(mesaj: str) -> None:
    satir = f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {mesaj}"
    print(satir, flush=True)
    with open(KAYIT, "a", encoding="utf-8") as f:
        f.write(satir + "\n")


def stok_kontrol() -> None:
    kalan = len(video_yap.bekleyen_senaryolar())
    if kalan > AYAR.get("stok_esigi", 3) or not AYAR.get("stok_azalinca_claude_ile_uret", True):
        return
    if not os.environ.get("ANTHROPIC_API_KEY"):
        log(f"Senaryo stoğu azaldı ({kalan}). Otomatik yazdırmak için ANTHROPIC_API_KEY ayarla.")
        return
    log(f"Stok azaldı ({kalan}); Claude ile yeni senaryolar yazdırılıyor...")
    subprocess.run([sys.executable, str(KOK / "claude_icerik.py"), "--tur", "hepsi",
                    "--adet", str(AYAR.get("claude_tur_basina_adet", 2))], check=False)


def bir_tur() -> None:
    stok_kontrol()
    bekleyen = video_yap.bekleyen_senaryolar()
    if not bekleyen:
        log("Üretilecek senaryo kalmadı.")
        return
    # formatları dönüşümlü kullan (izleyici her gün aynı formatı görmesin)
    son_dosya = KOK / "veri" / "son_tur.txt"
    son_tur = son_dosya.read_text().strip() if son_dosya.exists() else ""
    bekleyen.sort(key=lambda y: json.loads(y.read_text(encoding="utf-8"))["tur"] == son_tur)
    y = bekleyen[0]
    try:
        yol = video_yap.uret(y)
        s = json.loads(y.read_text(encoding="utf-8"))
        video_yap.uretildi_isaretle(s["id"])
        son_dosya.write_text(s["tur"])
        log(f"Üretildi: {yol}")
        if AYAR.get("youtube_otomatik_yukle"):
            from yukle_youtube import yukle
            yukle(yol)
            log("YouTube'a yüklendi.")
    except Exception:
        log("HATA:\n" + traceback.format_exc())


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--simdi", action="store_true")
    if p.parse_args().simdi:
        bir_tur()
        return
    saatler = AYAR.get("uretim_saatleri", ["09:00", "15:00", "20:00"])
    log(f"Otomatik mod başladı. Üretim saatleri: {', '.join(saatler)}")
    yapilan = set()
    while True:
        simdi = datetime.now()
        anahtar = f"{simdi:%Y-%m-%d %H:%M}"
        if f"{simdi:%H:%M}" in saatler and anahtar not in yapilan:
            yapilan.add(anahtar)
            bir_tur()
        time.sleep(20)


if __name__ == "__main__":
    main()
