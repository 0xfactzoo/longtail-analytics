#!/usr/bin/env python3
"""Daily recap generator (fitur kedua): membaca data/survival.json +
harga SOL dari cache probe, menulis docs/recap-YYYY-MM-DD.md.
Tidak memanggil API — bekerja penuh dari data cache, jadi bisa jalan
tanpa key. Dengan key, ganti sumber harga dengan live /simple/price.
"""
import json, os, sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

def main(day=None):
    day = day or date.today().isoformat()
    surv = json.load(open(os.path.join(DATA, "survival.json")))
    try:
        price = json.load(open(os.path.join(DATA, "probe_raw", "07_simple_price.json")))
        sol = price.get("solana", {}).get("usd")
    except FileNotFoundError:
        sol = None
    try:
        chart = json.load(open(os.path.join(DATA, "probe_raw", "18_sol_market_chart.json")))
        prices = chart.get("prices", [])
        chg7d = ((prices[-1][1] / prices[0][1]) - 1) * 100 if len(prices) > 1 else None
    except (FileNotFoundError, IndexError):
        chg7d = None
    cohort = surv["cohorts"]["birth_2026-12-11"]["summary"]
    lines = [
        f"# Daily Recap — {day}",
        "",
        f"- SOL price (cached probe): ${sol} USD" + (f" | 7d change: {chg7d:+.1f}%" if chg7d is not None else ""),
        f"- Birth cohort 11 Dec 2026: {cohort['n_pools']} pools, dex {cohort['dex_distribution']}",
        f"- Median reserve at birth: ${cohort['median_reserve_usd']:.0f}" if cohort["median_reserve_usd"] else "- Median reserve at birth: n/a",
        f"- Pools with reserve < $100 at birth: {cohort['reserve_lt_100_usd']}",
        f"- Pools with zero 24h volume at birth: {cohort['volume_24h_zero']}",
        f"- Data quality: {surv['data_quality']} — {surv['data_quality_note'][:120]}...",
        "",
        "Method: counts are from real pools fetched 11 Dec 2026 06:12-06:15 UTC "
        "(CoinGecko new_pools + GeckoTerminal new_pools). Scores are ours, not CoinGecko's.",
        "Source: CoinGecko API. Data: CoinGecko API.",
    ]
    out = os.path.join(ROOT, "docs", f"recap-{day}.md")
    with open(out, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Wrote {out}")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
