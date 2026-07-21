# Universal Data Analyser

Tek dosyalık, kurulumsuz kullanıma hazır bir **Streamlit veri analiz aracıdır**.
Kullanıcı sadece bir CSV/Excel dosyası yükler; araç otomatik olarak veri
kalitesi, istatistikler, dağılımlar, korelasyonlar ve kategorik analizleri
üretir.

## Çalıştırma

```bash
pip install -r requirements.txt
streamlit run app.py
```

Tarayıcıda otomatik olarak açılır (varsayılan: http://localhost:8501).

## Canlıya alma (ücretsiz, tek tıkla)

1. Bu klasörü bir GitHub reposuna yükleyin (app.py + requirements.txt yeterli).
2. [streamlit.io/cloud](https://streamlit.io/cloud) üzerinden "New app" ile
   repoyu bağlayın, ana dosya olarak `app.py` seçin.
3. Birkaç saniye içinde herkese açık bir link elde edersiniz — kullanıcı hiçbir
   şey kurmadan direkt tarayıcıdan kullanır.

## Dosyalar

- `app.py` — uygulamanın tamamı (tek dosya, bağımlılık yönetimi minimal)
- `requirements.txt` — gerekli Python paketleri
