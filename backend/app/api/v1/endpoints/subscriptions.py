import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.v1.endpoints.auth import get_current_user
from app.core.database import get_db
from app.models import Payment, Subscription, User
from app.models.enums import PlanType, SubscriptionStatus
from app.schemas.subscription import SubscriptionChangeRequest, SubscriptionPurchaseRequest

router = APIRouter(prefix="/subscriptions", tags=["Subscriptions"])
payments_router = APIRouter(prefix="/payments", tags=["Payments"])

PLANS = {
    PlanType.STARTER.value: {"plan_type": "STARTER", "name": "Starter", "price": 89.99, "credits": 10, "guest_credits": 0},
    PlanType.PREMIUM.value: {"plan_type": "PREMIUM", "name": "Premium", "price": 149.99, "credits": 20, "guest_credits": 2},
    PlanType.UNLIMITED.value: {"plan_type": "UNLIMITED", "name": "Unlimited", "price": 249.99, "credits": -1, "guest_credits": 5},
}


def _plan(plan_type: PlanType) -> dict:
    return PLANS[plan_type.value]


def _subscription_data(subscription: Subscription | None):
    if not subscription:
        return None
    plan = PLANS[subscription.plan_type]
    return {
        "id": subscription.id, "plan_type": subscription.plan_type, "plan_name": plan["name"],
        "price": plan["price"], "remaining_credits": subscription.remaining_credits,
        "unlimited": subscription.remaining_credits == -1, "status": subscription.status,
        "started_at": subscription.started_at, "expires_at": subscription.expires_at,
    }


def _payment(user: User, plan_type: PlanType, card_token: str, db: Session) -> Payment:
    normalized = card_token.replace(" ", "")
    success = normalized in {"4242-4242-4242-4242", "4242424242424242"}
    payment = Payment(
        user_id=user.id, plan_type=plan_type.value, amount=_plan(plan_type)["price"],
        card_token=normalized, status="SUCCESS" if success else "FAILED",
        transaction_id=f"PAY-{uuid.uuid4().hex[:16].upper()}" if success else None,
    )
    db.add(payment)
    if not success:
        db.commit()
        raise HTTPException(status_code=402, detail="Ödeme başarısız. Test için 4242-4242-4242-4242 kullanın.")
    return payment


@router.get("/plans")
def list_plans():
    return {"success": True, "data": list(PLANS.values()), "error": None}


@payments_router.post("/process")
def process_payment(payload: SubscriptionPurchaseRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    payment = _payment(user, payload.plan_type, payload.card_token, db)
    db.commit()
    return {"success": True, "data": {"transaction_id": payment.transaction_id, "amount": payment.amount, "status": payment.status, "plan_type": payment.plan_type}, "error": None}


@router.post("")
def create_subscription(payload: SubscriptionPurchaseRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    active = db.query(Subscription).filter(Subscription.user_id == user.id, Subscription.status == SubscriptionStatus.ACTIVE.value).first()
    if active:
        raise HTTPException(status_code=409, detail="Zaten aktif aboneliğiniz var. Paket değişimi için PATCH /subscriptions/me kullanın.")
    payment = _payment(user, payload.plan_type, payload.card_token, db)
    now = datetime.now(timezone.utc)
    plan = _plan(payload.plan_type)
    subscription = Subscription(user_id=user.id, plan_type=payload.plan_type.value, remaining_credits=plan["credits"], guest_credits=plan["guest_credits"], status=SubscriptionStatus.ACTIVE.value, started_at=now, expires_at=now + timedelta(days=30))
    db.add(subscription)
    db.commit()
    db.refresh(subscription)
    return {"success": True, "data": {"subscription": _subscription_data(subscription), "transaction_id": payment.transaction_id}, "error": None}


@router.get("/me")
def get_my_subscription(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    subscription = db.query(Subscription).filter(Subscription.user_id == user.id, Subscription.status == SubscriptionStatus.ACTIVE.value).first()
    return {"success": True, "data": _subscription_data(subscription), "error": None}


@router.patch("/me")
def change_subscription(payload: SubscriptionChangeRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    subscription = db.query(Subscription).filter(Subscription.user_id == user.id, Subscription.status == SubscriptionStatus.ACTIVE.value).first()
    if not subscription:
        raise HTTPException(status_code=404, detail="Aktif abonelik bulunamadı.")
    if subscription.plan_type == payload.plan_type.value:
        raise HTTPException(status_code=400, detail="Zaten bu paketi kullanıyorsunuz.")
    payment = _payment(user, payload.plan_type, payload.card_token, db)
    plan = _plan(payload.plan_type)
    subscription.plan_type = payload.plan_type.value
    subscription.remaining_credits = plan["credits"]
    subscription.guest_credits = plan["guest_credits"]
    subscription.started_at = datetime.now(timezone.utc)
    subscription.expires_at = subscription.started_at + timedelta(days=30)
    db.commit()
    db.refresh(subscription)
    return {"success": True, "data": {"subscription": _subscription_data(subscription), "transaction_id": payment.transaction_id}, "error": None}


@router.delete("/me")
def cancel_subscription(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    subscription = db.query(Subscription).filter(Subscription.user_id == user.id, Subscription.status == SubscriptionStatus.ACTIVE.value).first()
    if not subscription:
        raise HTTPException(status_code=404, detail="Aktif abonelik bulunamadı.")
    subscription.status = SubscriptionStatus.CANCELLED.value
    db.commit()
    return {"success": True, "data": {"status": subscription.status}, "error": None}
