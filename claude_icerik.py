"""Claude ile yeni video senaryoları yazdırır (veri/senaryolar/ klasörüne).

Gerekli: pip install anthropic   ve   ANTHROPIC_API_KEY ortam değişkeni
Kullanım:
    python claude_icerik.py                      -> her formattan 1'er senaryo
    python claude_icerik.py --tur quiz --adet 3  -> 3 quiz senaryosu
"""
import argparse
import json
from pathlib import Path

import anthropic

KOK = Path(__file__).resolve().parent
KLASOR = KOK / "veri" / "senaryolar"

KONUM = {"type": "array", "items": {"type": "number"}, "description": "[enlem, boylam] ondalık derece"}
YAYIN = {
    "type": "object",
    "properties": {"baslik": {"type": "string"}, "aciklama": {"type": "string"},
                   "etiketler": {"type": "array", "items": {"type": "string"}}},
    "required": ["baslik", "aciklama", "etiketler"], "additionalProperties": False,
}
BASLIK = {
    "type": "object",
    "properties": {"ust": {"type": "string"}, "ana": {"type": "string"}, "vurgu": {"type": "string"}},
    "required": ["ust", "ana", "vurgu"], "additionalProperties": False,
}

GORSEL = {
    "type": "object",
    "description": "videoda gösterilecek gerçek görüntü için arama terimleri",
    "properties": {
        "ara": {"type": "string", "description": "stok video/fotoğraf sitesinde aranacak 2-4 kelimelik İNGİLİZCE terim (ör. 'sahara desert dunes aerial')"},
        "wiki": {"type": "string", "description": "belirli bir yapı/yer ise Wikimedia Commons'taki İngilizce adı (ör. 'Burj Khalifa'); genel bir konuysa boş bırak"},
    },
    "required": ["ara", "wiki"], "additionalProperties": False,
}

OGE = {
    "siralama": {
        "type": "object",
        "properties": {"ad": {"type": "string"}, "yer": {"type": "string"}, "konum": KONUM,
                       "deger": {"type": "number"}, "birim": {"type": "string"}, "anlatim": {"type": "string"},
                       "zirve": {"type": "boolean", "description": "öğe bir dağ zirvesiyse true, değilse false"},
                       "gorsel": GORSEL},
        "required": ["ad", "yer", "konum", "deger", "birim", "anlatim", "zirve", "gorsel"], "additionalProperties": False,
    },
    "quiz": {
        "type": "object",
        "properties": {"soru": {"type": "string"}, "secenekler": {"type": "array", "items": {"type": "string"}},
                       "dogru": {"type": "integer"}, "konum": KONUM, "etiket": {"type": "string"},
                       "aciklama": {"type": "string"}, "gorsel": GORSEL},
        "required": ["soru", "secenekler", "dogru", "konum", "etiket", "aciklama", "gorsel"], "additionalProperties": False,
    },
    "efsane": {
        "type": "object",
        "properties": {"iddia": {"type": "string"}, "karar": {"type": "string", "enum": ["efsane", "gercek"]},
                       "konum": KONUM, "etiket": {"type": "string"}, "aciklama": {"type": "string"},
                       "gorsel": GORSEL},
        "required": ["iddia", "karar", "konum", "etiket", "aciklama", "gorsel"], "additionalProperties": False,
    },
}

KURALLAR = {
    "siralama": """SIRALAMA videosu: 5 öğe, 5. sıradan 1. sıraya doğru (ogeler listesi 5'ten 1'e sıralı olsun).
Her öğe haritada gerçek bir yer olmalı (dağ, göl, şehir, kale, şelale...). deger sayısal ve doğrulanabilir olmalı.
anlatim: "Beşinci sırada ..." gibi başlasın, 10-18 kelime, sayıyı yazıyla söyle (ör. "üç bin dokuz yüz on yedi metre").
Son öğe (birinci) "Ve birinci sırada ..." diye başlasın.""",
    "quiz": """QUIZ videosu: 3 soru, her birinde 4 seçenek, dogru = doğru seçeneğin 0'dan başlayan sırası.
Doğru cevabın yeri sorudan soruya değişsin. konum: doğru cevabın haritadaki yeri. etiket: o yerin kısa adı ("Dilucu – Iğdır").
soru: en fazla 9 kelime. aciklama: "Cevap X!" ile başlasın, 8-15 kelime.
Baslik vurgu alanı "4 SORU" olsun.""",
    "efsane": """EFSANE Mİ GERÇEK Mİ videosu: 3 iddia. En az biri gerçek, en az biri efsane olsun.
iddia: halk arasında yaygın, kısa bir cümle (en fazla 14 kelime). konum: iddianın geçtiği yer.
aciklama: "Efsane!" veya "Gerçek!" ile başlasın, 10-18 kelime, doğrusunu açıkla.
İlk iddia en şaşırtıcı olanı olsun; giriş başlığı bu iddiayı soru olarak sorsun
(ör. ust "ÇİN SEDDİ UZAYDAN", ana "GÖRÜNÜR", vurgu "MÜ?"). "EFSANE Mİ, GERÇEK Mİ?" gibi genel başlık kullanma.""",
}

TALIMAT = """Türkçe bir YouTube Shorts / TikTok / Reels kanalı için {adet} adet video senaryosu yaz.
Videolarda gerçek yükseklik verisiyle 3D dünya haritası kullanılıyor; her öğenin haritada gösterilecek bir konumu var.
Konular DÜNYA genelinden, geniş kitlelerin merak ettiği popüler konular olsun: dağlar, ülkeler, şehirler, başkentler,
antik kentler, dünya harikaları, okyanuslar, çöller, nehirler, rekorlar, yaygın yanlış bilinen bilgiler.
Konumlar enlem -75 ile 80 arasında olmalı (kutup bölgelerini kullanma).

{kurallar}

Genel kurallar:
- Sadece doğrulanmış, kaynaklarla desteklenen bilgiler kullan. Emin olmadığın sayıyı kullanma.
- konum koordinatları doğru olsun (dağlar için zirve koordinatı).
- id: kısa, Türkçe karaktersiz, tireli ve benzersiz.
- ust_etiket: ekranın üstünde duracak kısa BÜYÜK HARF başlık (ör. "TÜRKİYE'NİN EN YÜKSEK 5 DAĞI").
- baslik: giriş ekranındaki üç satır, hepsi BÜYÜK HARF. Ekrana sığması için: ust en fazla 20 karakter,
  ana en fazla 9 karakter, vurgu en fazla 7 karakter. İzleyiciyi ilk saniyede durduracak bir soru ya da iddia olsun.
- kanca: ilk 2 saniyede izleyiciyi durduracak tek kısa cümle (en fazla 12 kelime).
- kapanis: en fazla 9 kelimelik harekete geçirici cümle (yorum yaz / takip et). Video toplam 30-40 saniye sürmeli; her metni kısa tut.
- gorsel: her öğe ekranda gerçek bir video/fotoğrafla gösterilir. ara: o öğeyi en iyi anlatan, stok sitelerinde
  bulunabilecek İngilizce arama terimi. wiki: öğe belirli bir yapı ya da yerse (bina, köprü, stadyum, şelale) Wikimedia
  Commons'taki İngilizce adı, genel bir konuysa (hayvan, yemek, çöl) boş "". Quiz'de görüntü cevaptan sonra gösterilir.
- yayin.baslik: emoji ve #shorts içeren merak uyandıran YouTube başlığı (en fazla 90 karakter).
- yayin.etiketler: 5-7 adet, # olmadan, küçük harf.
- Emoji sadece yayin.baslik içinde olsun, seslendirilecek metinlerde olmasın.

Şu konular ZATEN yapıldı, tekrar etme:
{mevcut}"""


def sema(tur: str) -> dict:
    senaryo = {
        "type": "object",
        "properties": {
            "id": {"type": "string"}, "ust_etiket": {"type": "string"}, "baslik": BASLIK,
            "kanca": {"type": "string"}, "ogeler": {"type": "array", "items": OGE[tur]},
            "gorsel": {"type": "object", "description": "açılışta ve quiz sorularında arkada oynayacak genel video",
                       "properties": {"ara": {"type": "string", "description": "videonun genel konusu için 2-3 kelimelik İNGİLİZCE stok video araması (ör. 'skyscrapers city aerial'); cevabı ele vermesin"}},
                       "required": ["ara"], "additionalProperties": False},
            "kapanis": {"type": "string"}, "yayin": YAYIN,
        },
        "required": ["id", "ust_etiket", "baslik", "kanca", "ogeler", "kapanis", "yayin", "gorsel"],
        "additionalProperties": False,
    }
    return {"type": "object", "properties": {"senaryolar": {"type": "array", "items": senaryo}},
            "required": ["senaryolar"], "additionalProperties": False}


def dogrula(s: dict, tur: str) -> str | None:
    beklenen = {"siralama": 5, "quiz": 3, "efsane": 3}[tur]
    if len(s["ogeler"]) != beklenen:
        return f"{beklenen} öğe bekleniyordu"
    for o in s["ogeler"]:
        lat, lon = o["konum"][:2]
        if not (-75 <= lat <= 80 and -180 <= lon <= 180):
            return f"konum harita dışında: {o['konum']}"
        if tur == "quiz" and (len(o["secenekler"]) != 4 or not 0 <= o["dogru"] < 4):
            return "quiz seçenekleri hatalı"
    return None


def uret(tur: str, adet: int) -> int:
    KLASOR.mkdir(parents=True, exist_ok=True)
    mevcut = [json.loads(p.read_text(encoding="utf-8")) for p in KLASOR.glob("*.json")]
    client = anthropic.Anthropic()
    yanit = client.beta.messages.create(
        model="claude-opus-5-5",
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",  # bir istek reddedilirse sunucu otomatik olarak yedek modelle dener
        output_config={"effort": "high", "format": {"type": "json_schema", "schema": sema(tur)}},
        messages=[{"role": "user", "content": TALIMAT.format(
            adet=adet, kurallar=KURALLAR[tur],
            mevcut="\n".join(f"- {m.get('ust_etiket', m['id'])}" for m in mevcut) or "(yok)")}],
    )
    if yanit.stop_reason == "refusal":
        raise SystemExit("Claude isteği reddetti, tekrar dene.")
    if yanit.stop_reason == "max_tokens":
        raise SystemExit("Yanıt kesildi; --adet değerini düşür.")
    veri = json.loads(next(b.text for b in yanit.content if b.type == "text"))
    kimlikler = {m["id"] for m in mevcut}
    eklenen = 0
    for s in veri["senaryolar"]:
        hata = dogrula(s, tur)
        if hata:
            print(f"  atlandı ({s.get('id')}): {hata}")
            continue
        if s["id"] in kimlikler:
            s["id"] += "-2"
        s["tur"] = tur
        s["harita"] = "otomatik"
        s["yayin"]["etiketler"] = [e.lstrip("#") for e in s["yayin"]["etiketler"]]
        (KLASOR / f"{s['id']}.json").write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
        kimlikler.add(s["id"])
        eklenen += 1
        print(f"  + {s['id']}  ({s['ust_etiket']})")
    return eklenen


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--tur", choices=["siralama", "quiz", "efsane", "hepsi"], default="hepsi")
    p.add_argument("--adet", type=int, default=1)
    a = p.parse_args()
    turler = ["siralama", "quiz", "efsane"] if a.tur == "hepsi" else [a.tur]
    toplam = sum(uret(t, a.adet) for t in turler)
    print(f"{toplam} yeni senaryo eklendi. Kontrol etmek için: veri/senaryolar/")


if __name__ == "__main__":
    main()
