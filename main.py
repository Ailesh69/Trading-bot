from functools import lru_cache
from typing import Optional

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query

from bot.client import BinanceClientError, BinanceFuturesClient
from bot.logging_config import setup_logging
from bot.orders import get_open_orders, place_order
from bot.validators import OrderRequest

load_dotenv()
logger = setup_logging()

app = FastAPI(
    title="Binance Futures Testnet Trading Bot",
    description="Place market/limit orders and list open orders on Binance Futures Testnet.",
    version="1.0.0",
)


@lru_cache(maxsize=1)
def _build_client() -> BinanceFuturesClient:
    return BinanceFuturesClient()


def get_client() -> BinanceFuturesClient:
    """FastAPI dependency: lazy-init the Binance client; surface config errors as 500."""
    try:
        return _build_client()
    except RuntimeError as e:
        logger.error("Client init failed: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


def _binance_error_to_http(e: BinanceClientError) -> HTTPException:
    """Map a Binance/network error to a FastAPI HTTPException with a sensible status."""
    if e.status_code == 0:
        status = 503  # network failure reaching Binance
    elif 500 <= e.status_code < 600:
        status = 502  # upstream Binance error
    else:
        status = 400  # request was rejected by Binance (e.g. bad symbol, insufficient margin)
    return HTTPException(
        status_code=status,
        detail={"code": e.code, "message": e.message},
    )


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/order", status_code=200)
def create_order(
    request: OrderRequest,
    client: BinanceFuturesClient = Depends(get_client),
) -> dict:
    """Place a MARKET or LIMIT order on Binance Futures Testnet."""
    try:
        return place_order(client, request)
    except BinanceClientError as e:
        logger.error("Place order failed: %s", e)
        raise _binance_error_to_http(e)


@app.get("/orders")
def list_open_orders(
    symbol: Optional[str] = Query(
        None, description="Optional symbol filter, e.g. BTCUSDT"
    ),
    client: BinanceFuturesClient = Depends(get_client),
) -> list:
    """List open orders, optionally filtered by symbol."""
    try:
        return get_open_orders(client, symbol=symbol)
    except BinanceClientError as e:
        logger.error("List open orders failed: %s", e)
        raise _binance_error_to_http(e)
