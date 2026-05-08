from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator


OrderSide = Literal["BUY", "SELL"]
OrderType = Literal["MARKET", "LIMIT"]


class OrderRequest(BaseModel):
    """Validated order input. Used as the FastAPI POST /order request body."""

    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: Decimal = Field(gt=Decimal("0"))
    price: Optional[Decimal] = Field(default=None, gt=Decimal("0"))

    @field_validator("symbol")
    @classmethod
    def _normalize_symbol(cls, v: str) -> str:
        v = v.strip().upper()
        if not v.isalnum():
            raise ValueError("symbol must be alphanumeric (e.g. BTCUSDT)")
        return v

    @model_validator(mode="after")
    def _check_price_for_limit(self) -> "OrderRequest":
        if self.order_type == "LIMIT" and self.price is None:
            raise ValueError("price is required for LIMIT orders")
        if self.order_type == "MARKET" and self.price is not None:
            self.price = None
        return self

    def to_binance_params(self) -> dict:
        params: dict = {
            "symbol": self.symbol,
            "side": self.side,
            "type": self.order_type,
            "quantity": str(self.quantity),
        }
        if self.order_type == "LIMIT":
            params["price"] = str(self.price)
            params["timeInForce"] = "GTC"
        return params
