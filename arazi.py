"""Gerçek yükseklik verisinden (AWS Terrain Tiles, ücretsiz) 3D arazi hazırlar.

Çıktı (hedef klasöre):
  dem.bin    : Uint16 yükseklik ızgarası (metre, deniz = 0), mesh için
  doku.jpg   : renkli + gölgelendirilmiş harita dokusu
  meta.json  : boyutlar ve koordinat dönüşümü bilgisi
"""
from __future__ import annotations

import io
import json
import math
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

KOK = Path(__file__).resolve().parent
ONBELLEK = KOK / "onbellek" / "karo"
KARO_URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"

ULKE_VERISI = KOK / "motor" / "node_modules" / "world-atlas" / "countries-50m.json"

BOLGELER = {
    "turkiye": {"bbox": [25.0, 35.0, 45.5, 43.0], "zoom": 8, "mesh": [640, 300], "ulke": "792"},
    "dunya":   {"bbox": [-180, -75, 180, 80], "zoom": 3, "mesh": [720, 600]},
    "avrupa":  {"bbox": [-12, 34, 42, 62], "zoom": 5, "mesh": [640, 480]},
}


def _x(lon, z): return (lon + 180) / 360 * 2 ** z
def _y(lat, z):
    r = math.radians(lat)
    return (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * 2 ** z


def _karo(z, x, y) -> np.ndarray:
    yol = ONBELLEK / f"{z}_{x}_{y}.png"
    if not yol.exists():
        yol.parent.mkdir(parents=True, exist_ok=True)
        istek = urllib.request.Request(KARO_URL.format(z=z, x=x, y=y), headers={"User-Agent": "shorts-fabrikasi"})
        with urllib.request.urlopen(istek, timeout=30) as r:
            yol.write_bytes(r.read())
    a = np.asarray(Image.open(yol).convert("RGB"), dtype=np.float32)
    return a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768


def _renk(h: np.ndarray, deniz: np.ndarray) -> np.ndarray:
    """Hipsometrik renklendirme (sinematik toprak tonları)."""
    duraklar = [
        (0, (48, 66, 44)), (200, (70, 86, 52)), (600, (112, 112, 68)), (1100, (150, 128, 82)),
        (1700, (164, 130, 88)), (2400, (138, 104, 74)), (3100, (150, 128, 112)),
        (3700, (205, 200, 196)), (4500, (246, 247, 252)), (9000, (255, 255, 255)),
    ]
    yuk = np.array([d[0] for d in duraklar], dtype=np.float32)
    # Himalaya gibi çok yüksek bölgelerde karı sadece zirvelere ver (plato beyaz görünmesin)
    if np.percentile(h, 90) > 4000:
        yuk = np.where(yuk > 1700, 1700 + (yuk - 1700) * 1.9, yuk)
    renk = np.zeros(h.shape + (3,), dtype=np.float32)
    for k in range(3):
        renk[..., k] = np.interp(h, yuk, [d[1][k] for d in duraklar])
    # deniz: kıyıdan açığa koyulaşan lacivert
    derin = np.clip(-h / 2500, 0, 1)[..., None]
    deniz_renk = np.array([22, 48, 78], np.float32) * (1 - derin) + np.array([6, 16, 34], np.float32) * derin
    return np.where(deniz[..., None], deniz_renk, renk)


def _golge(h: np.ndarray, piksel_m: float) -> np.ndarray:
    gy, gx = np.gradient(h, piksel_m)
    egim = np.arctan(np.hypot(gx, gy) * 2.2)
    yon = np.arctan2(-gx, gy)
    az, al = math.radians(315), math.radians(40)
    g = np.sin(al) * np.cos(egim) + np.cos(al) * np.sin(egim) * np.cos(az - yon)
    return np.clip(g, 0, 1)


def _ulke_halkalari(ulke_id: str) -> list[list[tuple[float, float]]]:
    """world-atlas TopoJSON'dan bir ülkenin sınır halkalarını (lon, lat) çıkarır."""
    topo = json.loads(ULKE_VERISI.read_text())
    sx, sy = topo["transform"]["scale"]
    tx, ty = topo["transform"]["translate"]
    arklar = []
    for ark in topo["arcs"]:
        x = y = 0
        noktalar = []
        for dx, dy in ark:
            x += dx
            y += dy
            noktalar.append((x * sx + tx, y * sy + ty))
        arklar.append(noktalar)

    def halka(indeksler):
        out = []
        for i in indeksler:
            parca = arklar[i] if i >= 0 else arklar[~i][::-1]
            out.extend(parca if not out else parca[1:])
        return out

    for g in topo["objects"]["countries"]["geometries"]:
        if str(g.get("id")) == str(ulke_id):
            poligonlar = g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]
            return [halka(p[0]) for p in poligonlar]  # sadece dış halkalar
    return []


def _ulke_maskesi(ayar: dict, z: int, px0: float, py0: float, w: int, h: int):
    from PIL import ImageDraw, ImageFilter
    if not ayar.get("ulke") or not ULKE_VERISI.exists():
        return None, None
    maske = Image.new("L", (w, h), 0)
    cizgi = Image.new("L", (w, h), 0)
    cm, cc = ImageDraw.Draw(maske), ImageDraw.Draw(cizgi)
    for halka in _ulke_halkalari(ayar["ulke"]):
        pts = [(_x(lo, z) * 256 - px0, _y(la, z) * 256 - py0) for lo, la in halka]
        if len(pts) > 2:
            cm.polygon(pts, fill=255)
            cc.line(pts + [pts[0]], fill=255, width=max(2, w // 900), joint="curve")
    parlama = cizgi.filter(ImageFilter.GaussianBlur(w / 500))
    return (np.asarray(maske, np.float32) / 255,
            np.clip(np.asarray(cizgi, np.float32) / 255 + np.asarray(parlama, np.float32) / 255 * 2.5, 0, 1))


def _tum_sinirlar(z: int, px0: float, py0: float, w: int, h: int):
    """Dünya haritalarında tüm ülke sınırlarını ince çizgi olarak çizer."""
    from PIL import ImageDraw, ImageFilter
    if not ULKE_VERISI.exists():
        return None
    topo = json.loads(ULKE_VERISI.read_text())
    sx, sy = topo["transform"]["scale"]
    tx, ty = topo["transform"]["translate"]
    img = Image.new("L", (w, h), 0)
    c = ImageDraw.Draw(img)
    kalinlik = max(1, w // 1600)
    for ark in topo["arcs"]:
        x = y = 0
        pts = []
        for dx, dy in ark:
            x += dx
            y += dy
            lo, la = x * sx + tx, max(-84.0, min(84.0, y * sy + ty))
            pts.append((_x(lo, z) * 256 - px0, _y(la, z) * 256 - py0))
        # tarih değiştirme çizgisini aşan parçaları çizme
        parca = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            if abs(b[0] - a[0]) > w / 2:
                if len(parca) > 1:
                    c.line(parca, fill=255, width=kalinlik)
                parca = [b]
            else:
                parca.append(b)
        if len(parca) > 1:
            c.line(parca, fill=255, width=kalinlik)
    return np.asarray(img.filter(ImageFilter.GaussianBlur(0.6)), np.float32) / 255


def otomatik_bolge(konumlar: list[tuple[float, float]], azami_px: int = 4096) -> dict:
    """Senaryodaki konumlara göre harita çerçevesi ve yakınlaştırma seviyesi seçer."""
    lats = [k[0] for k in konumlar]
    lons = [k[1] for k in konumlar]
    lat0, lat1, lon0, lon1 = min(lats), max(lats), min(lons), max(lons)
    # dikey (9:16) video için çerçeveyi biraz genişlet, en az 14 derece
    pay_lon = max(7.0, (lon1 - lon0) * 0.35)
    pay_lat = max(5.0, (lat1 - lat0) * 0.35)
    lon0, lon1 = max(-180.0, lon0 - pay_lon), min(180.0, lon1 + pay_lon)
    lat0, lat1 = max(-75.0, lat0 - pay_lat), min(80.0, lat1 + pay_lat)
    # çok genişse tüm dünya
    if lon1 - lon0 > 200:
        lon0, lon1 = -180.0, 180.0
    # dikey video: harita çok basık kalmasın, yüksekliği genişliğin en az %70'i olsun
    for _ in range(40):
        g = _x(lon1, 2) - _x(lon0, 2)
        y = _y(lat0, 2) - _y(lat1, 2)
        if y >= 0.7 * g or (lat0 <= -75 and lat1 >= 80):
            break
        lat0, lat1 = max(-75.0, lat0 - 2), min(80.0, lat1 + 2)
    z = 2
    for aday in range(2, 11):
        genislik = (_x(lon1, aday) - _x(lon0, aday)) * 256
        if genislik <= azami_px:
            z = aday
    oran = (_y(lat0, z) - _y(lat1, z)) / max(1e-9, (_x(lon1, z) - _x(lon0, z)))
    mw = 640
    return {"bbox": [round(lon0, 3), round(lat0, 3), round(lon1, 3), round(lat1, 3)], "zoom": z,
            "mesh": [mw, max(60, min(900, int(mw * oran)))], "sinirlar": True}


def _goller(h: np.ndarray) -> np.ndarray:
    """Yükseklik verisinde düz ve geniş alanlar = göl (Van Gölü vb.)."""
    from scipy import ndimage
    duz = (np.abs(np.diff(h, axis=0, prepend=h[:1])) < 0.01) & (np.abs(np.diff(h, axis=1, prepend=h[:, :1])) < 0.01) & (h > 0.5)
    duz = ndimage.binary_opening(duz, iterations=2)
    etiket, n = ndimage.label(duz)
    if n == 0:
        return np.zeros_like(duz)
    boyut = ndimage.sum(duz, etiket, range(1, n + 1))
    buyuk = np.isin(etiket, np.nonzero(boyut > 400)[0] + 1)
    return ndimage.binary_closing(buyuk, iterations=2)


def hazirla(bolge: str | dict, hedef: Path) -> dict:
    ayar = BOLGELER[bolge] if isinstance(bolge, str) else bolge
    lon0, lat0, lon1, lat1 = ayar["bbox"]
    z = ayar["zoom"]
    hedef.mkdir(parents=True, exist_ok=True)
    anahtar = f"{lon0}_{lat0}_{lon1}_{lat1}_{z}_{ayar.get('mesh')}_{ayar.get('sinirlar', False)}"
    meta_yol = hedef / "meta.json"
    if meta_yol.exists() and json.loads(meta_yol.read_text()).get("anahtar") == anahtar:
        return json.loads(meta_yol.read_text())

    px0, px1 = _x(lon0, z) * 256, _x(lon1, z) * 256
    py0, py1 = _y(lat1, z) * 256, _y(lat0, z) * 256
    tx0, tx1 = int(px0 // 256), int((px1 - 1e-9) // 256)
    ty0, ty1 = int(py0 // 256), int((py1 - 1e-9) // 256)
    print(f"  - arazi indiriliyor: {(tx1-tx0+1)*(ty1-ty0+1)} karo (zoom {z})")
    satirlar = []
    for ty in range(ty0, ty1 + 1):
        satirlar.append(np.concatenate([_karo(z, tx % 2 ** z, ty) for tx in range(tx0, tx1 + 1)], axis=1))
    tam = np.concatenate(satirlar, axis=0)
    ox, oy = int(px0 - tx0 * 256), int(py0 - ty0 * 256)
    h = tam[oy:oy + int(py1 - py0), ox:ox + int(px1 - px0)]

    deniz = h <= 0.5
    gol = _goller(h)
    orta_lat = (lat0 + lat1) / 2
    piksel_m = 156543.03 * math.cos(math.radians(orta_lat)) / 2 ** z
    golge = _golge(np.maximum(h, 0), piksel_m)
    renk = _renk(h, deniz)
    renk = np.where(gol[..., None], np.array([30, 70, 110], np.float32), renk)
    isik = np.where(deniz | gol, 1.0, 0.45 + 0.75 * golge)[..., None]
    doku = renk * isik
    if ayar.get("sinirlar"):
        ince = _tum_sinirlar(z, px0, py0, h.shape[1], h.shape[0])
        if ince is not None:
            doku = doku * (1 - 0.55 * ince[..., None]) + np.array([255, 245, 220], np.float32) * 0.55 * ince[..., None]
    maske, sinir = _ulke_maskesi(ayar, z, px0, py0, h.shape[1], h.shape[0])
    if maske is not None:
        kara_disi = (~deniz)[..., None]
        doku = np.where(kara_disi, doku * (0.5 + 0.5 * maske[..., None]), doku)  # komşu ülkeleri karart
        doku = doku * (1 - sinir[..., None]) + np.array([255, 236, 170], np.float32) * sinir[..., None]
    # harita kenarlarını koyu denize yumuşakça erit (keskin kesik görünmesin)
    hh, ww = h.shape
    kx = np.minimum(np.arange(ww), np.arange(ww)[::-1]) / (ww * 0.07)
    ky = np.minimum(np.arange(hh), np.arange(hh)[::-1]) / (hh * 0.10)
    kenar = np.clip(np.minimum(kx[None, :], ky[:, None]), 0, 1) ** 1.5
    if not ayar.get("kenar_yumusat", True):
        kenar = np.ones_like(kenar)
    doku = doku * kenar[..., None] + np.array([10, 18, 38], np.float32) * (1 - kenar[..., None])
    doku = np.clip(doku, 0, 255).astype(np.uint8)
    Image.fromarray(doku).save(hedef / "doku.jpg", quality=92)

    mw, mh = ayar["mesh"]
    hk = np.maximum(h, 0) * kenar
    kucuk = Image.fromarray(hk.astype(np.float32)).resize((mw + 1, mh + 1), Image.BILINEAR)
    np.asarray(kucuk, dtype=np.float32).clip(0, 65535).astype("<u2").tofile(hedef / "dem.bin")

    meta = {
        "anahtar": anahtar, "zoom": z, "px0": px0, "py0": py0,
        "genislik_px": h.shape[1], "yukseklik_px": h.shape[0],
        "mesh_w": mw, "mesh_h": mh, "piksel_m": piksel_m,
        # sahne birimi: harita genişliği = 100 birim
        "sahne_w": 100.0, "sahne_h": 100.0 * h.shape[0] / h.shape[1],
        "_h": None,
    }
    np.save(hedef / "h_tam.npy", h.astype(np.float32))
    meta.pop("_h")
    meta_yol.write_text(json.dumps(meta))
    return meta


def konum_bul(meta: dict, hedef: Path, lat: float, lon: float, zirveye_yapis_km: float = 0) -> dict:
    """lat/lon -> sahne koordinatı. İstenirse yakındaki en yüksek noktaya yapışır (dağ zirveleri için)."""
    z = meta["zoom"]
    px = _x(lon, z) * 256 - meta["px0"]
    py = _y(lat, z) * 256 - meta["py0"]
    h = np.load(hedef / "h_tam.npy", mmap_mode="r")
    if zirveye_yapis_km > 0:
        r = max(1, int(zirveye_yapis_km * 1000 / meta["piksel_m"]))
        x0, y0 = max(0, int(px) - r), max(0, int(py) - r)
        parca = np.asarray(h[y0:int(py) + r + 1, x0:int(px) + r + 1])
        iy, ix = np.unravel_index(np.argmax(parca), parca.shape)
        px, py = x0 + ix, y0 + iy
    yuk = float(h[min(int(py), h.shape[0] - 1), min(int(px), h.shape[1] - 1)])
    return {
        "x": px / meta["genislik_px"] * meta["sahne_w"] - meta["sahne_w"] / 2,
        "y": py / meta["yukseklik_px"] * meta["sahne_h"] - meta["sahne_h"] / 2,
        "yukseklik_m": max(0.0, yuk),
    }


def kure_dokusu(hedef: Path) -> Path:
    """Açılıştaki 3D dünya küresi için eşdikdörtgen (equirectangular) doku üretir (önbellekli)."""
    yol = hedef / "kure.jpg"
    if yol.exists():
        return yol
    gecici = hedef / "mercator"
    ayar = {"bbox": [-180, -85, 180, 85], "zoom": 3, "mesh": [32, 32], "sinirlar": True, "kenar_yumusat": False}
    meta = hazirla(ayar, gecici)
    merc = np.asarray(Image.open(gecici / "doku.jpg"))
    G, Y = 2048, 1024
    lat = 90 - (np.arange(Y) + 0.5) * 180 / Y
    lat = np.clip(lat, -84.9, 84.9)
    py = np.array([_y(l, meta["zoom"]) * 256 - meta["py0"] for l in lat])
    py = np.clip(py.round().astype(int), 0, merc.shape[0] - 1)
    px = np.clip(((np.arange(G) + 0.5) / G * merc.shape[1]).astype(int), 0, merc.shape[1] - 1)
    cikti = merc[py[:, None], px[None, :]]
    # kutuplara doğru buz beyazı
    kutup = np.clip((np.abs(lat) - 70) / 15, 0, 1)[:, None, None]
    cikti = (cikti * (1 - kutup) + np.array([235, 240, 248]) * kutup).astype(np.uint8)
    Image.fromarray(cikti).save(yol, quality=90)
    return yol
