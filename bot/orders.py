from typing import Optional

from bot.client import BinanceFuturesClient
from bot.logging_config import setup_logging
from bot.validators import OrderRequest

logger = setup_logging()


def place_order(client: BinanceFuturesClient, request: OrderRequest) -> dict:
    """Place a validated order on Binance Futures Testnet and return the response."""
    logger.info(
        "Submitting %s %s order for %s qty=%s%s",
        request.order_type,
        request.side,
        request.symbol,
        request.quantity,
        f" price={request.price}" if request.price is not None else "",
    )
    return client.place_order(**request.to_binance_params())


def get_open_orders(
    client: BinanceFuturesClient, symbol: Optional[str] = None
) -> list:
    """Return all open orders, optionally filtered by symbol."""
    logger.info("Fetching open orders symbol=%s", symbol or "ALL")
    return client.get_open_orders(symbol=symbol)
