"""Sahneler için gerçek görüntü bulur: Pixabay videoları/fotoğrafları ve Wikimedia Commons fotoğrafları.

Senaryodaki her öğe isteğe bağlı bir "gorsel" alanı taşıyabilir:
    "gorsel": {"ara": "sahara desert dunes aerial", "wiki": "Burj Khalifa"}
- wiki: belirli bir yapı/yer (gerçek fotoğrafı Wikimedia Commons'tan alınır)
- ara:  genel İngilizce arama terimi (Pixabay'de önce video, sonra fotoğraf aranır)
Alan yoksa öğenin adı/etiketi Türkçe aramayla kullanılır.

Hiçbir şey bulunamazsa None döner; video o sahnede 3D haritayla devam eder.
Bulunan dosyalar onbellek/medya altında saklanır; aynı arama ikinci kez indirilmez.
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import time
from pathlib import Path

import requests

KOK = Path(__file__).resolve().parent
ONBELLEK = KOK / "onbellek" / "medya"
UA = {"User-Agent": "ShortsFabrikasi/1.0 (otomatik egitim videolari)"}
EN_FAZLA_MB = 90
# Wikimedia'da istenmeyen fotoğraf türleri (dosya adına göre)
YASAK_KELIMELER = ("map", "harita", "logo", "flag", "diagram", "plan", "coat of arms", "detail", "interior", "inside",
                   "lobby", "plaque", "sign ", "construction", "model", "drawing", "stamp", "coin", "closeup", "close-up",
                   "clock face", "night lights", "panorama", "svg")


def _anahtar() -> str:
    return os.environ.get("PIXABAY_API_KEY", "").strip()


def _ozet(*parcalar: str) -> str:
    return hashlib.sha1("|".join(parcalar).encode("utf-8")).hexdigest()[:16]


def _getir_json(url: str, params: dict) -> dict | None:
    hata: object = "çok fazla istek (429)"
    for deneme in range(3):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=30)
            if r.status_code == 429:
                time.sleep(5 * (deneme + 1))
                continue
            r.raise_for_status()
            return r.json()
        except Exception as e:  # ağ hatası: birkaç kez dene, sonra vazgeç
            hata = e
            time.sleep(2)
    # hata metni adresi (ve API anahtarını) içerebilir; yalnızca türünü yaz
    durum = getattr(getattr(hata, "response", None), "status_code", "")
    print(f"    ! görsel araması başarısız ({url.split('/')[2]}): {type(hata).__name__} {durum}".rstrip())
    return None


def _indir(url: str, hedef: Path) -> bool:
    if hedef.exists() and hedef.stat().st_size > 0:
        return True
    hedef.parent.mkdir(parents=True, exist_ok=True)
    gecici = hedef.with_suffix(hedef.suffix + ".part")
    try:
        with requests.get(url, headers=UA, timeout=120, stream=True) as r:
            r.raise_for_status()
            boyut = 0
            with open(gecici, "wb") as f:
                for parca in r.iter_content(1 << 20):
                    boyut += len(parca)
                    if boyut > EN_FAZLA_MB << 20:
                        raise ValueError("dosya çok büyük")
                    f.write(parca)
        gecici.replace(hedef)
        return True
    except Exception as e:
        print(f"    ! indirilemedi: {type(e).__name__}")
        gecici.unlink(missing_ok=True)
        return False


# ----------------------------------------------------------------- Pixabay
# Aramada konuyu belirlemeyen genel kelimeler; geri kalan her kelime görüntünün etiketlerinde geçmeli
GENEL_KELIMELER = {"aerial", "view", "drone", "underwater", "wild", "wildlife", "animal", "animals", "city", "skyline",
                   "night", "sunset", "landscape", "nature", "close", "closeup", "beautiful", "old", "red", "blue",
                   "green", "pink", "dark", "deep", "and", "the", "with", "from", "street", "food", "dish"}


def _ilgili(sorgu: str, etiketler: str) -> bool:
    """Görüntünün etiketleri aramanın asıl konusunu içeriyor mu? (ör. 'komodo dragon' -> 'komodo' şart)"""
    onemli = [k for k in re.findall(r"[a-zçğıöşü]+", sorgu.lower()) if len(k) > 2 and k not in GENEL_KELIMELER]
    if not onemli:
        return True
    et = etiketler.lower()
    # tekil/çoğul farkını tolere et (shark/sharks, tomato/tomatoes)
    return all(k in et or k.rstrip("s") in et or k.rstrip("es") in et for k in onemli)

def pixabay_video(sorgu: str, dil: str = "en", en_az_sn: float = 6) -> dict | None:
    if not _anahtar() or not sorgu:
        return None
    veri = _getir_json("https://pixabay.com/api/videos/", {
        "key": _anahtar(), "q": sorgu[:100], "lang": dil, "per_page": 20, "safesearch": "true", "order": "popular"})
    if not veri or not veri.get("hits"):
        return None

    def puan(h):
        v = h["videos"].get("large") or {}
        w, y = v.get("width", 0), v.get("height", 0)
        if not v.get("url") or h.get("duration", 0) < en_az_sn:
            return -1
        dikey = y > w
        # dikey kadraj için kırpılınca netlik: dikeyde genişlik, yatayda yükseklik belirleyici
        netlik = min(1.0, (w if dikey else y) / (1080 if dikey else 1920))
        return netlik * 2 + (1.5 if dikey else 0) + min(h.get("downloads", 0), 50000) / 50000

    adaylar = sorted((h for h in veri["hits"] if puan(h) >= 0 and _ilgili(sorgu, h.get("tags", ""))), key=puan, reverse=True)
    for h in adaylar[:3]:
        v = h["videos"]["large"]
        if v.get("size", 0) > EN_FAZLA_MB << 20:
            v = h["videos"].get("medium") or v
        hedef = ONBELLEK / f"px-v-{h['id']}.mp4"
        if _indir(v["url"], hedef):
            return {"yol": hedef, "tur": "video", "sure": float(h.get("duration", 0)),
                    "kredi": f"{h.get('user', 'Pixabay')} / Pixabay", "kaynak": h.get("pageURL", "")}
    return None


def pixabay_foto(sorgu: str, dil: str = "en") -> dict | None:
    if not _anahtar() or not sorgu:
        return None
    veri = _getir_json("https://pixabay.com/api/", {
        "key": _anahtar(), "q": sorgu[:100], "lang": dil, "image_type": "photo", "per_page": 20,
        "safesearch": "true", "order": "popular", "min_width": 1200})
    if not veri or not veri.get("hits"):
        return None
    adaylar = sorted((h for h in veri["hits"] if _ilgili(sorgu, h.get("tags", ""))), key=lambda h: (h["imageHeight"] > h["imageWidth"], h.get("likes", 0)), reverse=True)
    for h in adaylar[:3]:
        hedef = ONBELLEK / f"px-f-{h['id']}.jpg"
        if _indir(h["largeImageURL"], hedef):
            return {"yol": hedef, "tur": "foto", "kredi": f"{h.get('user', 'Pixabay')} / Pixabay", "kaynak": h.get("pageURL", "")}
    return None


# ----------------------------------------------------------------- Wikimedia Commons
def _metin(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s or ""))).strip()


def _commons_dosya(dosya_adi: str) -> dict | None:
    """Commons'taki bir dosyayı lisansı uygunsa indirir."""
    veri = _getir_json("https://commons.wikimedia.org/w/api.php", {
        "action": "query", "format": "json", "titles": f"File:{dosya_adi}", "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1800})
    sayfa = next(iter(((veri or {}).get("query") or {}).get("pages", {}).values()), None)
    if not sayfa or "missing" in sayfa or not sayfa.get("imageinfo"):
        return None  # Commons'ta yok (ör. Vikipedi'ye yüklenmiş telifli görsel)
    ii = sayfa["imageinfo"][0]
    meta = ii.get("extmetadata", {})
    lisans = _metin(meta.get("LicenseShortName", {}).get("value", ""))
    if (not lisans or "fair use" in lisans.lower() or ii.get("mime") not in ("image/jpeg", "image/png", "image/webp")
            or min(ii.get("width", 0), ii.get("height", 0)) < 700):
        return None
    yazar = _metin(meta.get("Artist", {}).get("value", "")) or "Wikimedia Commons"
    hedef = ONBELLEK / f"wm-{_ozet(sayfa['title'])}.jpg"
    if not _indir(ii.get("thumburl") or ii["url"], hedef):
        return None
    return {"yol": hedef, "tur": "foto", "kredi": f"{yazar[:60]} / Wikimedia Commons ({lisans})",
            "kaynak": ii.get("descriptionurl", "")}


def vikipedi_ana_foto(konu: str) -> dict | None:
    """Konunun İngilizce Vikipedi makalesindeki ana fotoğraf: editörlerin seçtiği, konuyu en iyi gösteren görsel."""
    if not konu:
        return None
    api = "https://en.wikipedia.org/w/api.php"
    veri = _getir_json(api, {"action": "query", "format": "json", "titles": konu, "redirects": 1,
                             "prop": "pageimages", "piprop": "name"})
    sayfa = next(iter(((veri or {}).get("query") or {}).get("pages", {}).values()), {})
    if "missing" in sayfa or not sayfa.get("pageimage"):
        # başlık birebir değilse en uygun makaleyi aramayla bul
        ara = _getir_json(api, {"action": "query", "format": "json", "list": "search", "srsearch": konu, "srlimit": 1})
        bulunan = (((ara or {}).get("query") or {}).get("search") or [{}])[0].get("title")
        if not bulunan:
            return None
        veri = _getir_json(api, {"action": "query", "format": "json", "titles": bulunan, "redirects": 1,
                                 "prop": "pageimages", "piprop": "name"})
        sayfa = next(iter(((veri or {}).get("query") or {}).get("pages", {}).values()), {})
    dosya = sayfa.get("pageimage")
    if not dosya or dosya.lower().endswith((".svg", ".gif")):
        return None
    return _commons_dosya(dosya)


def wikimedia_foto(sorgu: str) -> dict | None:
    if not sorgu:
        return None
    veri = _getir_json("https://commons.wikimedia.org/w/api.php", {
        "action": "query", "format": "json", "generator": "search", "gsrsearch": f"{sorgu} filetype:bitmap",
        "gsrnamespace": 6, "gsrlimit": 20, "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 1800})
    sayfalar = list(((veri or {}).get("query") or {}).get("pages", {}).values())
    if not sayfalar:
        return None
    sayfalar.sort(key=lambda p: p.get("index", 99))

    def uygun(p):
        ii = (p.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata", {})
        lisans = _metin(meta.get("LicenseShortName", {}).get("value", ""))
        ad = p.get("title", "").lower()
        return (ii.get("mime") in ("image/jpeg", "image/png", "image/webp") and min(ii.get("width", 0), ii.get("height", 0)) >= 900
                and lisans and "fair use" not in lisans.lower()
                and not any(k in ad for k in YASAK_KELIMELER))

    kelimeler = [k for k in re.findall(r"\w+", sorgu.lower()) if len(k) > 2]

    def puan(p):
        # dikey kadraja en iyi oturan, aramayla en ilgili, bütünü gösteren fotoğraf
        ii = p["imageinfo"][0]
        oran = ii.get("height", 0) / max(1, ii.get("width", 1))
        ad = p.get("title", "").lower()
        dikeylik = 3.0 if oran >= 1.15 else 1.5 if oran >= 0.9 else 0.0
        ilgi = sum(k in ad for k in kelimeler) / max(1, len(kelimeler))
        return dikeylik + 2.0 * ilgi - 0.15 * p.get("index", 12)

    for p in sorted((p for p in sayfalar if uygun(p)), key=puan, reverse=True)[:3]:
        ii = p["imageinfo"][0]
        meta = ii.get("extmetadata", {})
        yazar = _metin(meta.get("Artist", {}).get("value", "")) or "Wikimedia Commons"
        lisans = _metin(meta.get("LicenseShortName", {}).get("value", ""))
        url = ii.get("thumburl") or ii["url"]
        hedef = ONBELLEK / f"wm-{_ozet(p['title'])}.jpg"
        if _indir(url, hedef):
            return {"yol": hedef, "tur": "foto", "kredi": f"{yazar[:60]} / Wikimedia Commons ({lisans})",
                    "kaynak": ii.get("descriptionurl", "")}
    return None


# ----------------------------------------------------------------- seçim
def bul(gorsel: dict | None, yedek_ad: str, gereken_sn: float = 8) -> dict | None:
    """Bir sahne için en uygun gerçek görüntüyü bulur (önbellekli)."""
    gorsel = gorsel or {}
    ara, wiki = (gorsel.get("ara") or "").strip(), (gorsel.get("wiki") or "").strip()
    kayit = ONBELLEK / "secimler" / f"{_ozet(ara, wiki, yedek_ad)}.json"
    if kayit.exists():
        m = json.loads(kayit.read_text(encoding="utf-8"))
        if m and Path(m["yol"]).exists():
            m["yol"] = Path(m["yol"])
            return m

    denemeler = []
    if wiki:
        denemeler += [lambda: vikipedi_ana_foto(wiki), lambda: wikimedia_foto(wiki)]
    if ara:
        denemeler += [lambda: pixabay_video(ara, "en", min(gereken_sn, 10)), lambda: pixabay_foto(ara, "en")]
    if not wiki:
        denemeler += [lambda: vikipedi_ana_foto(ara or yedek_ad), lambda: wikimedia_foto(ara or yedek_ad)]
    if not ara:
        denemeler += [lambda: pixabay_video(yedek_ad, "tr", min(gereken_sn, 10)), lambda: pixabay_foto(yedek_ad, "tr")]

    m = None
    for d in denemeler:
        m = d()
        if m:
            break
    if m:
        kayit.parent.mkdir(parents=True, exist_ok=True)
        kayit.write_text(json.dumps({**m, "yol": str(m["yol"])}, ensure_ascii=False), encoding="utf-8")
    return m
