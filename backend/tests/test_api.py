"""API tests. Need MongoDB running as a replica set (docker compose up -d mongo)."""

import asyncio
from decimal import Decimal as D

from tests.conftest import PASSWORD, register_and_login


async def tx(client, headers, **body):
    return await client.post("/transactions", json=body, headers=headers)


async def balance(client, headers) -> D:
    res = await client.get("/wallet/balance", headers=headers)
    assert res.status_code == 200, res.text
    return D(res.json()["balance"])


async def tx_count(client, headers) -> int:
    res = await client.get("/transactions", headers=headers)
    assert res.status_code == 200, res.text
    return res.json()["total"]


# ------------------------------------------------------------------ auth


async def test_register_creates_wallet_with_zero_balance(client, auth_headers):
    assert await balance(client, auth_headers) == D("0")


async def test_register_returns_user_without_password(client):
    res = await client.post(
        "/auth/register",
        json={"name": "Asha", "email": "Asha@Example.com", "password": PASSWORD},
    )

    assert res.status_code == 201
    body = res.json()
    assert body["email"] == "asha@example.com"
    assert "password" not in body and "password_hash" not in body


async def test_duplicate_email_returns_409(client):
    user = {"name": "Asha", "email": "asha@example.com", "password": PASSWORD}
    await client.post("/auth/register", json=user)

    res = await client.post("/auth/register", json=user)

    assert res.status_code == 409
    assert res.json()["detail"]["code"] == "EMAIL_ALREADY_REGISTERED"


async def test_wrong_password_returns_401(client):
    await client.post(
        "/auth/register",
        json={"name": "Asha", "email": "asha@example.com", "password": PASSWORD},
    )

    res = await client.post("/auth/login", json={"email": "asha@example.com", "password": "wrong-pass"})

    assert res.status_code == 401
    assert res.json()["detail"]["code"] == "INVALID_CREDENTIALS"


async def test_protected_endpoints_require_a_valid_token(client):
    missing = await client.get("/wallet/balance")
    garbage = await client.get("/wallet/balance", headers={"Authorization": "Bearer not-a-jwt"})

    assert missing.status_code == 401
    assert garbage.status_code == 401
    assert missing.json()["detail"]["code"] == "NOT_AUTHENTICATED"


# ------------------------------------------------------- balance checks


async def test_deposit_and_withdraw_update_balance(client, auth_headers):
    res = await tx(client, auth_headers, type="deposit", amount="100")
    assert res.status_code == 201
    assert D(res.json()["balance_after"]) == D("100")

    res = await tx(client, auth_headers, type="withdraw", amount="30.50")
    assert res.status_code == 201

    assert await balance(client, auth_headers) == D("69.50")


async def test_withdraw_more_than_balance_is_rejected(client, auth_headers):
    await tx(client, auth_headers, type="deposit", amount="50")

    res = await tx(client, auth_headers, type="withdraw", amount="80")

    assert res.status_code == 400
    assert res.json()["detail"]["code"] == "INSUFFICIENT_BALANCE"
    assert await balance(client, auth_headers) == D("50")
    assert await tx_count(client, auth_headers) == 1  # failed withdraw left no ledger row


async def test_buy_more_than_balance_is_rejected(client, auth_headers):
    await tx(client, auth_headers, type="deposit", amount="100")

    res = await tx(client, auth_headers, type="buy", symbol="AAPL", quantity="1", price="150")

    assert res.status_code == 400
    assert res.json()["detail"]["code"] == "INSUFFICIENT_BALANCE"
    assert await balance(client, auth_headers) == D("100")

    pnl = (await client.get("/pnl", headers=auth_headers)).json()
    assert pnl["positions"] == []  # no position was created


async def test_sell_more_than_held_is_rejected(client, auth_headers):
    await tx(client, auth_headers, type="deposit", amount="1000")
    await tx(client, auth_headers, type="buy", symbol="AAPL", quantity="2", price="100")

    too_many = await tx(client, auth_headers, type="sell", symbol="AAPL", quantity="3", price="100")
    never_held = await tx(client, auth_headers, type="sell", symbol="MSFT", quantity="1", price="100")

    assert too_many.status_code == 400
    assert too_many.json()["detail"]["code"] == "INSUFFICIENT_HOLDINGS"
    assert never_held.status_code == 400
    assert await balance(client, auth_headers) == D("800")


async def test_invalid_transaction_body_returns_422(client, auth_headers):
    no_symbol = await tx(client, auth_headers, type="buy", quantity="1", price="10")
    negative = await tx(client, auth_headers, type="deposit", amount="-5")
    unknown = await tx(client, auth_headers, type="transfer", amount="5")

    assert no_symbol.status_code == 422
    assert negative.status_code == 422
    assert unknown.status_code == 422


async def test_concurrent_withdrawals_never_overdraw(client, auth_headers):
    await tx(client, auth_headers, type="deposit", amount="100")

    results = await asyncio.gather(
        *[tx(client, auth_headers, type="withdraw", amount="20") for _ in range(10)]
    )

    assert sum(r.status_code == 201 for r in results) == 5
    assert sum(r.status_code == 400 for r in results) == 5
    assert await balance(client, auth_headers) == D("0")


# ------------------------------------------------------------------- P&L


async def test_pnl_endpoint_matches_worked_example(client, auth_headers):
    await tx(client, auth_headers, type="deposit", amount="10000")
    await tx(client, auth_headers, type="buy", symbol="AAPL", quantity="10", price="100")
    await tx(client, auth_headers, type="buy", symbol="AAPL", quantity="10", price="120")
    await tx(client, auth_headers, type="sell", symbol="AAPL", quantity="5", price="130")
    res = await client.put("/prices/aapl", json={"price": "105"}, headers=auth_headers)
    assert res.status_code == 200
    assert res.json()["symbol"] == "AAPL"

    pnl = (await client.get("/pnl", headers=auth_headers)).json()

    assert D(pnl["realized_pnl"]) == D("100")
    assert D(pnl["unrealized_pnl"]) == D("-75")
    assert D(pnl["total_pnl"]) == D("25")

    [row] = pnl["positions"]
    assert row["symbol"] == "AAPL"
    assert D(row["quantity"]) == D("15")
    assert D(row["avg_cost"]) == D("110")
    assert D(row["current_price"]) == D("105")

    # 10000 - 1000 - 1200 + 650
    assert await balance(client, auth_headers) == D("8450")


# --------------------------------------------------------------- history


async def test_transaction_history_filters_and_pagination(client, auth_headers):
    await tx(client, auth_headers, type="deposit", amount="5000")
    await tx(client, auth_headers, type="buy", symbol="AAPL", quantity="2", price="100")
    await tx(client, auth_headers, type="buy", symbol="MSFT", quantity="1", price="300")
    await tx(client, auth_headers, type="sell", symbol="AAPL", quantity="1", price="110")

    async def get(params):
        res = await client.get("/transactions", params=params, headers=auth_headers)
        return res

    buys = (await get({"type": "buy"})).json()
    assert buys["total"] == 2
    assert {item["type"] for item in buys["items"]} == {"buy"}

    aapl = (await get({"symbol": "aapl"})).json()
    assert aapl["total"] == 2

    page2 = (await get({"page": 2, "page_size": 3})).json()
    assert page2["total"] == 4
    assert len(page2["items"]) == 1
    assert page2["items"][0]["type"] == "deposit"  # oldest is last

    future = (await get({"from": "2999-01-01T00:00:00Z"})).json()
    assert future["total"] == 0

    bad_range = await get({"from": "2026-12-31T00:00:00Z", "to": "2026-01-01T00:00:00Z"})
    assert bad_range.status_code == 422


async def test_users_only_see_their_own_data(client, auth_headers):
    await tx(client, auth_headers, type="deposit", amount="500")

    other_headers = await register_and_login(client)

    assert await balance(client, other_headers) == D("0")
    assert await tx_count(client, other_headers) == 0
