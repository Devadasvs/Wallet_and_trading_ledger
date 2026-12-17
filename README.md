# Wallet & Trading Ledger

A mini wallet and trading ledger. Users register, get a wallet, deposit and withdraw cash, buy and sell symbols, and see their realized and unrealized P&L.

| Part | Stack |
| --- | --- |
| Backend | Python 3.12, FastAPI, PyMongo (async), Pydantic v2, PyJWT, pwdlib (Argon2) |
| Database | MongoDB 7, run as a single-node replica set (needed for transactions) |
| Frontend | React 19, TypeScript, Vite, React Router, TanStack Query, axios, Recharts |
| Tests | pytest, pytest-asyncio, httpx |

## Quick start (Docker)

Needs Docker Desktop.

```bash
cp backend/.env.example backend/.env      # then set JWT_SECRET (see below)
docker compose up -d --build              # MongoDB + API
docker compose exec api python -m scripts.seed
```

- API docs (Swagger): http://localhost:8000/docs
- Demo login from the seed: `demo@example.com` / `demo12345`

Then start the frontend (next section).

## Local setup without Docker for the API

MongoDB still has to run as a replica set, so start it with Compose:

```bash
docker compose up -d mongo
```

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # Windows
# source .venv/bin/activate      # macOS / Linux
pip install -r requirements-dev.txt
cp .env.example .env              # then set JWT_SECRET
python -m scripts.seed            # optional demo data
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open http://localhost:5173.

## Environment variables

`backend/.env` (see `backend/.env.example`):

| Variable | Example | Purpose |
| --- | --- | --- |
| `MONGO_URI` | `mongodb://localhost:27017/?directConnection=true` | `directConnection=true` lets your machine reach the replica set, whose member is named `mongo:27017` inside Docker |
| `DB_NAME` | `wallet` | Database name |
| `JWT_SECRET` | 64 hex characters | Generate one: `python -c "import secrets; print(secrets.token_hex(32))"` |
| `JWT_EXPIRE_MINUTES` | `60` | Token lifetime |
| `CORS_ORIGINS` | `http://localhost:5173` | Comma-separated list of allowed frontend origins |

`frontend/.env` (see `frontend/.env.example`):

| Variable | Example | Purpose |
| --- | --- | --- |
| `VITE_API_URL` | `http://localhost:8000` | API base URL |
| `VITE_CURRENCY` | `USD` | Currency code used to format money |

## Running the tests

MongoDB must be running (`docker compose up -d mongo`).

```bash
cd backend
pytest
```

The tests use a separate `wallet_test` database and drop it after each test.

- `tests/test_pnl_math.py`: average cost, realized and unrealized P&L, closed positions and missing prices (pure functions, no database)
- `tests/test_api.py`: auth, insufficient balance and holdings, 10 concurrent withdrawals that must never overdraw, the P&L endpoint, filters and pagination, and data isolation between users

## Using the API from Swagger

1. `POST /auth/register` with a name, email and password.
2. `POST /auth/login` and copy `access_token` from the response.
3. Click **Authorize**, paste the token, click **Authorize**.
4. Try `POST /transactions`. The request body has a dropdown of examples for deposit, withdraw, buy and sell.

Every endpoint except register and login needs the token.

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/auth/register` | Create a user and their wallet |
| POST | `/auth/login` | Get a JWT |
| GET | `/wallet/balance` | Current balance |
| POST | `/transactions` | Deposit, withdraw, buy or sell |
| GET | `/transactions` | History with `page`, `page_size`, `type`, `symbol`, `from`, `to` |
| PUT | `/prices/{symbol}` | Set a symbol's current price |
| GET | `/prices` | List prices |
| GET | `/pnl` | Realized, unrealized and total P&L, with a per-symbol breakdown |

Money and quantities are sent and returned as strings (for example `"1250.00"`) so they stay exact.

## Design decisions

### Keeping the balance in sync: MongoDB transactions

Every write runs inside a multi-document transaction (`session.with_transaction`).

- **Why a transaction:** a buy changes three documents: the wallet (debit), the position (quantity and average cost) and the ledger (a new transaction row). An atomic update only covers one document. Without a transaction, a crash between steps could debit the wallet with no holding recorded.
- **Why also a conditional update:** inside the transaction, debits use `find_one_and_update({"balance": {"$gte": cost}}, {"$inc": {"balance": -cost}})`. The balance check and the debit happen in one operation, so there is no read-then-write gap.
- **Concurrent requests:** if two requests change the same wallet or position at once, MongoDB aborts one with a write conflict. `with_transaction` reruns it, and it then sees the new balance. The test `test_concurrent_withdrawals_never_overdraw` sends 10 withdrawals of 20 against a balance of 100; exactly 5 succeed.
- **Cost:** transactions need a replica set, which is why Compose starts Mongo with `--replSet rs0`.

### P&L method: average cost

- **Buy:** `new_avg = (qty × avg + q × price) / (qty + q)`
- **Sell:** `realized += (price − avg) × q`. The average cost doesn't change, and resets to 0 when the position is closed.
- **Unrealized:** `(current_price − avg) × qty`. Total = realized + unrealized.

Average cost keeps one number per position, updates in O(1), and matches the "avg price" most broker apps show. FIFO is more accurate for tax lots but needs every buy lot stored and consumed in order, which adds complexity this project doesn't need.

Worked example (also used in the tests): buy 10 @ 100, buy 10 @ 120 gives avg 110. Sell 5 @ 130 gives realized +100. At a price of 105, unrealized is −75, so total P&L is +25.

Other rules:

- If a symbol has no price yet, `current_price` is `null` and its unrealized P&L is 0.
- Closed positions stay in `/pnl` so their realized P&L still counts.
- Prices are global (one price per symbol for all users), set with `PUT /prices/{symbol}`. No external API is called.

### Money

- **Decimals, not floats:** amounts are Python `Decimal` and MongoDB `Decimal128`, never floats.
- **Rounding:** cash moved by a buy or sell is `quantity × price` rounded to 2 decimals (half up). P&L is calculated at full precision and rounded to 2 decimals only in responses.
- **Precision limits:** quantity allows up to 8 decimal places, price up to 4, and deposit and withdraw amounts up to 2.

### Errors and status codes

Business errors have one shape: `{"detail": {"code": "INSUFFICIENT_BALANCE", "message": "..."}}`.

| Code | When |
| --- | --- |
| 200 | Successful read or price update |
| 201 | User registered, transaction created |
| 400 | A valid request broke a business rule: `INSUFFICIENT_BALANCE`, `INSUFFICIENT_HOLDINGS` |
| 401 | Missing, invalid or expired token (`NOT_AUTHENTICATED`), or wrong login (`INVALID_CREDENTIALS`) |
| 404 | Wallet not found |
| 409 | Email already registered |
| 422 | Request failed validation (FastAPI's default body), `from` after `to`, or a trade whose total rounds to 0.00 |

400 and 422 are kept apart on purpose: 422 means the request was malformed, 400 means it was well formed but not allowed. The frontend can treat them differently.

### Auth

- **Passwords:** hashed with Argon2id via pwdlib.
- **Login timing:** a login with an unknown email still checks a dummy hash, so its response time matches a wrong password. Both return the same message, so the API doesn't reveal which emails exist.
- **Swagger:** the API uses `HTTPBearer`, so Swagger's **Authorize** button takes a pasted token. `OAuth2PasswordBearer` would need a form-encoded login with a `username` field.

### Frontend token storage

- **Where:** the token is kept in memory and copied to `sessionStorage`. A refresh keeps you logged in, and closing the tab logs you out.
- **Expiry:** the app logs out by itself when the token expires or the API returns 401.
- **Trade-off:** any script running on the page through XSS can read `sessionStorage`. For production, a safer setup is a short-lived access token held only in memory, plus a refresh token in an httpOnly, SameSite cookie with CSRF protection. That was left out here to keep the API's Bearer flow the same for Swagger and the app.

### Dashboard chart: P&L per symbol

The chart shows total P&L per symbol as green and red bars. The other option, balance over time, only tracks cash: buying shares lowers the balance even though nothing was lost, so it reads like a loss. P&L per symbol answers "what is making or losing money?" and reuses the `/pnl` data.

## Project structure

```
backend/
  app/
    main.py            app setup, lifespan (Mongo + indexes), error handler, routers
    db.py              client/db dependencies, index creation
    deps.py            get_current_user (Bearer token)
    core/              config, security (hashing, JWT), errors, decimal helpers
    routers/           auth, wallet, transactions, prices, pnl (HTTP layer only)
    services/          business logic, no FastAPI imports
    schemas/           Pydantic request and response models
  scripts/seed.py      demo data
  tests/
frontend/
  src/
    api/               axios client, endpoints, types, token storage
    auth/              auth context and route guards
    components/        cards, tables, forms, chart, loading/error/empty states
    pages/             login, register, dashboard, transactions
docker-compose.yml     MongoDB replica set + API
```

## What I'd add next

- Refresh tokens and httpOnly cookies
- Rate limiting on login
- Idempotency keys on `POST /transactions`, so a retried request isn't applied twice
- FIFO as an alternative cost basis
- Frontend tests (React Testing Library) and CI that runs both test suites
