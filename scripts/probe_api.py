#!/usr/bin/env python3
"""Fase 1 probe: validasi endpoint CoinGecko API PUBLIK (tanpa key) untuk
Launchpad Survival Study. Menulis raw response ke data/probe_raw/ dan
mencetak ringkasan saja ke stdout. Rate-limit dijaga: jeda 2 dtk/call.
Base publik: https://api.coingecko.com/api/v3  (free tier, tanpa key).
"""
import json, os, time, urllib.request, urllib.error

BASE = "https://api.coingecko.com/api/v3"
RAW = os.path.join(os.path.dirname(__file__), "..", "data", "probe_raw")
os.makedirs(RAW, exist_ok=True)

def get(path, name, delay=2.0):
    url = BASE + path
    req = urllib.request.Request(url, headers={"User-Agent": "longtail-analytics-probe/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read().decode("utf-8", "replace")
            status = r.status
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        status = e.code
    except Exception as e:  # network error
        print(f"[{name}] ERROR {type(e).__name__}: {e}")
        return None, None
    with open(os.path.join(RAW, name + ".json"), "w") as f:
        f.write(body)
    try:
        data = json.loads(body)
    except json.JSONDecodeError:
        data = None
    print(f"[{name}] HTTP {status} bytes={len(body)}")
    time.sleep(delay)
    return status, data

def main():
    get("/ping", "01_ping")
    s, d = get("/onchain/networks/solana/new_pools?page=1", "02_new_pools_p1")
    pools = []
    if isinstance(d, dict) and isinstance(d.get("data"), list):
        pools = d["data"]
        print(f"  new_pools p1: {len(pools)} pools")
        for p in pools[:3]:
            a = p.get("attributes", {})
            print(f"    - {p.get('id')} dex={a.get('dex_id')} created={a.get('pool_created_at')} "
                  f"reserve_usd={a.get('reserve_in_usd')} vol24={a.get('volume_usd', {}).get('h24') if isinstance(a.get('volume_usd'), dict) else a.get('volume_usd')} "
                  f"name={a.get('name')}")
    s, d = get("/onchain/networks/solana/new_pools?page=2", "03_new_pools_p2")
    if isinstance(d, dict) and isinstance(d.get("data"), list) and d["data"]:
        a0 = d["data"][0].get("attributes", {})
        aN = d["data"][-1].get("attributes", {})
        print(f"  new_pools p2: {len(d['data'])} pools, first created={a0.get('pool_created_at')} last created={aN.get('pool_created_at')}")
    s, d = get("/onchain/networks/solana/trending_pools", "04_trending_pools")
    if isinstance(d, dict) and isinstance(d.get("data"), list):
        print(f"  trending_pools: {len(d['data'])} pools")
    s, d = get("/onchain/networks/solana/tokens/So11111111111111111111111111111111111111112/info",
               "05_wsol_info")
    if isinstance(d, dict) and isinstance(d.get("data"), dict):
        a = d["data"].get("attributes", {})
        print(f"  wsol info: name={a.get('name')} symbol={a.get('symbol')} gt_score={a.get('gt_score')} "
              f"mint_auth={a.get('mint_authority')} freeze_auth={a.get('freeze_authority')} holders={a.get('holders_count')}")
    s, d = get("/onchain/networks/solana/tokens/So11111111111111111111111111111111111111112?include=top_pools",
               "06_wsol_top_pools")
    if isinstance(d, dict) and isinstance(d.get("included"), list):
        print(f"  wsol top_pools included: {len(d['included'])}")
    s, d = get("/simple/price?ids=solana&vs_currencies=usd", "07_simple_price")
    if isinstance(d, dict):
        print(f"  simple_price: {d}")
    # Gated endpoints (diharapkan 401/403 tanpa key) — bukti apa yang butuh Analyst key.
    get("/onchain/pools/megafilter?networks=solana&checks=good_gt_score&page=1", "08_megafilter_no_key")
    get("/onchain/networks/solana/tokens/So11111111111111111111111111111111111111112/top_holders",
        "09_top_holders_no_key")
    # Detail pool + OHLCV untuk 1 pool nyata dari new_pools p1.
    if pools:
        pid = pools[0].get("id", "")
        pool_addr = pid.split("_")[-1] if "_" in pid else pid
        s, d = get(f"/onchain/networks/solana/pools/{pool_addr}", "10_pool_detail")
        if isinstance(d, dict) and isinstance(d.get("data"), dict):
            a = d["data"].get("attributes", {})
            print(f"  pool detail {pool_addr}: name={a.get('name')} dex={a.get('dex_id')} "
                  f"reserve_usd={a.get('reserve_in_usd')} created={a.get('pool_created_at')} "
                  f"fdv={a.get('fdv_usd')} vol24={a.get('volume_usd', {}).get('h24') if isinstance(a.get('volume_usd'), dict) else None}")
        s, d = get(f"/onchain/networks/solana/pools/{pool_addr}/ohlcv/day?aggregate=1&limit=7",
                   "11_pool_ohlcv_day7")
        if isinstance(d, dict) and isinstance(d.get("data"), dict):
            rows = d["data"].get("attributes", {}).get("ohlcv_list", [])
            print(f"  ohlcv day x7: {len(rows)} candles, first={rows[0] if rows else None}")
    print("DONE. Raw responses di data/probe_raw/")

if __name__ == "__main__":
    main()
