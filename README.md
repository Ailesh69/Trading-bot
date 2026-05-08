# Binance Futures Testnet Trading Bot — FastAPI

A small FastAPI service that places **Market** and **Limit** orders on the
[Binance USDT-M Futures Testnet](https://testnet.binancefuture.com) and lists
open orders. Built with raw `requests` (HMAC-SHA256 signed) — no SDK.

## Endpoints

| Method | Path      | Description                                              |
|--------|-----------|----------------------------------------------------------|
| `POST` | `/order`  | Place a MARKET or LIMIT order                            |
| `GET`  | `/orders` | List open orders (optional `?symbol=BTCUSDT`)            |
| `GET`  | `/health` | Liveness check                                           |

Interactive Swagger docs are available at `/docs` once the server is running.

## Project structure

```
PrimeTrade/
  bot/
    __init__.py
    client.py           # Binance REST calls via requests, HMAC-SHA256 signed
    orders.py           # order placement + open-orders logic
    validators.py       # Pydantic request validation
    logging_config.py   # logger setup (file + console)
  main.py               # FastAPI app
  requirements.txt
  .env.example
  README.md
```

## Setup

1. Register a Binance Futures Testnet account at
   https://testnet.binancefuture.com and generate an API Key + Secret.

2. Create a virtual environment and install dependencies:

   ```bash
   python -m venv .venv
   .venv\Scripts\activate          # Windows
   # source .venv/bin/activate     # macOS / Linux
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and fill in your keys:

   ```
   BINANCE_API_KEY=...
   BINANCE_API_SECRET=...
   ```

## Run

```bash
uvicorn main:app --reload --port 8000
```

Open the interactive docs at http://localhost:8000/docs.

## Examples

### Place a MARKET order

```bash
curl -X POST http://localhost:8000/order \
  -H "Content-Type: application/json" \
  -d '{
        "symbol": "BTCUSDT",
        "side": "BUY",
        "order_type": "MARKET",
        "quantity": "0.001"
      }'
```

### Place a LIMIT order

```bash
curl -X POST http://localhost:8000/order \
  -H "Content-Type: application/json" \
  -d '{
        "symbol": "BTCUSDT",
        "side": "SELL",
        "order_type": "LIMIT",
        "quantity": "0.001",
        "price": "65000"
      }'
```

### Sample response

```json
{
  "orderId": 123456789,
  "symbol": "BTCUSDT",
  "status": "FILLED",
  "executedQty": "0.001",
  "avgPrice": "64523.10",
  "side": "BUY",
  "type": "MARKET"
}
```

### List open orders

```bash
curl http://localhost:8000/orders
curl "http://localhost:8000/orders?symbol=BTCUSDT"
```

All API requests, responses, and errors are also written to `bot.log` in the
project root.

## Request body schema (`POST /order`)

| Field        | Type     | Required           | Notes                              |
|--------------|----------|--------------------|------------------------------------|
| `symbol`     | string   | yes                | e.g. `BTCUSDT`, alphanumeric       |
| `side`       | enum     | yes                | `BUY` or `SELL`                    |
| `order_type` | enum     | yes                | `MARKET` or `LIMIT`                |
| `quantity`   | decimal  | yes                | > 0; sent as a string is fine      |
| `price`      | decimal  | required for LIMIT | > 0                                |

## HTTP status codes

| Status | When                                                                      |
|--------|---------------------------------------------------------------------------|
| 200    | Success                                                                   |
| 422    | Pydantic validation failed (bad body, missing field, wrong enum, etc.)    |
| 400    | Binance rejected the order (bad symbol, precision, insufficient margin)   |
| 500    | Server misconfiguration (`BINANCE_API_KEY` / `BINANCE_API_SECRET` missing)|
| 502    | Binance returned a 5xx upstream error                                     |
| 503    | Network failure reaching Binance                                          |

## Assumptions

- Quantity and price must respect the symbol's exchange filters
  (`LOT_SIZE`, `PRICE_FILTER`); the bot forwards what you send and surfaces any
  Binance error rather than auto-rounding.
- LIMIT orders default to `timeInForce=GTC`.
- A single Binance client is built lazily on first request and reused
  (connection pooling via `requests.Session`).
- The bot does not manage leverage or margin type — set those in the Testnet UI
  before placing orders.
- Logging goes to `bot.log` next to `main.py`; rotate or delete manually.

## Logs

Every API request, response, and error is logged to `bot.log` (and stderr).
The HMAC `signature` parameter is **not** logged; the rest of the params are.
