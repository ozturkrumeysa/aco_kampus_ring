# 🚌 Kampüs İçi Ring Otobüsü Rota Optimizasyonu (ACO)

Bu proje, **Karınca Kolonisi Algoritması (Ant Colony Optimization — ACO)** kullanarak Isparta Uygulamalı Bilimler Üniversitesi Çünür Kampüsü (Doğu & Batı Yerleşkeleri) içerisindeki **10 ring durağı** için en kısa sürüş mesafesini veya en kısa süreyi sağlayan kapalı ring rotasını hesaplayan etkileşimli bir Streamlit uygulamasıdır.

- **Hazırlayan:** Rumeysa Öztürk
- **Bölüm:** Isparta Uygulamalı Bilimler Üniversitesi — Bilgisayar Mühendisliği

---

## Özellikler

- **Gerçek Yol Mesafesi ve Süresi (Hibrit Mimari):** Uygulama öncelikle `.env` dosyasındaki anahtarla **Google Maps Geocoding API** ve **Routes API** (`computeRouteMatrix`) servislerini dener. Google Cloud faturalandırma/API anahtarı kısıtı oluştuğunda otomatik olarak açık kaynaklı **OpenStreetMap (Nominatim + OSRM)** gerçek sürüş rotası servisine geçer; bu sayede uygulama her ortamda kesintisiz çalışır.
- **Etkileşimli Parametre Kontrolü:** Karınca sayısı, iterasyon sayısı, feromon önemi ($\alpha$), mesafe önemi ($\beta$), buharlaşma oranı ($\rho$) ve optimizasyon kriteri (Mesafe km / Süre dk) arayüz üzerinden anlık ayarlanabilir.
- **Görselleştirme:** Hesaplanan en kısa ring turu **Folium (OpenStreetMap)** haritası üzerinde numaralı duraklarla çizilir ve iterasyonlara göre yakınsama grafiği (**Matplotlib**) eş zamanlı gösterilir.

---

## Proje Yapısı

```text
aco_kampus_ring/
├── core/
│   ├── ant_algorithm.py   # Karınca Kolonisi Algoritması (ACO) implementasyonu
│   ├── haversine.py       # Yedek kuş uçuşu mesafe hesaplama fonksiyonu
│   └── matrix_utils.py    # Hibrit Google Maps / OSRM koordinat ve mesafe matrisi
├── data/                  # 10 kampüs durağı ve adres tanımları
├── figure/
│   └── sonuc_ekrani.png   # Uygulama harita ve yakınsama grafiği çıktısı
├── visual/
│   └── plotting.py        # Folium harita ve Matplotlib yakınsama grafiği
├── config.py              # Varsayılan ACO parametreleri
├── main.py                # Streamlit arayüzü
├── requirements.txt       # Python bağımlılıkları
└── .gitignore             # API anahtarları (.env, secrets.toml) hariç tutma kuralları
```

---

## Kurulum ve Çalıştırma

1. Depoyu klonlayın ve proje klasörüne geçin:
   ```bash
   git clone <REPO_LINKINIZ>
   cd aco_kampus_ring
   ```

2. Gerekli kütüphaneleri kurun:
   ```bash
   pip install -r requirements.txt
   ```

3. Proje ana dizininde `.env` dosyası oluşturup (isteğe bağlı olarak) Google Maps API anahtarınızı ekleyin:
   ```env
   GOOGLE_MAPS_API_KEY=BURAYA_API_ANAHTARINIZI_YAZIN
   ```
   *(Not: Aktif bir Google Cloud faturalandırma anahtarı girilmezse uygulama otomatik olarak ücretsiz OpenStreetMap/OSRM gerçek yol servisiyle çalışır.)*

4. Uygulamayı başlatın:
   ```bash
   streamlit run main.py
   ```

---

## Örnek Optimizasyon Sonucu

- **En Kısa Toplam Mesafe:** 7.50 km
- **Tahmini Ring Süresi:** 19.5 dk
- **Ziyaret Edilen Durak Sayısı:** 10 durak
- **Önerilen Ring Sırası:**  
  `Rektörlük (Başlangıç) → Olimpik Yüzme Havuzu → Atatürk Spor Salonu → Orman Fakültesi → Ziraat Fakültesi → Araştırma Hastanesi → KYK Murat Hüdavendigar Erkek Yurdu → Merkezi Kütüphane → KYK Gülcihan Kız Yurdu → Teknoloji Fakültesi → Rektörlük (Başlangıç)`

![Kampüs Ring Rotası ve ACO Yakınsama Grafiği](figure/sonuc_ekrani.png)