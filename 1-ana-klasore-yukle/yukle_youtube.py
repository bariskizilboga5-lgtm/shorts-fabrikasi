"""Üretilen videoyu YouTube'a Shorts olarak yükler.

Kurulum (bir kerelik):
 1. https://console.cloud.google.com -> yeni proje -> "YouTube Data API v3"ü etkinleştir
 2. OAuth izin ekranını ayarla (External, kendini test kullanıcısı olarak ekle)
 3. Kimlik bilgileri -> OAuth istemci kimliği -> "Masaüstü uygulaması" -> JSON indir
 4. İndirdiğin dosyayı bu klasöre client_secret.json adıyla koy
 5. python yukle_youtube.py cikti/.../video.mp4   (ilk seferde tarayıcıda izin verirsin)

Not: YouTube API günlük kotası varsayılan olarak ~6 yükleme/gündür.
"""
import json
import os
import sys
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

KOK = Path(__file__).resolve().parent
AYAR = json.loads((KOK / "ayarlar.json").read_text(encoding="utf-8"))

KAPSAM = ["https://www.googleapis.com/auth/youtube.upload"]
TOKEN = KOK / "youtube_token.json"


def servis():
    # GitHub Actions / sunucu: kimlik bilgileri gizli ortam değişkenlerinden okunur
    if os.environ.get("YT_REFRESH_TOKEN"):
        kimlik = Credentials(
            token=None, refresh_token=os.environ["YT_REFRESH_TOKEN"],
            client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"],
            token_uri="https://oauth2.googleapis.com/token", scopes=KAPSAM)
        kimlik.refresh(Request())
        return build("youtube", "v3", credentials=kimlik)
    kimlik = Credentials.from_authorized_user_file(str(TOKEN), KAPSAM) if TOKEN.exists() else None
    if not kimlik or not kimlik.valid:
        if kimlik and kimlik.expired and kimlik.refresh_token:
            kimlik.refresh(Request())
        else:
            from google_auth_oauthlib.flow import InstalledAppFlow
            akis = InstalledAppFlow.from_client_secrets_file(str(KOK / "client_secret.json"), KAPSAM)
            kimlik = akis.run_local_server(port=0)
        TOKEN.write_text(kimlik.to_json())
    return build("youtube", "v3", credentials=kimlik)


def yukle(video: Path, yayin_zamani: str | None = None) -> str:
    bilgi = json.loads(video.with_suffix(".json").read_text(encoding="utf-8"))
    govde = {
        "snippet": {
            "title": bilgi["baslik"][:100],
            "description": bilgi["aciklama"],
            "tags": bilgi["etiketler"],
            "categoryId": "27",  # Eğitim
            "defaultLanguage": "tr",
        },
        "status": {"privacyStatus": AYAR.get("youtube_gizlilik", "public"),
                   "selfDeclaredMadeForKids": False},
    }
    if yayin_zamani:
        # planlı yayın: video gizli yüklenir, belirtilen saatte otomatik herkese açılır
        govde["status"]["privacyStatus"] = "private"
        govde["status"]["publishAt"] = yayin_zamani
    istek = servis().videos().insert(part="snippet,status", body=govde,
                                     media_body=MediaFileUpload(str(video), resumable=True))
    yanit = None
    while yanit is None:
        _, yanit = istek.next_chunk()
    vid = yanit["id"]
    print(f"  ↑ YouTube'a yüklendi: https://youtube.com/shorts/{vid}")
    return vid


if __name__ == "__main__":
    from datetime import datetime, timedelta, timezone
    aralik = float(AYAR.get("youtube_aralik_saat", 3))
    simdi = datetime.now(timezone.utc)
    for i, yol in enumerate(sorted(sys.argv[1:])):
        zaman = None
        if i > 0:
            zaman = (simdi + timedelta(hours=aralik * i)).strftime("%Y-%m-%dT%H:%M:%SZ")
            print(f"  ⏰ {Path(yol).name} {zaman} (UTC) için planlandı")
        yukle(Path(yol), zaman)
