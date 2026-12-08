"""Tek seferlik örnek veri: Ankara dükkânları, menüler, test kullanıcısı."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from app.core.database import SessionLocal, init_db
from app.models import Product, Shop, Subscription, User
from app.models.enums import PlanType, SubscriptionStatus, UserRole

SEED_PHONE = "05001234567"
SEED_OTP = "1234"

HOURS = json.dumps(
    {
        "pazartesi": ["08:00", "22:00"],
        "sali": ["08:00", "22:00"],
        "carsamba": ["08:00", "22:00"],
        "persembe": ["08:00", "22:00"],
        "cuma": ["08:00", "22:00"],
        "cumartesi": ["09:00", "23:00"],
        "pazar": ["09:00", "21:00"],
    },
    ensure_ascii=False,
)

SHOPS = [
    {
        "name": "Demlik Kızılay",
        "address": "Atatürk Bulvarı No:12, Kızılay, Çankaya / Ankara",
        "latitude": 39.9194,
        "longitude": 32.8538,
        "rating": 4.6,
        "rating_count": 214,
        "products": [
            ("Espresso", "Tek shot espresso", 85),
            ("Cappuccino", "Espresso, süt ve süt köpüğü", 125),
            ("Latte", "Yumuşak içimli sütlü kahve", 130),
            ("Türk Kahvesi", "Bol köpüklü orta şeker opsiyonlu", 90),
        ],
    },
    {
        "name": "Cezve Tunalı",
        "address": "Tunalı Hilmi Caddesi No:68, Kavaklıdere, Çankaya / Ankara",
        "latitude": 39.9076,
        "longitude": 32.8601,
        "rating": 4.8,
        "rating_count": 189,
        "products": [
            ("Espresso", "Çift kavrum, yoğun gövde", 95),
            ("Cappuccino", "Kadifemsi köpük", 140),
            ("Filtre Kahve", "Günün çekirdeği, V60", 120),
            ("Türk Kahvesi", "Geleneksel cezve", 95),
        ],
    },
    {
        "name": "7. Cadde Kahve",
        "address": "7. Cadde No:41, Bahçelievler, Çankaya / Ankara",
        "latitude": 39.9287,
        "longitude": 32.8254,
        "rating": 4.4,
        "rating_count": 156,
        "products": [
            ("Espresso", "Klasik tek shot", 80),
            ("Americano", "Espresso ve sıcak su", 100),
            ("Cappuccino", "Orta boy, dengeli", 120),
            ("Türk Kahvesi", "Bol köpük", 85),
        ],
    },
    {
        "name": "Çayyolu Roastery",
        "address": "Prof. Dr. Ahmet Taner Kışlalı Caddesi No:25, Çayyolu, Yenimahalle / Ankara",
        "latitude": 39.8862,
        "longitude": 32.7345,
        "rating": 4.5,
        "rating_count": 98,
        "products": [
            ("Espresso", "Kendi kavrumumuz", 80),
            ("Cappuccino", "Ev yapımı şurup opsiyonlu", 115),
            ("Latte", "Yulaf sütü mevcut", 120),
            ("Filtre Kahve", "Batch brew", 105),
        ],
    },
    {
        "name": "Barista Çukurambar",
        "address": "Kızılırmak Mah. 1450. Sokak No:8, Çukurambar, Çankaya / Ankara",
        "latitude": 39.9008,
        "longitude": 32.7762,
        "rating": 4.7,
        "rating_count": 241,
        "products": [
            ("Espresso", "Yoğun ve kısa", 90),
            ("Cappuccino", "Klasik İtalyan oran", 130),
            ("Mocha", "Espresso, süt ve kakao", 145),
            ("Türk Kahvesi", "Damla sakızlı seçenek", 95),
        ],
    },
]


def seed() -> None:
    init_db()
    db = SessionLocal()
    try:
        existing = db.query(User).filter_by(phone_number=SEED_PHONE).first()
        if existing:
            print("Seed zaten yüklenmiş. Tekrar eklemedim.")
            print(f"Telefon: {SEED_PHONE}")
            print(f"OTP / şifre: {SEED_OTP}")
            return

        user = User(
            phone_number=SEED_PHONE,
            full_name="Test Kullanıcı",
            email="test@kahvecell.local",
            role=UserRole.CUSTOMER.value,
            preferences=json.dumps(
                {"kahve_turleri": ["latte", "turk_kahvesi"], "alerjenler": ["yok"]},
                ensure_ascii=False,
            ),
        )
        db.add(user)
        db.flush()

        now = datetime.now(timezone.utc)
        db.add(
            Subscription(
                user_id=user.id,
                plan_type=PlanType.STARTER.value,
                remaining_credits=10,
                guest_credits=0,
                status=SubscriptionStatus.ACTIVE.value,
                started_at=now,
                expires_at=now + timedelta(days=30),
            )
        )

        product_count = 0
        for raw in SHOPS:
            shop_data = dict(raw)
            products = shop_data.pop("products")
            shop = Shop(**shop_data, opening_hours=HOURS, is_open=True)
            db.add(shop)
            db.flush()
            for name, description, price in products:
                db.add(
                    Product(
                        shop_id=shop.id,
                        name=name,
                        description=description,
                        category="kahve",
                        price=price,
                        is_available=True,
                    )
                )
                product_count += 1

        db.commit()
        print("Seed tamam.")
        print(f"Dükkân: {len(SHOPS)}")
        print(f"Ürün: {product_count}")
        print("Test hesabı:")
        print(f"  Telefon: {SEED_PHONE}")
        print(f"  OTP / şifre: {SEED_OTP}")
        print("  Paket: STARTER (10 kahve hakkı, 30 gün)")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
