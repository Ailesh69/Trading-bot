import hashlib
import hmac
import os
import time
from typing import Optional
from urllib.parse import urlencode

import requests

from bot.logging_config import setup_logging

logger = setup_logging()

BASE_URL = "https://testnet.binancefuture.com"
DEFAULT_TIMEOUT = 10


class BinanceClientError(Exception):
    """Raised when the Binance API returns an error or the network call fails."""

    def __init__(self, status_code: int, code: Optional[int], message: str) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(f"[HTTP {status_code}] code={code} {message}")


class BinanceFuturesClient:
    """Signed REST client for Binance Futures Testnet (USDT-M) using `requests`."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
    ) -> None:
        api_key = api_key or os.getenv("BINANCE_API_KEY")
        api_secret = api_secret or os.getenv("BINANCE_API_SECRET")

        if not api_key or not api_secret:
            raise RuntimeError(
                "Missing API credentials. Set BINANCE_API_KEY and "
                "BINANCE_API_SECRET in your environment or .env file."
            )

        self._api_secret = api_secret.encode()
        self._session = requests.Session()
        self._session.headers.update({"X-MBX-APIKEY": api_key})
        logger.info("Initialized Binance Futures Testnet client")

    def _signed_request(self, method: str, path: str, params: dict) -> object:
        params = dict(params)
        params["timestamp"] = int(time.time() * 1000)
        query = urlencode(params)
        signature = hmac.new(self._api_secret, query.encode(), hashlib.sha256).hexdigest()
        url = f"{BASE_URL}{path}?{query}&signature={signature}"

        logger.info("API request: %s %s params=%s", method, path, params)

        try:
            response = self._session.request(method, url, timeout=DEFAULT_TIMEOUT)
        except requests.RequestException as e:
            logger.exception("Network error calling %s %s", method, path)
            raise BinanceClientError(0, None, f"network error: {e}") from e

        try:
            payload = response.json()
        except ValueError:
            payload = {"msg": response.text or "non-JSON response"}

        if not response.ok:
            code = payload.get("code") if isinstance(payload, dict) else None
            msg = payload.get("msg") if isinstance(payload, dict) else str(payload)
            logger.error(
                "API error: status=%s code=%s msg=%s",
                response.status_code, code, msg,
            )
            raise BinanceClientError(response.status_code, code, msg or "unknown error")

        logger.info("API response: %s", payload)
        return payload

    def place_order(self, **params) -> dict:
        return self._signed_request("POST", "/fapi/v1/order", params)

    def get_open_orders(self, symbol: Optional[str] = None) -> list:
        params: dict = {}
        if symbol:
            params["symbol"] = symbol
        return self._signed_request("GET", "/fapi/v1/openOrders", params)
