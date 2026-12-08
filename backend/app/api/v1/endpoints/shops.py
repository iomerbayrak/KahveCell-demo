import json
import math

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from fastapi import Depends
from app.core.database import get_db
from app.models import Product, Shop

router = APIRouter(prefix="/shops", tags=["Shops"])


def distance_km(latitude: float, longitude: float, shop: Shop) -> float:
    """Return the great-circle distance using the Haversine formula."""
    earth_radius_km = 6371.0
    lat1, lat2 = math.radians(latitude), math.radians(shop.latitude)
    delta_lat = math.radians(shop.latitude - latitude)
    delta_lon = math.radians(shop.longitude - longitude)
    value = math.sin(delta_lat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
    return earth_radius_km * 2 * math.atan2(math.sqrt(value), math.sqrt(1 - value))


def shop_summary(shop: Shop, distance: float | None = None) -> dict:
    result = {
        "id": shop.id, "name": shop.name, "address": shop.address,
        "latitude": shop.latitude, "longitude": shop.longitude,
        "opening_hours": json.loads(shop.opening_hours) if shop.opening_hours else None,
        "photo_url": shop.photo_url, "rating": shop.rating,
        "rating_count": shop.rating_count, "is_open": shop.is_open,
    }
    if distance is not None:
        result["distance_km"] = round(distance, 2)
    return result


def product_data(product: Product) -> dict:
    return {
        "id": product.id, "name": product.name, "description": product.description,
        "category": product.category, "price": product.price,
        "image_url": product.image_url, "is_available": product.is_available,
    }


@router.get("")
def list_shops(
    q: str | None = Query(default=None, description="Dükkan adı veya adresinde aranacak metin"),
    lat: float | None = Query(default=None, ge=-90, le=90, description="Kullanıcı enlemi"),
    lng: float | None = Query(default=None, ge=-180, le=180, description="Kullanıcı boylamı"),
    radius_km: float = Query(default=10, gt=0, le=100, description="Yakınlık yarıçapı (km)"),
    db: Session = Depends(get_db),
):
    if (lat is None) != (lng is None):
        raise HTTPException(status_code=422, detail="lat ve lng birlikte gönderilmelidir.")
    query = db.query(Shop)
    if q and q.strip():
        term = f"%{q.strip().lower()}%"
        query = query.filter(or_(Shop.name.ilike(term), Shop.address.ilike(term)))
    shops = query.all()
    items = []
    for shop in shops:
        distance = distance_km(lat, lng, shop) if lat is not None and lng is not None else None
        if distance is None or distance <= radius_km:
            items.append(shop_summary(shop, distance))
    if lat is not None:
        items.sort(key=lambda item: item["distance_km"])
    else:
        items.sort(key=lambda item: item["name"].lower())
    return {"success": True, "data": {"items": items, "count": len(items)}, "error": None}


@router.get("/{shop_id}")
def get_shop_detail(shop_id: str, db: Session = Depends(get_db)):
    shop = db.get(Shop, shop_id)
    if not shop:
        raise HTTPException(status_code=404, detail="Dükkan bulunamadı.")
    return {
        "success": True,
        "data": {
            **shop_summary(shop),
            "menu": [product_data(product) for product in shop.products],
        },
        "error": None,
    }


@router.get("/{shop_id}/menu")
def get_shop_menu(shop_id: str, db: Session = Depends(get_db)):
    shop = db.get(Shop, shop_id)
    if not shop:
        raise HTTPException(status_code=404, detail="Dükkan bulunamadı.")
    return {"success": True, "data": {"shop_id": shop.id, "shop_name": shop.name, "items": [product_data(product) for product in shop.products]}, "error": None}
