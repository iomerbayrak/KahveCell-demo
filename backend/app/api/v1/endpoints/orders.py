import hashlib
import hmac
import base64
from io import BytesIO
import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.v1.endpoints.auth import get_current_user, require_roles
from app.core.config import settings
from app.core.database import get_db
from app.models import Order, OrderItem, Product, Shop, Subscription, User
from app.models.enums import OrderStatus, SubscriptionStatus, UserRole
from app.schemas.order import CreateOrderRequest, OrderItemRequest, UpdateOrderStatusRequest, VerifyQrRequest

router = APIRouter(prefix="/orders", tags=["Orders"])


def _qr_signature(data: dict) -> str:
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hmac.new(settings.qr_secret_key.encode(), canonical.encode(), hashlib.sha256).hexdigest()


def _qr_data(order: Order) -> dict:
    created_at = order.created_at.replace(tzinfo=timezone.utc) if order.created_at.tzinfo is None else order.created_at
    return {
        "order_id": order.id, "user_id": order.user_id, "shop_id": order.shop_id,
        "created_at": created_at.isoformat(), "signature": order.qr_signature,
    }


def _qr_image(data: dict) -> str:
    import qrcode

    image = qrcode.make(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    output = BytesIO()
    image.save(output, format="PNG")
    return "data:image/png;base64," + base64.b64encode(output.getvalue()).decode("ascii")


def _order_data(order: Order) -> dict:
    qr_data = _qr_data(order)
    items = [{
        "product_id": item.product_id, "product_name": item.product.name,
        "quantity": item.quantity, "size": item.size, "sugar": item.sugar,
        "milk": item.milk, "extra_shot": item.extra_shot,
        "unit_price": item.product.price, "total_price": item.product.price * item.quantity,
    } for item in order.items]
    if not items and order.product:
        items = [{"product_id": order.product_id, "product_name": order.product.name, "quantity": 1, "size": order.size, "sugar": order.sugar, "milk": order.milk, "extra_shot": bool(order.extra_shot), "unit_price": order.product.price, "total_price": order.product.price}]
    return {
        "id": order.id, "shop_id": order.shop_id, "shop_name": order.shop.name,
        "product_id": order.product_id, "product_name": order.product.name if order.product else (items[0]["product_name"] if items else None),
        "items": items, "total_price": sum(item["total_price"] for item in items),
        "size": order.size, "sugar": order.sugar, "milk": order.milk,
        "extra_shot": order.extra_shot, "notes": order.notes, "status": order.status,
        "is_favorite": order.is_favorite, "created_at": order.created_at,
        "updated_at": order.updated_at, "qr_data": qr_data, "qr_image": _qr_image(qr_data),
    }


@router.post("")
def create_order(
    payload: CreateOrderRequest,
    user: User = Depends(require_roles(UserRole.CUSTOMER)),
    db: Session = Depends(get_db),
):
    subscription = db.query(Subscription).filter(
        Subscription.user_id == user.id,
        Subscription.status == SubscriptionStatus.ACTIVE.value,
    ).first()
    if not subscription:
        raise HTTPException(status_code=403, detail="Sipariş vermek için aktif bir aboneliğiniz olmalı.")
    if subscription.expires_at and subscription.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        raise HTTPException(status_code=403, detail="Aboneliğinizin süresi dolmuş.")
    if subscription.remaining_credits == 0:
        raise HTTPException(status_code=403, detail="Kahve hakkınız bitmiş. Yeni paket satın alın veya yükseltin.")
    raw_items = payload.items or ([OrderItemRequest(product_id=payload.product_id, quantity=1, size=payload.size, sugar=payload.sugar, milk=payload.milk, extra_shot=bool(payload.extra_shot))] if payload.product_id else [])
    if not raw_items:
        raise HTTPException(status_code=422, detail="Sipariş en az bir ürün içermeli.")
    shop = db.get(Shop, payload.shop_id)
    products = [db.get(Product, item.product_id) for item in raw_items]
    if not shop or any(not product or product.shop_id != payload.shop_id for product in products):
        raise HTTPException(status_code=404, detail="Dükkan veya ürün bulunamadı.")
    if any(not product.is_available for product in products) or not shop.is_open:
        raise HTTPException(status_code=409, detail="Dükkan veya ürün şu anda siparişe açık değil.")
    total_quantity = sum(item.quantity for item in raw_items)
    if subscription.remaining_credits > 0 and subscription.remaining_credits < total_quantity:
        raise HTTPException(status_code=403, detail=f"Bu sipariş için {total_quantity} kahve hakkı gerekiyor, {subscription.remaining_credits} hakkınız kaldı.")
    if subscription.remaining_credits > 0:
        subscription.remaining_credits -= total_quantity
    order = Order(
        user_id=user.id, shop_id=shop.id, product_id=products[0].id, subscription_id=subscription.id,
        size=raw_items[0].size.value if hasattr(raw_items[0].size, "value") else raw_items[0].size,
        sugar=raw_items[0].sugar, milk=raw_items[0].milk, extra_shot=int(raw_items[0].extra_shot),
        notes=payload.notes, status=OrderStatus.CREATED.value,
    )
    db.add(order)
    db.flush()
    for item, product in zip(raw_items, products):
        db.add(OrderItem(order_id=order.id, product_id=product.id, quantity=item.quantity, size=item.size.value if hasattr(item.size, "value") else item.size, sugar=item.sugar, milk=item.milk, extra_shot=item.extra_shot))
    order.qr_signature = _qr_signature({
        "order_id": order.id, "user_id": order.user_id, "shop_id": order.shop_id,
        "created_at": order.created_at.replace(tzinfo=timezone.utc).isoformat() if order.created_at.tzinfo is None else order.created_at.isoformat(),
    })
    db.commit()
    db.refresh(order)
    return {"success": True, "data": {"order": _order_data(order), "remaining_credits": subscription.remaining_credits}, "error": None}


@router.get("/history")
def order_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    orders = db.query(Order).filter(Order.user_id == user.id).order_by(Order.created_at.desc()).all()
    return {"success": True, "data": [_order_data(order) for order in orders], "error": None}


@router.get("/shop")
def shop_orders(user: User = Depends(require_roles(UserRole.SHOP_OWNER)), db: Session = Depends(get_db)):
    orders = db.query(Order).join(Shop).filter(Shop.owner_id == user.id).order_by(Order.created_at.desc()).all()
    return {"success": True, "data": [_order_data(order) for order in orders], "error": None}


@router.get("/{order_id}")
def get_order(order_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    order = db.get(Order, order_id)
    if not order or (order.user_id != user.id and order.shop.owner_id != user.id):
        raise HTTPException(status_code=404, detail="Sipariş bulunamadı.")
    return {"success": True, "data": _order_data(order), "error": None}


@router.patch("/{order_id}/status")
def update_order_status(order_id: str, payload: UpdateOrderStatusRequest, user: User = Depends(require_roles(UserRole.SHOP_OWNER)), db: Session = Depends(get_db)):
    order = db.get(Order, order_id)
    if not order or order.shop.owner_id != user.id:
        raise HTTPException(status_code=404, detail="Sipariş bulunamadı veya bu dükkan size ait değil.")
    allowed = {
        OrderStatus.CREATED.value: {OrderStatus.ACCEPTED.value},
        OrderStatus.ACCEPTED.value: {OrderStatus.PREPARING.value},
        OrderStatus.PREPARING.value: {OrderStatus.READY.value},
        OrderStatus.READY.value: {OrderStatus.COMPLETED.value},
    }
    if payload.status.value not in allowed.get(order.status, set()):
        raise HTTPException(status_code=409, detail=f"Geçersiz durum geçişi: {order.status} → {payload.status.value}.")
    order.status = payload.status.value
    db.commit()
    db.refresh(order)
    return {"success": True, "data": _order_data(order), "error": None}


@router.post("/{order_id}/verify-qr")
def verify_qr(order_id: str, payload: VerifyQrRequest, user: User = Depends(require_roles(UserRole.SHOP_OWNER)), db: Session = Depends(get_db)):
    order = db.get(Order, order_id)
    if not order or order.shop.owner_id != user.id:
        raise HTTPException(status_code=404, detail="Sipariş bulunamadı veya bu dükkan size ait değil.")
    provided = dict(payload.qr_data)
    signature = provided.pop("signature", None)
    valid = (
        provided.get("order_id") == order.id and provided.get("user_id") == order.user_id and
        provided.get("shop_id") == order.shop_id and hmac.compare_digest(signature or "", _qr_signature(provided))
    )
    if not valid:
        raise HTTPException(status_code=400, detail="Geçersiz veya sahte QR kodu.")
    return {"success": True, "data": {"valid": True, "message": "QR gerçek ve bu dükkanın siparişine ait."}, "error": None}
