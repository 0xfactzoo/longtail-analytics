#!/usr/bin/env python3
"""Fetch survival cohorts for the Launchpad Survival Study — SAMPLE-ONLY.

SECURITY NOTE (11 Des 2026 13:53 WIB): the old PRO mode that read a raw
CoinGecko Analyst key from a repo `.env` was REMOVED, along with `.env`
itself and `scripts/probe_pro.py`. This script NEVER reads a key, NEVER
reads `.env`, and NEVER calls the Pro API.

Full cohorts are fetched ONLY via `scripts/fetch_survival_pro.py`, which
goes through the stored Coingecko connector (Secure Vault surrogate) and
never touches a raw key.

This script builds the sample dataset from the validated probe snapshots
(CoinGecko new_pools p1 + GeckoTerminal new_pools p1, both real pools
created 11 Dec 2026 06:12-06:15 UTC). Day-7/day-30 survival rates are null
here -- they CANNOT be computed keyless: CoinGecko keyless onchain calls
401 after a burst, and GeckoTerminal new_pools pagination only reaches
~5 minutes back (10 pages = 5 min). Writes data_quality="sample-only".

Run explicitly with `--fallback` (and `--force` to overwrite a full
survival.json). Running it bare refuses, so it can never accidentally
overwrite the PRO cohorts.

Survival definition (documented in README): a pool is ALIVE at day N if
its reserve_in_usd >= $100 at that age AND volume_24h > $0; DEAD otherwise.
Launchpad = dex_id (pump-fun / pumpswap / raydium / meteora / orca ...).
"""
import json, os, sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
PROBE = os.path.join(DATA, "probe_raw")


def fnum(v):
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None

def load_probe(fname):
    with open(os.path.join(PROBE, fname)) as f:
        return json.load(f)

def norm_cg(pool):
    a = pool.get("attributes", {})
    rel = pool.get("relationships", {})
    vol = a.get("volume_usd") or {}
    return {
        "pool_address": a.get("address"),
        "name": a.get("name"),
        "dex_id": (rel.get("dex", {}).get("data") or {}).get("id"),
        "created_at": a.get("pool_created_at"),
        "reserve_usd": fnum(a.get("reserve_in_usd")),
        "volume_24h_usd": fnum(vol.get("h24")),
        "fdv_usd": fnum(a.get("fdv_usd")),
        "source": "coingecko-new_pools",
    }

def norm_gt(pool):
    a = pool.get("attributes", {})
    rel = pool.get("relationships", {})
    vol = a.get("volume_usd") or {}
    return {
        "pool_address": a.get("address"),
        "name": a.get("name"),
        "dex_id": (rel.get("dex", {}).get("data") or {}).get("id"),
        "created_at": a.get("pool_created_at"),
        "reserve_usd": fnum(a.get("reserve_in_usd")),
        "volume_24h_usd": fnum(vol.get("h24")),
        "fdv_usd": fnum(a.get("fdv_usd")),
        "source": "geckoterminal-new_pools",
    }

def summarize(pools):
    from collections import Counter
    dex = Counter(p["dex_id"] for p in pools)
    reserves = sorted(p["reserve_usd"] for p in pools if p["reserve_usd"] is not None)
    med = reserves[len(reserves) // 2] if reserves else None
    dead_birth = sum(1 for p in pools if (p["reserve_usd"] or 0) < 100)
    no_vol = sum(1 for p in pools if not (p["volume_24h_usd"] or 0))
    return {
        "n_pools": len(pools),
        "dex_distribution": dict(dex),
        "median_reserve_usd": med,
        "reserve_lt_100_usd": dead_birth,
        "volume_24h_zero": no_vol,
    }

def fallback():
    pools, seen = [], set()
    for fname, norm in (("02_new_pools_p1.json", norm_cg), ("20_gt_new_pools_p1.json", norm_gt)):
        try:
            d = load_probe(fname)
        except FileNotFoundError:
            continue
        for q in d.get("data", []):
            p = norm(q)
            if p["pool_address"] and p["pool_address"] not in seen:
                seen.add(p["pool_address"])
                pools.append(p)
    out = {
        "study": "Launchpad Survival Study — Solana",
        "generated_at": "2026-12-11T06:30:00Z",
        "data_quality": "sample-only",
        "data_quality_note": ("Sample cohort only: 40 real pools created 11 Dec 2026 "
            "06:12-06:15 UTC. Day-7/day-30 survival rates are NOT computed here: "
            "CoinGecko keyless onchain calls return 401 after a burst and "
            "GeckoTerminal new_pools pagination only reaches ~5 minutes back. "
            "Full cohorts require the CoinGecko Analyst key via the stored "
            "connector — see scripts/fetch_survival_pro.py."),
        "cohorts": {
            "birth_2026-12-11": {
                "definition": "Pools created 11 Dec 2026 06:12-06:15 UTC (birth snapshot)",
                "summary": summarize(pools),
                "survival_day7_pct": None,
                "survival_day30_pct": None,
                "survival_note": "Cannot be measured until the cohort ages; needs Analyst key for historical cohorts.",
            }
        },
        "pools": pools,
    }
    with open(os.path.join(DATA, "sample_pools.json"), "w") as f:
        json.dump(pools, f, indent=2)
    with open(os.path.join(DATA, "survival.json"), "w") as f:
        json.dump(out, f, indent=2)
    print(f"FALLBACK: {len(pools)} sample pools -> data/survival.json (data_quality=sample-only)")
    print("  dex:", out["cohorts"]["birth_2026-12-11"]["summary"]["dex_distribution"])
    print("  median reserve:", out["cohorts"]["birth_2026-12-11"]["summary"]["median_reserve_usd"])
    return out

if __name__ == "__main__":
    if "--fallback" not in sys.argv:
        print("REFUSED: this script is sample-only and never overwrites data on a bare run.")
        print("  For full PRO cohorts, use: scripts/fetch_survival_pro.py (connector, no raw key).")
        print("  For the sample dataset, run: python3 scripts/fetch_survival.py --fallback")
        sys.exit(1)
    surv_path = os.path.join(DATA, "survival.json")
    if os.path.exists(surv_path) and "--force" not in sys.argv:
        with open(surv_path) as f:
            cur = json.load(f)
        if cur.get("data_quality") == "full":
            print("REFUSED: data/survival.json is data_quality=full (PRO cohorts).")
            print("  Re-run with --force to overwrite it with the sample-only dataset.")
            sys.exit(1)
    fallback()
