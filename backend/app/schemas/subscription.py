from pydantic import BaseModel, Field

from app.models.enums import PlanType


class SubscriptionPurchaseRequest(BaseModel):
    plan_type: PlanType
    card_token: str = Field(min_length=4, examples=["4242-4242-4242-4242"])


class SubscriptionChangeRequest(SubscriptionPurchaseRequest):
    pass
