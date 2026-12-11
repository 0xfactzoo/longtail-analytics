#!/usr/bin/env python3
"""Probe 2: petakan persis mana endpoint keyless yang 200 vs 401.
Fokus: apakah page>1 yang diblokir, atau endpointnya? + struktur relationships.
"""
import json, os, time, urllib.request, urllib.error

BASE = "https://api.coingecko.com/api/v3"
RAW = os.path.join(os.path.dirname(__file__), "..", "data", "probe_raw")
os.makedirs(RAW, exist_ok=True)

def get(path, name, delay=3.0):
    req = urllib.request.Request(BASE + path, headers={"User-Agent": "longtail-analytics-probe/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body, status = r.read().decode("utf-8", "replace"), r.status
    except urllib.error.HTTPError as e:
        body, status = e.read().decode("utf-8", "replace"), e.code
    except Exception as e:
        print(f"[{name}] ERROR {e}"); return None, None
    with open(os.path.join(RAW, name + ".json"), "w") as f:
        f.write(body)
    try:
        data = json.loads(body)
    except json.JSONDecodeError:
        data = None
    n = len(data["data"]) if isinstance(data, dict) and isinstance(data.get("data"), list) else "-"
    print(f"[{name}] HTTP {status} items={n} bytes={len(body)}")
    time.sleep(delay)
    return status, data

def main():
    get("/onchain/networks/solana/new_pools", "12_new_pools_nopage")
    get("/onchain/networks/solana/new_pools?page=1", "13_new_pools_p1_repeat")
    get("/onchain/networks/solana/trending_pools?page=2", "14_trending_p2")
    get("/onchain/networks/solana/pools?page=1", "15_pools_list_p1")
    get("/onchain/networks", "16_networks_list")
    get("/coins/markets?vs_currency=usd&ids=solana&per_page=1", "17_coins_markets")
    get("/coins/solana/market_chart?vs_currency=usd&days=7", "18_sol_market_chart")
    # Struktur relationships dari new_pools p1 (file lama, tanpa call baru)
    d = json.load(open(os.path.join(RAW, "02_new_pools_p1.json")))
    p = d["data"][0]
    print("pool[0] top-level keys:", sorted(p.keys()))
    print("relationships:", json.dumps(p.get("relationships"), indent=1)[:900])
    print("attributes keys:", sorted(p.get("attributes", {}).keys()))
    # Sebaran dex + umur pool di 20 pool p1
    from collections import Counter
    dexes = Counter()
    created = []
    for q in d["data"]:
        rel = q.get("relationships", {})
        dex = rel.get("dex", {}).get("data", {}).get("id")
        dexes[dex] += 1
        created.append(q["attributes"].get("pool_created_at"))
    print("dex distribution p1:", dict(dexes))
    print("created range p1:", min(created), "->", max(created))
    print("DONE")

if __name__ == "__main__":
    main()
