#!/usr/bin/env python3
"""
Kalshi trade tracker — implements the spreadsheet described in the portfolio strategy.
Tracks: Date, Market, Buy Price, Sell Price, P&L, Notes
"""

import csv
import sys
from datetime import date
from pathlib import Path

TRACKER_FILE = Path("trades.csv")
FIELDNAMES = ["date", "market", "contracts", "buy_price", "sell_price", "pnl", "notes"]
STARTING_BALANCE = 285.00

MONTHLY_TARGETS = [
    (1, 285.00, 299.00),
    (2, 299.00, 317.00),
    (3, 317.00, 339.00),
    (4, 339.00, 363.00),
    (5, 363.00, 392.00),
    (6, 392.00, 423.00),
    (7, 423.00, 457.00),
    (8, 457.00, 494.00),
    (9, 494.00, 534.00),
    (10, 534.00, 577.00),
    (11, 577.00, 629.00),
    (12, 629.00, 686.00),
    (13, 686.00, 748.00),
    (14, 748.00, 815.00),
    (15, 815.00, 888.00),
    (16, 888.00, 968.00),
    (17, 968.00, 1016.00),
]


def _init_file():
    if not TRACKER_FILE.exists():
        with open(TRACKER_FILE, "w", newline="") as f:
            csv.DictWriter(f, fieldnames=FIELDNAMES).writeheader()


def _read_trades():
    _init_file()
    with open(TRACKER_FILE, newline="") as f:
        return list(csv.DictReader(f))


def _write_trades(trades):
    with open(TRACKER_FILE, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(trades)


def add_trade(market, contracts, buy_price, sell_price=None, notes="", trade_date=None):
    """Log a trade. sell_price=None means the position is still open."""
    _init_file()
    pnl = ""
    if sell_price is not None:
        pnl = round((sell_price - buy_price) * int(contracts), 2)
    row = {
        "date": trade_date or str(date.today()),
        "market": market,
        "contracts": contracts,
        "buy_price": buy_price,
        "sell_price": sell_price if sell_price is not None else "",
        "pnl": pnl,
        "notes": notes,
    }
    with open(TRACKER_FILE, "a", newline="") as f:
        csv.DictWriter(f, fieldnames=FIELDNAMES).writerow(row)
    status = f"P&L: ${pnl:+.2f}" if pnl != "" else "open position"
    print(f"Logged: {market} | {contracts} contracts @ {buy_price} -> {sell_price or 'open'} | {status}")


def close_trade(market, sell_price, notes=""):
    """Close the most recent open position for a market."""
    trades = _read_trades()
    for trade in reversed(trades):
        if trade["market"].lower() == market.lower() and trade["sell_price"] == "":
            trade["sell_price"] = sell_price
            pnl = round((float(sell_price) - float(trade["buy_price"])) * int(trade["contracts"]), 2)
            trade["pnl"] = pnl
            if notes:
                trade["notes"] = notes
            _write_trades(trades)
            print(f"Closed: {market} @ {sell_price} | P&L: ${pnl:+.2f}")
            return
    print(f"No open position found for '{market}'")


def summary():
    """Print a P&L summary and account balance."""
    trades = _read_trades()
    if not trades:
        print("No trades logged yet.")
        return

    closed = [t for t in trades if t["pnl"] != ""]
    open_positions = [t for t in trades if t["pnl"] == ""]

    total_pnl = sum(float(t["pnl"]) for t in closed)
    wins = [t for t in closed if float(t["pnl"]) > 0]
    losses = [t for t in closed if float(t["pnl"]) <= 0]
    win_rate = len(wins) / len(closed) * 100 if closed else 0

    balance = STARTING_BALANCE + total_pnl

    print("=" * 50)
    print("TRADE SUMMARY")
    print("=" * 50)
    print(f"Starting balance:  ${STARTING_BALANCE:.2f}")
    print(f"Current balance:   ${balance:.2f}")
    print(f"Total P&L:         ${total_pnl:+.2f}")
    print(f"Closed trades:     {len(closed)} ({len(wins)} wins / {len(losses)} losses)")
    print(f"Win rate:          {win_rate:.1f}%")
    print(f"Open positions:    {len(open_positions)}")

    if open_positions:
        print("\nOpen positions:")
        for t in open_positions:
            print(f"  {t['date']} | {t['market']} | {t['contracts']}x @ {t['buy_price']}")

    # Show which monthly target we're on
    for month, start, target in MONTHLY_TARGETS:
        if balance < target:
            progress = (balance - start) / (target - start) * 100 if target > start else 100
            print(f"\nMonth {month} target: ${target:.2f} | Progress: {progress:.1f}%")
            break
    else:
        print("\nGoal reached! $1,000 target achieved.")

    print("=" * 50)


def list_trades():
    """Print all logged trades."""
    trades = _read_trades()
    if not trades:
        print("No trades logged yet.")
        return
    header = f"{'DATE':<12} {'MARKET':<30} {'CTRS':>4} {'BUY':>6} {'SELL':>6} {'P&L':>8}  NOTES"
    print(header)
    print("-" * len(header))
    for t in trades:
        pnl_str = f"${float(t['pnl']):+.2f}" if t["pnl"] != "" else "open"
        sell_str = t["sell_price"] if t["sell_price"] else "-"
        print(f"{t['date']:<12} {t['market']:<30} {t['contracts']:>4} {t['buy_price']:>6} {sell_str:>6} {pnl_str:>8}  {t['notes']}")


USAGE = """
Kalshi Trade Tracker

Usage:
  python trade_tracker.py add <market> <contracts> <buy_price> [sell_price] [notes]
  python trade_tracker.py close <market> <sell_price> [notes]
  python trade_tracker.py list
  python trade_tracker.py summary

Examples:
  python trade_tracker.py add "Fed Rate Yes" 20 0.85
  python trade_tracker.py add "CPI Below 3%" 10 0.78 0.91 "strong consensus"
  python trade_tracker.py close "Fed Rate Yes" 1.00
  python trade_tracker.py summary
""".strip()


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(USAGE)
        return

    cmd = args[0]
    if cmd == "add":
        if len(args) < 4:
            print("Usage: add <market> <contracts> <buy_price> [sell_price] [notes]")
            sys.exit(1)
        market = args[1]
        contracts = int(args[2])
        buy_price = float(args[3])
        sell_price = float(args[4]) if len(args) > 4 else None
        notes = args[5] if len(args) > 5 else ""
        add_trade(market, contracts, buy_price, sell_price, notes)

    elif cmd == "close":
        if len(args) < 3:
            print("Usage: close <market> <sell_price> [notes]")
            sys.exit(1)
        close_trade(args[1], float(args[2]), args[3] if len(args) > 3 else "")

    elif cmd == "list":
        list_trades()

    elif cmd == "summary":
        summary()

    else:
        print(f"Unknown command: {cmd}\n")
        print(USAGE)
        sys.exit(1)


if __name__ == "__main__":
    main()
