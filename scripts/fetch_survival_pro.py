#!/usr/bin/env python3
"""Fase 2 PRO fetch: cohorts day-7 / day-30 via the CoinGecko connector.

Auth is surrogate-only: calls go through
~/workspace/custom-connectors/custom.coingecko/bin/coingecko.py, which
attaches an hsurr: surrogate that authd swaps for the real key on
approved egress. This script NEVER reads .env, NEVER reads any raw key,
and NEVER prints a key or a surrogate. It deliberately does NOT reuse
fetch_survival.py PRO mode (that mode reads COINGECKO_API_KEY from .env).

What it does:
  megafilter 1 page/hour x 24 slices for 2026-12-04 (day-7) and
  2026-11-11 (day-30), stratified sample, no checks filter (same design
  as fetch_survival.py fetch_cohort, verified by probe_pro.py).
  Then an enrichment sample (10 pools/cohort): pool detail, token info,
  OHLCV/day, to verify megafilter values against detail endpoints.
  Merges both cohorts into data/survival.json (data_quality full/partial).

Prints only counts, statuses and survival rates. Raw responses are
saved to data/pro_megafilter_*_raw.json and data/pro_enrich_sample.json.
"""
import json
import math
import os
import sys
import time
from collections import Counter
from datetime import datetime, timedelta, timezone

sys.path.insert(0, "/home/hatch/workspace/custom-connectors/custom.coingecko/bin")
from coingecko import get_json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")


def fnum(v):
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def norm_cg(pool):
    a = pool.get("attributes", {})
    rel = pool.get("relationships", {})
    vol = a.get("volume_usd") or {}
    base = (rel.get("base_token", {}) or {}).get("data") or {}
    return {
        "pool_address": a.get("address"),
        "name": a.get("name"),
        "dex_id": (rel.get("dex", {}).get("data") or {}).get("id"),
        "base_token_address": base.get("id"),
        "created_at": a.get("pool_created_at"),
        "reserve_usd": fnum(a.get("reserve_in_usd")),
        "volume_24h_usd": fnum(vol.get("h24")),
        "fdv_usd": fnum(a.get("fdv_usd")),
        "source": "coingecko-megafilter-pro",
    }


def is_alive(p):
    return (p["reserve_usd"] or 0) >= 100 and (p["volume_24h_usd"] or 0) > 0


def summarize(pools):
    dex = Counter(p["dex_id"] for p in pools)
    reserves = sorted(p["reserve_usd"] for p in pools if p["reserve_usd"] is not None)
    med = reserves[len(reserves) // 2] if reserves else None
    return {
        "n_pools": len(pools),
        "dex_distribution": dict(dex),
        "median_reserve_usd": med,
        "reserve_lt_100_usd": sum(1 for p in pools if (p["reserve_usd"] or 0) < 100),
        "volume_24h_zero": sum(1 for p in pools if not (p["volume_24h_usd"] or 0)),
    }


def fetch_cohort(date_str, key):
    """24 hour slices via megafilter. Returns (pools, errors, raw_pages)."""
    day = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    pools, seen, errors, raw_pages = [], set(), [], []
    for h in range(24):
        s = day + timedelta(hours=h)
        e = s + timedelta(hours=1)
        hmin = int((now - e).total_seconds() // 3600)
        hmax = int(math.ceil((now - s).total_seconds() / 3600))
        path = ("/onchain/pools/megafilter?networks=solana&page=1"
                f"&pool_created_hour_min={hmin}&pool_created_hour_max={hmax}"
                "&sort=pool_created_at_desc")
        status, d = get_json(path)
        raw_pages.append({"hour": h, "status": status,
                          "n_data": len(d.get("data", [])) if isinstance(d, dict) else 0})
        if status != 200 or not isinstance(d, dict):
            errors.append(f"hour {h:02d}: HTTP {status}")
            time.sleep(2.0)
            continue
        for q in d.get("data", []):
            p = norm_cg(q)
            if not p["pool_address"] or p["pool_address"] in seen:
                continue
            if not (p["created_at"] or "").startswith(date_str):
                continue
            seen.add(p["pool_address"])
            pools.append(p)
        time.sleep(2.0)
    with open(os.path.join(DATA, f"pro_megafilter_{key}_raw.json"), "w") as f:
        json.dump(raw_pages, f, indent=2)
    return pools, errors


def cohort_block(pools, date_str, day_n, errors):
    alive = [p for p in pools if is_alive(p)]
    per_dex = {}
    for p in pools:
        d = per_dex.setdefault(p["dex_id"], {"n_pools": 0, "alive": 0})
        d["n_pools"] += 1
        if is_alive(p):
            d["alive"] += 1
    for d in per_dex.values():
        d["survival_pct"] = round(100.0 * d["alive"] / d["n_pools"], 2) if d["n_pools"] else None
    rate = round(100.0 * len(alive) / len(pools), 2) if pools else None
    return {
        "definition": (f"Solana pools created {date_str} (UTC), sampled 1 page/hour "
                       f"via megafilter (sort=pool_created_at_desc, no checks filter); "
                       f"ALIVE at day {day_n} = reserve_in_usd >= $100 AND volume_24h > $0."),
        "n_pools": len(pools),
        "n_alive": len(alive),
        f"survival_day{day_n}_pct": rate,
        "dex_distribution": dict(Counter(p["dex_id"] for p in pools)),
        "per_dex": per_dex,
        "fetch_errors": errors,
    }


def enrich_sample(pools, key, n=10):
    """Verify megafilter values against detail endpoints on a sample."""
    out = []
    for p in pools[:n]:
        addr = p["pool_address"]
        row = {"pool_address": addr, "dex_id": p["dex_id"],
               "megafilter_reserve_usd": p["reserve_usd"],
               "megafilter_volume_24h_usd": p["volume_24h_usd"]}
        s, d = get_json(f"/onchain/networks/solana/pools/{addr}")
        row["detail_status"] = s
        if s == 200 and isinstance(d, dict):
            a = (d.get("data") or {}).get("attributes", {})
            vol = a.get("volume_usd") or {}
            row["detail_reserve_usd"] = fnum(a.get("reserve_in_usd"))
            row["detail_volume_24h_usd"] = fnum(vol.get("h24"))
        time.sleep(1.0)
        if p.get("base_token_address"):
            # base_token_address comes as "solana_<mint>"; the endpoint wants
            # the raw mint address (the prefixed id 404s — verified 11 Dec).
            token_addr = p["base_token_address"].split("_", 1)[-1]
            s, d = get_json(f"/onchain/networks/solana/tokens/{token_addr}/info")
            row["token_info_status"] = s
            if s == 200 and isinstance(d, dict):
                a = (d.get("data") or {}).get("attributes", {})
                row["token_name"] = a.get("name")
                row["gt_score"] = a.get("gt_score")
            time.sleep(1.0)
        s, d = get_json(f"/onchain/networks/solana/pools/{addr}/ohlcv/day?aggregate=1&limit=7")
        row["ohlcv_status"] = s
        if s == 200 and isinstance(d, dict):
            row["ohlcv_days"] = len(d.get("data", {}).get("attributes", {}).get("ohlcv_list", []))
        time.sleep(1.0)
        out.append(row)
    with open(os.path.join(DATA, f"pro_enrich_{key}.json"), "w") as f:
        json.dump(out, f, indent=2)
    return out


def main():
    s, d = get_json("/ping")
    print(f"ping: HTTP {s}")
    if s != 200:
        print("PRO ABORT: ping failed, survival.json untouched.")
        return 1

    prev = {}
    surv_path = os.path.join(DATA, "survival.json")
    if os.path.exists(surv_path):
        with open(surv_path) as f:
            prev = json.load(f)

    cohorts = dict(prev.get("cohorts", {}))
    ok = True
    for key, date_str, day_n, fname in (
        ("day7_2026-12-04", "2026-12-04", 7, "pro_cohort_day7.json"),
        ("day30_2026-11-11", "2026-11-11", 30, "pro_cohort_day30.json"),
    ):
        print(f"cohort {key} ...")
        pools, errors = fetch_cohort(date_str, key)
        with open(os.path.join(DATA, fname), "w") as f:
            json.dump(pools, f, indent=2)
        block = cohort_block(pools, date_str, day_n, errors)
        cohorts[key] = block
        print(f"  n={block['n_pools']} alive={block['n_alive']} "
              f"survival={block[f'survival_day{day_n}_pct']}% errors={len(errors)}")
        if not pools or errors:
            ok = False
        sample = enrich_sample(pools, key)
        ok_detail = sum(1 for r in sample if r.get("detail_status") == 200)
        ok_info = sum(1 for r in sample if r.get("token_info_status") == 200)
        ok_ohlcv = sum(1 for r in sample if r.get("ohlcv_status") == 200)
        print(f"  enrich sample n={len(sample)} detail200={ok_detail} "
              f"token_info200={ok_info} ohlcv200={ok_ohlcv}")

    out = {
        "study": "Launchpad Survival Study — Solana",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "data_quality": "full" if ok else "partial",
        "data_quality_note": ("PRO cohorts fetched with CoinGecko Analyst key via "
            "the custom.coingecko connector (surrogate auth, no raw key in any "
            "file); megafilter pool_created_hour_min/max windows, 1 page/hour "
            "stratified sample, max 480 pools/cohort; no checks filter. "
            "Birth cohort 2026-12-11 remains the Fase 1 sample (40 pools)."),
        "cohorts": cohorts,
        "pools": prev.get("pools", []),
    }
    with open(surv_path, "w") as f:
        json.dump(out, f, indent=2)
    print(f"PRO DONE -> data/survival.json (data_quality={out['data_quality']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
