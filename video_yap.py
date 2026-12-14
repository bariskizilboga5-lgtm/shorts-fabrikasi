"""Senaryo JSON'undan profesyonel motion-graphics video üretir.

Kullanım:
    python video_yap.py veri/senaryolar/turkiyenin-en-yuksek-5-dagi.json
    python video_yap.py --hepsi            (henüz üretilmemiş tüm senaryolar)

Adımlar: 3D arazi -> seslendirme -> zaman çizelgesi -> ses tasarımı/miks -> Remotion render
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

import arazi
import gorseller
import ses_tasarimi
from seslendirme import seslendir

KOK = Path(__file__).resolve().parent
MOTOR = KOK / "motor"
FPS = 30
AYAR = json.loads((KOK / "ayarlar.json").read_text(encoding="utf-8"))

ABARTMA = 9.0  # en düşük dağ yüksekliği abartma katsayısı (3D etkisi için)


def kare(sn: float) -> int:
    return int(round(sn * FPS))


# ----------------------------------------------------------------- altyazı
def altyazi_uret(metin: str, bas_sn: float, sure_sn: float, vurgular: set[str]) -> list[dict]:
    """Konuşma süresine göre kelime zamanlaması (karakter ağırlıklı) ve 2-4 kelimelik parçalar."""
    kelimeler = metin.split()
    agirlik = []
    for k in kelimeler:
        a = len(k) + 2
        if k[-1] in ".!?":
            a += 7
        elif k[-1] in ",;:":
            a += 4
        agirlik.append(a)
    olcek = sure_sn / sum(agirlik)
    t = bas_sn
    zamanli = []
    for k, a in zip(kelimeler, agirlik):
        temiz = re.sub(r"[^\wçğıöşüÇĞİÖŞÜâÂ'’\-]", "", k)
        vurgu = bool(re.search(r"\d", k)) or temiz.lower() in vurgular
        zamanli.append({"metin": k, "kare": kare(t), "vurgu": vurgu})
        t += a * olcek
    parcalar, parca = [], []
    for i, z in enumerate(zamanli):
        parca.append(z)
        cumle_sonu = z["metin"][-1] in ".!?,;:"
        uzunluk = sum(len(p["metin"]) for p in parca)
        if len(parca) >= 4 or uzunluk > 18 or cumle_sonu:
            parcalar.append(parca)
            parca = []
    if parca:
        parcalar.append(parca)
    sonuc = []
    bitis_genel = kare(bas_sn + sure_sn)
    for i, p in enumerate(parcalar):
        bit = parcalar[i + 1][0]["kare"] if i + 1 < len(parcalar) else bitis_genel + 6
        sonuc.append({"bas": p[0]["kare"], "bit": bit, "kelimeler": p})
    return sonuc


def vurgu_kelimeleri(*metinler: str) -> set[str]:
    s = set()
    for m in metinler:
        for k in m.split():
            k = re.sub(r"[^\wçğıöşüÇĞİÖŞÜ'’\-]", "", k).lower()
            if len(k) > 2:
                s.add(k)
    return s


# ----------------------------------------------------------------- zaman çizelgesi
class Cizelge:
    def __init__(self, s: dict, arazi_klasoru: Path, meta: dict):
        self.s = s
        if s.get("tur") == "quiz" and len(s.get("ogeler", [])) > 3:  # quiz 3 soruya kısaltılıyor: sayı geçen metinleri düzelt
            def uc(m):
                return m.replace("4 SORU", "3 SORU").replace("4 soru", "3 soru").replace("dört", "üç").replace("Dört", "Üç")
            s = self.s = {**s, "kanca": uc(s.get("kanca", "")), "kapanis": uc(s.get("kapanis", "")),
                          "baslik": {k: uc(v) if isinstance(v, str) else v for k, v in s.get("baslik", {}).items()}}
        self.meta = meta
        self.arazi_klasoru = arazi_klasoru
        self.t = 0.0
        self.sahneler, self.kamera, self.altyazilar, self.pinler = [], [], [], []
        self.konusmalar, self.efektler, self.sarsintilar = [], [], []
        self.motorlar = set()
        genislik_m = meta["genislik_px"] * meta["piksel_m"]
        self.birim_m = meta["sahne_w"] / genislik_m
        # geniş haritalarda dağlar görünsün diye abartmayı büyüt (en yüksek dağ ~3 birim)
        self.abartma = max(ABARTMA, min(250.0, 3.0 / (8000 * self.birim_m)))
        self.genel = {"x": 0.0, "y": 0.0, "h": 0.0}
        # genel görünüm: haritanın kenarları kadrajda görünmesin
        self.genel.update(mesafe=min(95.0, max(30.0, meta["sahne_h"] * 1.0)), egim=52, yon=-12)

    # yardımcılar
    def nokta(self, lat, lon, zirve_km=0.0) -> dict:
        k = arazi.konum_bul(self.meta, self.arazi_klasoru, lat, lon, zirve_km)
        return {"x": k["x"], "y": k["y"], "h": k["yukseklik_m"] * self.birim_m * self.abartma, "yukseklik_m": k["yukseklik_m"]}

    def kam(self, sn: float, n: dict, **ek):
        k = {"kare": kare(sn), "x": n["x"], "y": n["y"], "h": n.get("h", 0),
             "mesafe": n.get("mesafe", 10), "egim": n.get("egim", 35), "yon": n.get("yon", 0)}
        k.update(ek)
        if self.kamera and k["kare"] <= self.kamera[-1]["kare"]:
            k["kare"] = self.kamera[-1]["kare"] + 1
        self.kamera.append(k)

    def soyle(self, metin: str, sn: float, altyazi=True, vurgular: set[str] | None = None) -> float:
        yol, sure, motor = seslendir(metin)
        self.motorlar.add(motor)
        self.konusmalar.append((sn, yol))
        if altyazi:
            self.altyazilar += altyazi_uret(metin, sn, sure, vurgular or set())
        return sure

    def efekt(self, sn: float, ad: str, kazanc: float = 1.0):
        self.efektler.append((max(0.0, sn), ad, kazanc))

    # sahneler
    def giris(self):
        b = self.s["baslik"]
        t0 = self.t
        self.efekt(t0, "whoosh", 0.8)
        self.efekt(t0 + 0.15, "darbe", 1.0)
        self.sarsintilar.append(kare(t0 + 0.15))
        kanca = self.s["kanca"]
        sure = self.soyle(kanca, t0 + 0.3, vurgular=vurgu_kelimeleri(b["ana"], b["vurgu"]))
        bit = max(t0 + 2.2, t0 + 0.3 + sure + 0.25)
        g = dict(self.genel)
        self.kam(t0, {**g, "mesafe": g["mesafe"] * 1.2, "egim": 68, "yon": -25})
        self.kam(bit, g)
        self.sahneler.append({"tur": "baslik", "bas": kare(t0), "bit": kare(bit), **b})
        self.t = bit

    def siralama(self):
        ogeler = self.s["ogeler"]
        n = len(ogeler)
        enb = max(o["deger"] for o in ogeler)
        enk = min(o["deger"] for o in ogeler)
        for i, o in enumerate(ogeler):
            sira = n - i
            s0 = self.t
            if sira == 1:
                self.efekt(s0 - 1.9, "yukselis", 0.9)
            self.efekt(s0, "whoosh", 0.9)
            p = self.nokta(*o["konum"], zirve_km=o.get("zirve_km", 10) if o.get("zirve", True) else 0)
            yon = -35 + i * 22
            hedef = {**p, "mesafe": 9.5 if sira > 1 else 11, "egim": 30, "yon": yon}
            ses_bas = s0 + 0.8
            if sira == 1:
                self.efekt(ses_bas - 0.05, "darbe", 0.9)
                self.sarsintilar.append(kare(ses_bas))
            sure = self.soyle(o["anlatim"], ses_bas, vurgular=vurgu_kelimeleri(o["ad"], o["yer"]))
            bit = ses_bas + sure + 0.3
            self.efekt(s0 + 1.0, "pop", 0.9)
            self.efekt(s0 + 1.2, "kaydir", 0.8)
            self.kam(s0 + 1.1, hedef)
            self.kam(bit, {**hedef, "mesafe": hedef["mesafe"] * 0.86, "yon": yon + 14, "egim": 27})
            self.pinler.append({"bas": kare(s0 + 0.9), "bit": kare(bit), "x": p["x"], "y": p["y"], "h": p["h"]})
            self.sahneler.append({
                "tur": "sira", "bas": kare(s0), "bit": kare(bit), "index": i, "toplam": n, "sira": sira,
                "ad": o["ad"], "yer": o["yer"], "deger": o["deger"], "birim": o.get("birim", ""),
                "oran": 0.35 + 0.65 * (o["deger"] - enk) / max(1, enb - enk) if enb != enk else 1,
                "sayacBas": kare(s0 + 1.1), "sayacBit": kare(s0 + 2.4),
                "_gorsel": (o.get("gorsel"), o["ad"], kare(s0 + 1.3)),
            })
            self.t = bit

    def quiz(self):
        ogeler = self.s["ogeler"]
        if len(ogeler) > 3:  # kısa video: ilk iki soru + son soru
            ogeler = ogeler[:2] + ogeler[-1:]
        for i, o in enumerate(ogeler):
            s0 = self.t
            self.efekt(s0, "whoosh_asagi" if i else "whoosh", 0.8)
            g = dict(self.genel)
            self.kam(s0 + 1.0, {**g, "mesafe": g["mesafe"] * 1.08, "yon": -12 + i * 6})
            soru_bas = s0 + 0.3
            sure = self.soyle(o["soru"], soru_bas, altyazi=False)
            secenek_bas = soru_bas + sure + 0.15
            for k in range(4):
                self.efekt(secenek_bas + k * 0.18, "pop", 0.7)
            sayac = secenek_bas + 4 * 0.18 + 0.35
            for k in range(2):
                self.efekt(sayac + k, "tik", 0.9)
            self.efekt(sayac + 0.1, "yukselis", 0.6)
            cevap = sayac + 2.0
            self.efekt(cevap, "zil", 1.0)
            self.kam(cevap, {**g, "mesafe": g["mesafe"] * 1.03, "yon": -6 + i * 6})
            p = self.nokta(*o["konum"])
            yakin = {**p, "mesafe": 16, "egim": 42, "yon": -20 + i * 15}
            self.efekt(cevap + 0.2, "whoosh", 0.6)
            aciklama_bas = cevap + 0.45
            sure2 = self.soyle(o["aciklama"], aciklama_bas, vurgular=vurgu_kelimeleri(o["secenekler"][o["dogru"]], o["etiket"]))
            bit = aciklama_bas + sure2 + 0.35
            self.kam(cevap + 1.4, yakin)
            self.kam(bit, {**yakin, "mesafe": 13, "yon": yakin["yon"] + 10})
            self.pinler.append({"bas": kare(cevap + 0.9), "bit": kare(bit), "x": p["x"], "y": p["y"], "h": p["h"]})
            self.sahneler.append({
                "tur": "soru", "bas": kare(s0), "bit": kare(bit), "no": i + 1, "toplam": len(ogeler),
                "soru": o["soru"], "secenekler": o["secenekler"], "dogru": o["dogru"], "etiket": o["etiket"],
                "seceneklerBas": kare(secenek_bas), "sayacBas": kare(sayac), "cevapKare": kare(cevap),
                "aciklamaBas": kare(aciklama_bas),
                "_gorsel": (o.get("gorsel"), o["etiket"], kare(cevap + 0.5)),
            })
            self.t = bit

    def efsane(self):
        ogeler = self.s["ogeler"]
        for i, o in enumerate(ogeler):
            s0 = self.t
            self.efekt(s0, "whoosh", 0.8)
            p = self.nokta(*o["konum"])
            uzak = {**p, "mesafe": 26, "egim": 48, "yon": -25 + i * 20}
            self.kam(s0 + 1.1, uzak)
            iddia_bas = s0 + 0.6
            sure = self.soyle(o["iddia"], iddia_bas, altyazi=False)
            sayac = iddia_bas + sure + 0.3
            for k in range(2):
                self.efekt(sayac + k * 0.8, "tik", 0.9)
            self.efekt(sayac, "yukselis", 0.7)
            karar = sayac + 1.6
            self.kam(karar, {**uzak, "mesafe": 22, "yon": uzak["yon"] + 6})
            self.efekt(karar, "damga", 1.0)
            self.sarsintilar.append(kare(karar))
            yakin = {**p, "mesafe": 12, "egim": 36, "yon": uzak["yon"] + 14}
            aciklama_bas = karar + 0.7
            sure2 = self.soyle(o["aciklama"], aciklama_bas, vurgular={"efsane!", "gerçek!", "efsane", "gerçek"})
            bit = aciklama_bas + sure2 + 0.35
            self.kam(karar + 1.6, yakin)
            self.kam(bit, {**yakin, "mesafe": 10, "yon": yakin["yon"] + 10})
            self.pinler.append({"bas": kare(s0 + 0.9), "bit": kare(bit), "x": p["x"], "y": p["y"], "h": p["h"]})
            self.sahneler.append({
                "tur": "efsane", "bas": kare(s0), "bit": kare(bit), "no": i + 1, "toplam": len(ogeler),
                "iddia": o["iddia"], "karar": o["karar"], "etiket": o["etiket"], "sayacBas": kare(sayac), "kararKare": kare(karar),
                "_gorsel": (o.get("gorsel"), o["etiket"], kare(s0 + 1.2)),
            })
            self.t = bit

    def kapanis(self):
        s0 = self.t
        self.efekt(s0, "whoosh_asagi", 0.8)
        sure = self.soyle(self.s["kapanis"], s0 + 0.3)
        bit = s0 + 0.3 + sure + 0.5
        self.efekt(s0 + 0.6, "pop", 0.8)
        g = dict(self.genel)
        self.kam(s0 + 1.5, {**g, "mesafe": g["mesafe"] * 1.05, "egim": 58})
        self.kam(bit, {**g, "mesafe": g["mesafe"] * 1.12, "egim": 62, "yon": 8})
        self.sahneler.append({"tur": "kapanis", "bas": kare(s0), "bit": kare(bit), "metin": self.s["kapanis"]})
        self.t = bit


# ----------------------------------------------------------------- gerçek görüntüler
GECIS = 12  # kare: art arda gelen iki görüntünün üst üste binip yumuşakça geçtiği süre


def medya_hazirla(senaryo: dict, c: "Cizelge", is_klasoru: Path, vid: str) -> tuple[list[dict], list[str]]:
    """Videoyu baştan sona gerçek görüntülerle kaplar.

    Açılış: senaryonun genel görüntüsü (yoksa sıralama/efsanede ilk öğeninki). Her öğe sahnesi doğrudan kendi
    görüntüsüyle başlar; quiz'de soru sırasında genel görüntü, cevaptan sonra cevabın görüntüsü gelir.
    Kapanış son görüntünün üzerinde. Görüntü bulunamayan yerde 3D harita yedek olarak görünür.
    """
    sahneler = c.sahneler
    bilgiler = [(sahne, sahne.pop("_gorsel", None)) for sahne in sahneler]
    if os.environ.get("GORSELSIZ"):
        return [], []

    def bul(gorsel, ad, sure_kare):
        try:
            m = gorseller.bul(gorsel, ad, gereken_sn=sure_kare / FPS)
        except Exception as e:  # görüntü bulunamazsa o bölümde harita görünür
            print(f"    ! {ad}: {type(e).__name__}")
            return None
        print(f"    {'✓' if m else '·'} {ad}: " + (f"{m['tur']} ({m['kredi']})" if m else "görüntü yok, harita kullanılacak"))
        return m

    (is_klasoru / "medya").mkdir(exist_ok=True)
    kopyalar: dict[str, str] = {}

    def oge(m, bas, bit, sira):
        anahtar = str(m["yol"])
        if anahtar not in kopyalar:
            ad = f"medya/{len(kopyalar)}{m['yol'].suffix.lower()}"
            shutil.copy(m["yol"], is_klasoru / ad)
            kopyalar[anahtar] = ad
        oran = 0.5625
        if m["tur"] == "foto":
            from PIL import Image
            with Image.open(m["yol"]) as im:
                oran = im.width / im.height
        return {"src": f"is/{vid}/{kopyalar[anahtar]}", "tur": m["tur"], "bas": int(bas), "bit": int(bit),
                "oran": round(oran, 3), "sureKare": kare(m.get("sure", 0)) if m["tur"] == "video" else 0,
                "kredi": m["kredi"], "yon": 1 if sira % 2 == 0 else -1}

    toplam_kare = sahneler[-1]["bit"]
    genel = bul(senaryo["gorsel"], senaryo.get("ust_etiket", vid), toplam_kare) if senaryo.get("gorsel") else None
    bulunan = {id(sahne): bul(b[0], b[1], sahne["bit"] - b[2]) for sahne, b in bilgiler if b}
    if not genel and senaryo["tur"] != "quiz":
        genel = next((m for m in bulunan.values() if m), None)

    medyalar: list[dict] = []
    for i, (sahne, b) in enumerate(bilgiler):
        m = bulunan.get(id(sahne))
        if sahne["tur"] == "baslik" and genel:
            medyalar.append(oge(genel, sahne["bas"], sahne["bit"], i))
        elif sahne["tur"] == "soru":
            cevap_bas = b[2]
            if genel:
                medyalar.append(oge(genel, sahne["bas"], cevap_bas if m else sahne["bit"], i))
            if m:
                medyalar.append(oge(m, cevap_bas, sahne["bit"], i))
        elif sahne["tur"] in ("sira", "efsane") and (m or genel):  # bulunamazsa harita yerine genel görüntü
            medyalar.append(oge(m or genel, sahne["bas"], sahne["bit"], i))
        elif sahne["tur"] == "kapanis" and medyalar:
            ilk = medyalar[0]  # açılış görüntüsüyle bitir: Shorts başa sarınca döngü gibi aksın
            medyalar.append({**ilk, "bas": sahne["bas"], "bit": sahne["bit"]})

    # art arda gelen görüntüler arasında harita görünmesin: öncekini, sonraki tamamen gelene kadar uzat
    medyalar.sort(key=lambda m: m["bas"])
    for a, b2 in zip(medyalar, medyalar[1:]):
        if b2["bas"] - a["bit"] <= 3:
            a["bit"] = b2["bas"] + GECIS
    # aynı görüntü kesintisiz devam ediyorsa (ör. açılıştan ilk soruya) tek parça yap, video başa sarmasın
    birlesik: list[dict] = []
    for m in medyalar:
        if birlesik and birlesik[-1]["src"] == m["src"] and m["bas"] <= birlesik[-1]["bit"]:
            birlesik[-1]["bit"] = max(birlesik[-1]["bit"], m["bit"])
        else:
            birlesik.append(m)
    medyalar = birlesik
    # son görüntü videonun sonuna kadar tam görünür kalsın (kararıp altındaki haritayı göstermesin)
    if medyalar:
        medyalar[-1]["bit"] = max(medyalar[-1]["bit"], toplam_kare + 30)
    # görüntünün kapladığı yerlerde haritadaki işaretleri gösterme
    c.pinler = [p for p in c.pinler if not any(m["bas"] <= p["bas"] + 15 < m["bit"] for m in medyalar)]

    krediler: list[str] = []
    for m in medyalar:
        if m["kredi"] not in krediler:
            krediler.append(m["kredi"])
    return medyalar, krediler


# ----------------------------------------------------------------- render
def remotion_render(props_yol: Path, hedef: Path) -> None:
    npx = shutil.which("npx") or shutil.which("npx.cmd")
    if not npx:
        raise SystemExit("Node.js bulunamadı. https://nodejs.org adresinden kur.")
    komut = [npx, "remotion", "render", "src/index.ts", "Video", str(hedef),
             f"--props={props_yol}", f"--gl={os.environ.get('REMOTION_GL') or AYAR.get('render_gl', 'angle')}",
             "--crf=17", "--image-format=jpeg", "--jpeg-quality=95",
             "--audio-codec=aac", "--audio-bitrate=320k", "--pixel-format=yuv420p",
             f"--concurrency={AYAR.get('render_paralel', '50%')}", "--log=warn"]
    tarayici = os.environ.get("REMOTION_BROWSER") or AYAR.get("tarayici_yolu")
    if tarayici:
        komut.append(f"--browser-executable={tarayici}")
    subprocess.run(komut, cwd=MOTOR, check=True)


def uret(senaryo_yol: Path, cikti_klasoru: Path | None = None) -> Path:
    s = json.loads(senaryo_yol.read_text(encoding="utf-8"))
    vid = s["id"]
    print(f"\n▶ {vid}")
    t_bas = time.time()
    is_klasoru = MOTOR / "public" / "is" / vid
    is_klasoru.mkdir(parents=True, exist_ok=True)

    bolge = s.get("harita", "otomatik")
    if bolge == "otomatik":
        bolge = arazi.otomatik_bolge([tuple(o["konum"][:2]) for o in s["ogeler"]])
    arazi_klasoru = KOK / "onbellek" / "arazi" / (bolge if isinstance(bolge, str) else vid)
    meta = arazi.hazirla(bolge, arazi_klasoru)
    for ad in ("doku.jpg", "dem.bin"):
        shutil.copy(arazi_klasoru / ad, is_klasoru / ad)
    # açılış/kapanış için 3D dünya küresi dokusu
    shutil.copy(arazi.kure_dokusu(KOK / "onbellek" / "kure"), is_klasoru / "kure.jpg")
    bbox = bolge["bbox"] if isinstance(bolge, dict) else arazi.BOLGELER[bolge]["bbox"]
    kure_merkez = {"lat": (bbox[1] + bbox[3]) / 2, "lon": (bbox[0] + bbox[2]) / 2}

    print("  - seslendirme ve zaman çizelgesi")
    c = Cizelge(s, arazi_klasoru, meta)
    c.giris()
    {"siralama": c.siralama, "quiz": c.quiz, "efsane": c.efsane}[s["tur"]]()
    c.kapanis()
    toplam = c.t
    print(f"    süre: {toplam:.1f} sn, ses motoru: {', '.join(sorted(c.motorlar))}")
    if "espeak" in c.motorlar:
        print("    ! UYARI: espeak (robotik ses) kullanıldı. Google TTS anahtarı ekle veya internet bağlantını kontrol et.")

    print("  - gerçek görüntüler")
    medyalar, krediler = medya_hazirla(s, c, is_klasoru, vid)
    # açılış gerçek görüntüyle başlıyorsa 3D dünya küresini gösterme
    if medyalar and medyalar[0]["bas"] <= 1:
        kure_merkez = None

    print("  - ses tasarımı ve miks")
    muzikler = sorted(p for p in (KOK / "muzik").glob("*") if p.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg"))
    muzik = muzikler[hash(vid) % len(muzikler)] if muzikler else None
    konusmalar = [] if os.environ.get("SESSIZ_DEMO") else c.konusmalar
    ses_tasarimi.miksle(toplam, konusmalar, c.efektler, muzik, is_klasoru / "ses.wav",
                        tohum=abs(hash(vid)) % 1000, ruh="epik" if s["tur"] == "siralama" else "gizem",
                        drop_sn=c.sahneler[1]["bas"] / FPS if len(c.sahneler) > 1 else 3.0,
                        muzik_seviye=float(AYAR.get("muzik_seviyesi", 0.22)))

    props = {
        "is": f"is/{vid}", "toplamKare": kare(toplam), "tur": s["tur"],
        "ustEtiket": s.get("ust_etiket", ""),
        "tema": {"vurgu": AYAR.get("vurgu_rengi", "#FFC233"), "ikincil": AYAR.get("ikincil_renk", "#7C3AED")},
        "arazi": {"meshW": meta["mesh_w"], "meshH": meta["mesh_h"], "sahneW": meta["sahne_w"],
                  "sahneH": meta["sahne_h"], "olcek": c.birim_m * c.abartma},
        "kamera": c.kamera, "sahneler": c.sahneler, "altyazilar": c.altyazilar,
        "pinler": c.pinler, "sarsintilar": c.sarsintilar, "kure": kure_merkez, "medyalar": medyalar,
    }
    props_yol = is_klasoru / "props.json"
    props_yol.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")

    cikti_klasoru = (cikti_klasoru or KOK / "cikti" / date.today().isoformat()).resolve()
    cikti_klasoru.mkdir(parents=True, exist_ok=True)
    hedef = cikti_klasoru / f"{vid}.mp4"
    if os.environ.get("SADECE_PROPS"):
        print(f"  props hazır: {props_yol}")
        return props_yol
    print("  - görüntü işleniyor (Remotion)...")
    remotion_render(props_yol, hedef)
    yayin = s.get("yayin", {})
    etiketler = yayin.get("etiketler", [])
    (cikti_klasoru / f"{vid}.json").write_text(json.dumps({
        "baslik": yayin.get("baslik", vid), "aciklama": yayin.get("aciklama", "") + "\n\n" + " ".join("#" + e for e in etiketler)
        + (("\n\nGörseller: " + "; ".join(krediler)) if krediler else ""),
        "etiketler": etiketler, "senaryo": vid}, ensure_ascii=False, indent=2), encoding="utf-8")
    (cikti_klasoru / f"{vid}.txt").write_text(
        f"BAŞLIK:\n{yayin.get('baslik', vid)}\n\nAÇIKLAMA (YouTube / TikTok / Reels):\n{yayin.get('aciklama', '')}\n\n"
        + " ".join("#" + e for e in etiketler) + "\n"
        + (("\nGörseller: " + "; ".join(krediler) + "\n") if krediler else ""), encoding="utf-8")
    shutil.rmtree(is_klasoru, ignore_errors=True)
    print(f"  ✓ {hedef}  ({time.time() - t_bas:.0f} sn)")
    return hedef


URETILENLER = KOK / "veri" / "uretilenler.json"


def uretilenler() -> set[str]:
    return set(json.loads(URETILENLER.read_text(encoding="utf-8"))) if URETILENLER.exists() else set()


def uretildi_isaretle(vid: str) -> None:
    u = uretilenler() | {vid}
    URETILENLER.write_text(json.dumps(sorted(u), ensure_ascii=False, indent=2), encoding="utf-8")


def bekleyen_senaryolar() -> list[Path]:
    """Üretilmemiş senaryolar; arka arkaya aynı format gelmesin diye formatlar dönüşümlü sıralanır."""
    u = uretilenler()
    gruplar: dict[str, list[Path]] = {}
    for y in sorted((KOK / "veri" / "senaryolar").glob("*.json")):
        s = json.loads(y.read_text(encoding="utf-8"))
        if s["id"] not in u:
            gruplar.setdefault(s["tur"], []).append(y)
    sira = [t for t in ("siralama", "quiz", "efsane") if t in gruplar] + [t for t in gruplar if t not in ("siralama", "quiz", "efsane")]
    sonuc = []
    while any(gruplar.values()):
        for t in sira:
            if gruplar[t]:
                sonuc.append(gruplar[t].pop(0))
    return sonuc


def main():
    p = argparse.ArgumentParser()
    p.add_argument("senaryo", nargs="*", help="senaryo JSON dosyaları")
    p.add_argument("--hepsi", action="store_true", help="tüm senaryoları üret")
    p.add_argument("--yeni", action="store_true", help="henüz üretilmemiş senaryoları üret")
    p.add_argument("--adet", type=int, default=0, help="--yeni ile en fazla kaç video")
    p.add_argument("--cikti", help="çıktı klasörü (varsayılan: cikti/TARİH)")
    a = p.parse_args()
    yollar = [Path(x) for x in a.senaryo]
    if a.hepsi:
        yollar = sorted((KOK / "veri" / "senaryolar").glob("*.json"))
    if a.yeni:
        yollar = bekleyen_senaryolar()
        if a.adet:
            yollar = yollar[:a.adet]
        if not yollar:
            print("Üretilmemiş senaryo kalmadı. 'python claude_icerik.py' ile yenilerini yazdır.")
    if not yollar and not a.yeni:
        p.print_help()
        sys.exit(1)
    for y in yollar:
        uret(y, Path(a.cikti) if a.cikti else None)
        uretildi_isaretle(json.loads(y.read_text(encoding="utf-8"))["id"])


if __name__ == "__main__":
    main()
