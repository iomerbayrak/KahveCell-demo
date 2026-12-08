# KahveCell

**KahveCell**; kullanıcıların anlaşmalı kafeleri keşfetmesini, menüleri incelemesini, sipariş oluşturmasını, kahve abonelik paketleri satın almasını ve QR kod ile hızlı teslim almasını sağlayan tam yığın (full-stack) web uygulamasıdır. Aynı zamanda kafe işletmecileri için gelen siparişlerin yönetilebildiği bir işletme paneli sunar.

---

## Özellikler

- **Kimlik Doğrulama & Yetkilendirme:** Müşteri ve işletme sahibi (Owner) rolleri için kayıt ve giriş akışı (`auth`).
- **Kafe & Menü Keşfi:** Anlaşmalı kafelerin listelenmesi, şube detayları ve ürün menüleri (`shops`).
- **Sepet & Sipariş Yönetimi:** Sepete ürün ekleme, sipariş oluşturma ve geçmiş sipariş takibi (`orders`).
- **Kahve Abonelik Sistemi:** Kafelere özel abonelik paketleri tanımlama ve abonelik kullanımı (`subscriptions`).
- **QR Kod Entegrasyonu:** Sipariş ve abonelik kullanımları için hızlı QR kod doğrulama ekranı.
- **İşletme Sipariş Paneli:** Kafe sahiplerinin aktif siparişleri görüntüleyip durumlarını güncelleyebildiği yönetim arayüzü.

---

## Teknoloji Yığını

- **Backend:** Python 3.14, FastAPI, SQLAlchemy, Alembic, Pydantic
- **Veritabanı:** SQLite (geliştirme ortamı)
- **Frontend:** React, Vite, CSS3
- **DevOps & Dağıtım:** Docker, Docker Compose, Nginx

---

## Proje Yapısı

```text
KahveCell/
├── backend/
│   ├── alembic/                  # Veritabanı migrasyon yapılandırması
│   ├── app/
│   │   ├── api/v1/endpoints/     # REST API uç noktaları (auth, shops, orders, subscriptions)
│   │   ├── core/                 # Uygulama ayarları (config.py) ve veritabanı bağlantısı (database.py)
│   │   ├── models/               # SQLAlchemy veritabanı modelleri (User, Shop, Product, Order, Payment vb.)
│   │   ├── schemas/              # Pydantic istek/yanıt şemaları
│   │   └── main.py               # FastAPI uygulama giriş noktası
│   ├── scripts/
│   │   └── seed.py               # Örnek kafe, ürün ve abonelik verilerini yükleyen betik
│   ├── .env.example              # Ortam değişkenleri şablonu
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── public/                   # Statik varlıklar
│   ├── src/                      # React bileşenleri, sayfa görünümleri ve sepet yönetimi
│   ├── Dockerfile
│   ├── nginx.conf                # Üretim ortamı Nginx yapılandırması
│   ├── package.json
│   └── vite.config.js
├── docker-compose.yml            # Çoklu konteyner orkestrasyon dosyası
├── .dockerignore
├── .gitignore
└── README.md
```
