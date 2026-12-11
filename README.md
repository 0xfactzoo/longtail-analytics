# Launchpad Survival Study — Solana

**Track:** Superteam × CoinGecko Long Tail hackathon — Analytics, Data & Media.
**Question:** which Solana launchpads actually keep their pools alive?
**Answer:** it depends on which day you were born into. Pools born **4 Dec 2026**
had a **1.96%** survival rate at day 7; pools born **11 Nov 2026** had an
**18.23%** survival rate at day 30 — because 4 Dec was a 30–60× launch flood
and 11 Nov was quiet. Survival isn't about age; it's about the birth day and
whether anyone ever traded the pool at all. Full reasoning:
[`docs/anomaly-analysis.md`](docs/anomaly-analysis.md).

- Submit closes: **15 Dec 2026 23:59 UTC** (= 16 Dec 06:59 WIB). Results: 22 Dec 2026.
- Live demo: serve this folder (`python3 -m http.server`) and open `public/index.html`.
- Demo video (45 s, silent screencast): [`docs/demo-video/demo.mp4`](docs/demo-video/demo.mp4) — storyboard in [`docs/demo-video/STORYBOARD.md`](docs/demo-video/STORYBOARD.md).

## Results

| Cohort (born → measured) | Pools | Alive | Survival | 95% CI (Wilson) |
|---|---|---|---|---|
| Born 2026-12-04 → day 7 | 460 | 9 | **1.96%** | 1.03–3.68% |
| Born 2026-11-11 → day 30 | 417 | 76 | **18.23%** | 14.82–22.22% |

ALIVE = `reserve_in_usd >= $100` AND 24h volume > $0. The gap is the **volume**
leg: only 9/460 (2.0%) of the Dec-4 cohort traded at all in the 24h before
measurement, vs 110/417 (26.4%) of the Nov-11 cohort. The reserve leg actually
favours Dec 4 (72% vs 60% pass $100) — median reserve is ~$1,301 in *both*
cohorts, which is pump.fun bonding-curve accounting, not withdrawable liquidity.
Within pump-fun alone: 1.11% vs 18.24%. Two independent fetches (different auth
paths, minutes apart) reproduced the headline within 0.4pp (run 1: 2.17% /
17.86%, archived in `data/survival_run1_env.json`).

## Screenshots

![Dashboard top — headline and cohort table](docs/screenshots/01-dashboard-top.png)

![Dashboard full page](docs/screenshots/02-dashboard-full.png)

![Dashboard filtered to pump-fun](docs/screenshots/03-dashboard-pumpfun-filter.png)

## Setup (judge run)

No key, no install, no build step — the committed data is the full PRO dataset:

```bash
python3 -m http.server 8000         # open http://localhost:8000/public/index.html
```

Optional — rebuild the sample-only dataset (40 birth-cohort pools, no key):

```bash
python3 scripts/fetch_survival.py --fallback --force   # refuses without --force when PRO data is present
python3 scripts/recap.py            # writes docs/recap-YYYY-MM-DD.md from cached data
```

Optional — refetch the full PRO cohorts (author's setup only; the committed
`data/survival.json` + per-pool files already contain everything, so this is
not needed to verify any number):

```bash
python3 scripts/fetch_survival_pro.py   # CoinGecko Pro API via the stored connector (surrogate auth, no raw key)
```

**Keys:** there is no `.env` file in this repo and no key is stored in any file,
log, or script — the Analyst key lives only in the author's Secure Vault and
reaches the API as a surrogate. Do not create a `.env` with a real key;
`.env.example` documents this. A leaked key disqualifies the entry.

**From-scratch test** (11 Dec 2026, in a scratch copy; real PRO data untouched):
bare `fetch_survival.py` → REFUSED (exit 1); `--fallback` → REFUSED by the
full-data guard (exit 1); `--fallback --force` → sample-only rebuild, 40 pools,
exit 0; `recap.py` → writes `docs/recap-2026-12-11.md`, exit 0; `index.html` /
`app.js` / `survival.json` all HTTP 200. Full log: [`docs/readme-test.log`](docs/readme-test.log).

## How CoinGecko API is used

CoinGecko API data is the core of the product:

| Use | Endpoint | Plan needed |
|---|---|---|
| New-pool birth cohorts (creation date, reserve, volume, DEX) | `GET /onchain/networks/{network}/new_pools` | keyless (unreliable — see below) |
| Pool screening by creation-date window | `GET /onchain/pools/megafilter` | **Analyst+** |
| Pool detail (current reserve, FDV, volume) | `GET /onchain/networks/{network}/pools/{address}` | key (Demo/Analyst) |
| Token safety (mint/freeze authority, holders, GT score) | `GET /onchain/networks/{network}/tokens/{address}/info` | key (Demo/Analyst) |
| Pool price/volume history | `GET /onchain/networks/{network}/pools/{address}/ohlcv/{timeframe}` | key (Demo/Analyst) |
| SOL price context | `GET /simple/price`, `GET /coins/{id}/market_chart` | keyless, reliable |

**Verified 11 Dec 2026 (probe scripts in `scripts/`, raw responses in
`data/probe_raw/`):** keyless `/ping`, `/simple/price`, `/coins/markets`,
`/coins/solana/market_chart` return 200 reliably. Keyless onchain calls
(`new_pools`, `trending_pools`) returned 200 only for the first burst, then 401
*"Requests without API key are not allowed for this endpoint"* on repeat — so
keyless onchain data cannot be the backbone. `megafilter`, `top_holders`, pool
detail and OHLCV are 401 without a key. GeckoTerminal
(`api.geckoterminal.com`, no key) returns 200 reliably for `new_pools` and is
used only as a fallback for the birth snapshot; its pagination only reaches
~5 minutes back, so it cannot pull day-7/day-30 cohorts either.

**PRO cohorts (11 Dec 2026, `data_quality=full`):** fetched via megafilter with
the Analyst key through the stored connector. Enrichment check (10 pools per
cohort): pool detail, token info, and OHLCV all HTTP 200 10/10, and detail
reserve matched megafilter exactly 10/10. SOL context: 11 Nov $83.27 → 4 Dec
$68.79 → 5 Dec $57.54 → 11 Dec $57.80 (`market_chart`, 35d daily).

## How Solana is used

- All studied pools are on the **Solana** network (`networks=solana`).
- Launchpad attribution is the pool's DEX id on Solana
  (`pump-fun`, `pumpswap`, `meteora-damm-v2`, `raydium`, `orca`, …).
- Survival is measured on onchain Solana pool data: `reserve_in_usd`
  (liquidity) and 24h volume at pool age 7 and 30 days.
- The birth cohort (11 Dec 2026, 06:12–06:15 UTC, 40 real pools)
  is 37× `pump-fun`, 2× `pumpswap`, 1× `meteora-damm-v2` — new Solana
  pools are overwhelmingly Pump.fun at birth.

## Methodology (survivorship-bias-free)

1. Sample pools by creation date, not by current listings — dead pools are
   included, so the rate is not inflated by only looking at survivors.
2. A pool is ALIVE at day N if `reserve_in_usd >= $100` AND 24h volume > $0.
3. Report survival % per launchpad (DEX id) for the day-7 and day-30 cohorts.
4. Each birth day is sampled as 24 hour slices via megafilter
   (`pool_created_hour_min/max` windows, 1 page of 20 pools each,
   `sort=pool_created_at_desc`, no checks filter — `checks=good_gt_score`
   would select only already-"good" pools and destroy the design).
   Known limitation, disclosed: on flood days this samples only the tail
   minutes of each hour (~3% of the day's minutes on 4 Dec), and hour 00 is
   unsampled. See [`docs/anomaly-analysis.md`](docs/anomaly-analysis.md) §3–§4.
5. DEX id is current (11 Dec), not at birth — a Nov-11 pump-fun pool that
   graduated counts as pumpswap today.
6. All scores and survival labels are computed by us, not CoinGecko fields.

## Attribution

Data: CoinGecko API. GeckoTerminal data is used only as a fallback for
the birth snapshot. Scores are ours, not CoinGecko's.
