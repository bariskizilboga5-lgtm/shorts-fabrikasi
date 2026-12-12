"""YouTube için hem video yükleme hem yorum yanıtlama izni olan yeni bir refresh token alır.

Bilgisayarda bir kez çalıştır (client_secret.json bu klasörde olmalı):
    python youtube_izin_al.py
Tarayıcıda kanalın Google hesabıyla giriş yapıp izin ver. Ekrana yazılan token'ı GitHub'da
Settings -> Secrets and variables -> Actions -> YT_REFRESH_TOKEN değerinin yerine yapıştır.
Token'ı kimseyle paylaşma.
"""
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

KAPSAM = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube.force-ssl"]

akis = InstalledAppFlow.from_client_secrets_file(str(Path(__file__).resolve().parent / "client_secret.json"), KAPSAM)
kimlik = akis.run_local_server(port=0, prompt="consent", access_type="offline")
print("\nYeni YT_REFRESH_TOKEN (GitHub'a yapıştır):\n")
print(kimlik.refresh_token)
