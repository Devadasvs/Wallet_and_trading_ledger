"""Pure P&L math. No database needed.

Worked example used throughout:
  buy 10 @ 100, buy 10 @ 120  -> qty 20, avg 110
  sell 5 @ 130                -> realized +100, qty 15, avg 110
  price 105                   -> unrealized (105 - 110) * 15 = -75, total 25
"""

from decimal import Decimal as D

import pytest

from app.services.pnl import Position, apply_buy, apply_sell, summarize, unrealized_pnl


def test_avg_cost_after_two_buys():
    qty, avg = apply_buy(D("0"), D("0"), D("10"), D("100"))
    qty, avg = apply_buy(qty, avg, D("10"), D("120"))

    assert qty == D("20")
    assert avg == D("110")


def test_realized_pnl_on_partial_sell():
    qty, avg, realized = apply_sell(D("20"), D("110"), D("5"), D("130"))

    assert realized == D("100")
    assert qty == D("15")
    assert avg == D("110")  # average cost doesn't change on a sell


def test_selling_below_avg_cost_gives_negative_realized():
    _, _, realized = apply_sell(D("10"), D("250"), D("4"), D("230"))

    assert realized == D("-80")


def test_full_sell_resets_avg_cost():
    qty, avg, realized = apply_sell(D("15"), D("110"), D("15"), D("105"))

    assert qty == 0
    assert avg == 0
    assert realized == D("-75")


def test_cannot_sell_more_than_held():
    with pytest.raises(ValueError):
        apply_sell(D("5"), D("100"), D("6"), D("100"))


def test_unrealized_and_total_pnl():
    summary = summarize(
        [Position(symbol="AAPL", quantity=D("15"), avg_cost=D("110"), realized_pnl=D("100"))],
        {"AAPL": D("105")},
    )

    assert summary["realized_pnl"] == D("100.00")
    assert summary["unrealized_pnl"] == D("-75.00")
    assert summary["total_pnl"] == D("25.00")


def test_missing_price_means_no_unrealized_pnl():
    assert unrealized_pnl(D("3"), D("250"), None) == 0

    summary = summarize(
        [Position(symbol="TSLA", quantity=D("3"), avg_cost=D("250"), realized_pnl=D("0"))],
        {},
    )
    row = summary["positions"][0]
    assert row["current_price"] is None
    assert row["unrealized_pnl"] == D("0.00")


def test_totals_include_closed_positions():
    summary = summarize(
        [
            Position(symbol="AAPL", quantity=D("0"), avg_cost=D("0"), realized_pnl=D("50")),
            Position(symbol="MSFT", quantity=D("2"), avg_cost=D("400"), realized_pnl=D("0")),
        ],
        {"AAPL": D("999"), "MSFT": D("390")},
    )

    assert summary["realized_pnl"] == D("50.00")
    assert summary["unrealized_pnl"] == D("-20.00")
    assert summary["total_pnl"] == D("30.00")
