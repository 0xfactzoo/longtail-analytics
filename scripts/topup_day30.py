#!/usr/bin/env python3
"""Top-up Fase 2 PRO: fetch ONLY the 8 failed day-30 hour slices (15-22 UTC,
2026-11-11) from the main run and merge into the existing cohort files.
One bounded pass; each call keeps the max-2-retry rule from fetch_survival.py.
Egress tunnel 403s in the main run were VM-side, not CoinGecko 401/429.
"""
import json, math, os, sys, time
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_survival import DATA, pro_get, norm_cg, cohort_block  # noqa: E402

DATE_STR = "2026-11-11"
DAY_N = 30
HOURS = [15, 16, 17, 18, 19, 20, 21, 22]
LOG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "docs", "pro_topup_day30.log")


def log(msg):
    print(msg)
    with open(LOG, "a") as f:
        f.write(msg + "\n")


def main():
    log(f"TOPUP day30 {DATE_STR} hours {HOURS} — {datetime.now(timezone.utc).isoformat()}")
    s, d = pro_get("/ping")
    log(f"ping: HTTP {s}")
    if s != 200:
        log("TOPUP ABORT: ping failed.")
        return
    day = datetime.strptime(DATE_STR, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    existing_path = os.path.join(DATA, "pro_cohort_day30.json")
    pools = json.load(open(existing_path)) if os.path.exists(existing_path) else []
    seen = {p["pool_address"] for p in pools}
    log(f"existing pools: {len(pools)}")
    errors = []
    for h in HOURS:
        st = day + timedelta(hours=h)
        en = st + timedelta(hours=1)
        hmin = int((now - en).total_seconds() // 3600)
        hmax = int(math.ceil((now - st).total_seconds() / 3600))
        path = ("/onchain/pools/megafilter?networks=solana&page=1"
                f"&pool_created_hour_min={hmin}&pool_created_hour_max={hmax}"
                "&sort=pool_created_at_desc")
        status, dd = pro_get(path)
        if status != 200 or not isinstance(dd, dict):
            errors.append(f"hour {h:02d}: HTTP {status}")
            log(f"  hour {h:02d}: FAILED HTTP {status}")
            continue
        added = 0
        for q in dd.get("data", []):
            p = norm_cg(q)
            if not p["pool_address"] or p["pool_address"] in seen:
                continue
            if not (p["created_at"] or "").startswith(DATE_STR):
                continue
            seen.add(p["pool_address"])
            pools.append(p)
            added += 1
        log(f"  hour {h:02d}: +{added} pools (raw page {len(dd.get('data', []))})")
        time.sleep(2.0)
    with open(existing_path, "w") as f:
        json.dump(pools, f, indent=2)
    block = cohort_block(pools, DATE_STR, DAY_N, errors)
    surv_path = os.path.join(DATA, "survival.json")
    out = json.load(open(surv_path))
    out["cohorts"]["day30_2026-11-11"] = block
    out["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if not errors:
        out["data_quality"] = "full"
    with open(surv_path, "w") as f:
        json.dump(out, f, indent=2)
    log(f"RESULT day30: n={block['n_pools']} alive={block['n_alive']} "
        f"survival={block['survival_day30_pct']}% errors={errors}")
    log(f"data_quality now: {out['data_quality']}")


if __name__ == "__main__":
    main()
