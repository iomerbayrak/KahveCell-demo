from pydantic import BaseModel, Field

from app.models.enums import CupSize, OrderStatus


class OrderItemRequest(BaseModel):
    product_id: str
    quantity: int = Field(default=1, ge=1, le=20)
    size: CupSize = CupSize.M
    sugar: str = Field(default="normal", max_length=30)
    milk: str = Field(default="normal", max_length=30)
    extra_shot: bool = False


class CreateOrderRequest(BaseModel):
    shop_id: str
    product_id: str | None = None
    items: list[OrderItemRequest] | None = None
    size: CupSize = CupSize.M
    sugar: str = Field(default="normal", max_length=30)
    milk: str = Field(default="inek", max_length=30)
    extra_shot: int = Field(default=0, ge=0, le=3)
    notes: str | None = Field(default=None, max_length=500)


class UpdateOrderStatusRequest(BaseModel):
    status: OrderStatus


class VerifyQrRequest(BaseModel):
    qr_data: dict
