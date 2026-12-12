# 🎬 Shorts Fabrikası v2

YouTube Shorts, Instagram Reels ve TikTok için **3D animasyonlu, profesyonel hareketli grafik (motion graphics)** kalitesinde Türkçe videoları otomatik üreten sistem.

## Neler var?

**Gerçek 3D harita:** Türkiye, gerçek uydu yükseklik verisiyle 3D olarak çiziliyor. Kamera dağların, şehirlerin ve noktaların üzerinde sinematik olarak uçuyor.

**3 video formatı:**

| Format | Örnek | Ne oluyor? |
|---|---|---|
| 🏔️ **Sıralama** | "Türkiye'nin en yüksek 5 dağı" | Kamera her öğeye uçar, işaret iner, sayaç yükselir, 5'ten 1'e geri sayım |
| ❓ **Quiz** | "Türkiye'nin en doğu noktası hangi ilde?" | 4 şık, 3 saniye geri sayım, doğru cevap yeşil yanar, kamera cevaba uçar |
| ⚖️ **Efsane mi, gerçek mi?** | "Pamukkale kardan oluşur" | İddia, gerilim, "EFSANE / GERÇEK" damgası ekrana çarpar |

**Ses:**
- **Seslendirme:** Google Cloud TTS (en doğal ses). Anahtar yoksa ücretsiz Microsoft sesi kullanılır.
- **Ses tasarımı kodla üretiliyor:** geçiş sesleri (whoosh), darbe (boom), gerilim yükselişi, saat tıkırtısı, doğru cevap zili, damga sesi.
- **Ortam müziği** kodla besteleniyor ve konuşma sırasında otomatik kısılıyor. Profesyonel ses seviyesi (-14 LUFS) uygulanıyor.

**Görüntü:** 1080×1920, 30 fps, yüksek bit hızı, altyazılı. Altyazıda kelime kelime vurgu var. Üstte ilerleme çubuğu, ekran sarsıntısı ve flaş efektleri bulunuyor.

---

## 1. Kurulum (bir kerelik)

1. **Python 3.10+** kur: https://www.python.org/downloads/ (kurarken **"Add Python to PATH"** kutusunu işaretle)
2. **`KURULUM_WINDOWS.bat`** dosyasına çift tıkla. FFmpeg, Node.js ve tüm paketleri kurar (birkaç dakika sürer).
3. FFmpeg veya Node yeni kurulduysa pencereyi kapatıp tekrar aç.

> Mac/Linux: `brew install ffmpeg node` → `pip install -r requirements.txt` → `cd motor && npm install`

## 2. Google TTS (doğal ses) ayarı — önerilir

1. https://console.cloud.google.com → yeni proje oluştur.
2. **"Cloud Text-to-Speech API"**yi etkinleştir (faturalandırma hesabı ister; aylık ücretsiz kota çoğu kanal için yeterli).
3. **API ve Hizmetler → Kimlik Bilgileri → Kimlik bilgisi oluştur → API anahtarı.**
4. Anahtarı `ayarlar.json` içinde `"google_tts_api_anahtari": "..."` alanına yapıştır.
   (veya ortam değişkeni: `setx GOOGLE_TTS_API_KEY "anahtar"`)

Ses seçimi (`ayarlar.json` → `google_ses`):
- `tr-TR-Chirp3-HD-Charon` (erkek, varsayılan), `tr-TR-Chirp3-HD-Fenrir` (erkek, enerjik)
- `tr-TR-Chirp3-HD-Kore`, `tr-TR-Chirp3-HD-Aoede` (kadın)
- `tr-TR-Wavenet-E` / `tr-TR-Wavenet-D`: daha ucuz alternatifler

Anahtar yoksa ya da Google hata verirse sistem otomatik olarak ücretsiz **Microsoft Ahmet** sesine geçer.
Seslendirmeler `onbellek/ses` klasöründe saklanır; aynı cümle için iki kez ödeme yapılmaz.

## 2b. Gerçek görüntüler (Pixabay + Wikimedia)

Kamera haritada bir yere indiğinde ekrana o yerin gerçek videosu ya da fotoğrafı gelir.
- **Pixabay** (videolar ve fotoğraflar): https://pixabay.com/api/docs/ adresinden ücretsiz anahtarı al,
  GitHub'da `PIXABAY_API_KEY` adıyla gizli değişken olarak ekle (bilgisayarda: `setx PIXABAY_API_KEY "anahtar"`).
- **Wikimedia Commons** (belirli yapıların gerçek fotoğrafları): anahtar gerekmez.

Senaryodaki her öğeye `"gorsel": {"ara": "ingilizce arama terimi", "wiki": "Wikimedia'daki adı"}` eklenebilir.
Görüntü bulunamazsa o sahne eskisi gibi 3D haritayla devam eder. Görsel sahiplerinin adları açıklamaya otomatik eklenir.
Önizleme için GitHub'da **Actions → Onizleme → Run workflow**: video YouTube'a yüklenmeden Releases'e konur.

## 3. Video üret

- **`VIDEO_URET.bat`**'a çift tıkla: henüz üretilmemiş tüm senaryoları videoya dönüştürür.
- Tek video: `python video_yap.py veri/senaryolar/turkiyenin-en-yuksek-5-dagi.json`
- Çıktı: `cikti/TARİH/` klasörü. Her videonun yanında başlık, açıklama ve hashtag'lerin bulunduğu bir `.txt` dosyası olur.

**Süre:** Ekran kartı olan bir bilgisayarda bir video genellikle birkaç dakikada hazır olur.
Video çok yavaş işleniyorsa `ayarlar.json` içinde `"render_gl"` değerini `"angle"` yerine `"vulkan"` ya da `"swangle"` yapıp dene.

### Önizleme / düzenleme
`cd motor` → `npx remotion studio`: tarayıcıda canlı önizleme açılır (renkleri ve yazıları burada deneyebilirsin).

## 4. Yeni senaryolar (Claude ile sınırsız içerik)

3 örnek senaryo hazır. Yenilerini Claude yazar:
1. https://console.anthropic.com → API anahtarı al.
2. `setx ANTHROPIC_API_KEY "anahtarın"` (sonra terminali yeniden aç).
3. `python claude_icerik.py`: her formattan 1 yeni senaryo yazar.
   `python claude_icerik.py --tur quiz --adet 3`: 3 quiz yazar.

Senaryolar `veri/senaryolar/` klasörüne düşer. ⚠️ Yayınlamadan önce bilgileri ve sayıları bir kez kontrol et.

Kendin de senaryo yazabilirsin: mevcut JSON dosyalarından birini kopyalayıp düzenlemen yeterli.

## 5. Tam otomatik mod

**`OTOMATIK_BASLAT.bat`** çalıştır. `ayarlar.json`'daki saatlerde (varsayılan 09:00, 15:00, 20:00) birer video üretir:
- Formatları dönüşümlü kullanır (sıralama → quiz → efsane).
- Senaryo stoğu 3'ün altına düşerse Claude'a yenilerini yazdırır.
- `"youtube_otomatik_yukle": true` ise YouTube'a yükler (kurulum adımları `yukle_youtube.py` dosyasının başında).

**TikTok ve Instagram:** Otomatik yükleme onaylı uygulama gerektiriyor. Videoları telefona at, açıklamayı `.txt` dosyasından kopyala. Ya da **TikTok Studio** ve **Meta Business Suite** üzerinden ileri tarihe planla.

## 6. Kişiselleştirme (`ayarlar.json`)

| Ayar | Açıklama |
|---|---|
| `vurgu_rengi` | Ana renk (varsayılan altın sarısı `#FFC233`) |
| `konusma_hizi` | 1.0 normal, 1.08 hafif hızlı (Shorts için önerilen) |
| `muzik_seviyesi` | Arka plan müziğinin sesi |
| `muzik/` klasörü | Buraya telifsiz MP3 koyarsan kodla üretilen müzik yerine o kullanılır |

## 7. Büyüme ipuçları 📈

1. **İlk 2 saniye:** Giriş başlığı ve kanca cümlesi bunun için var. Kancalar merak uyandırsın.
2. **Quiz ve "Efsane mi?" formatları** yorum getirir ("kaç tanesini bildin?"). Yorum ve izlenme oranı, algoritmanın en sevdiği iki sinyal.
3. **Seri yap:** "Türkiye'nin en ... 5 ..." serisi (göl, şehir, kale, şelale). İzleyici bir sonrakini bekler.
4. **3 platforma birden yükle:** Aynı video YouTube Shorts, TikTok ve Reels'te paylaşılabilir.
5. **Düzenli ol:** Her gün aynı saatlerde 1-3 video.
