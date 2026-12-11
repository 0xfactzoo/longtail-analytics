# Submit — Long Tail Analytics, Data & Media (Superteam × CoinGecko)

**Track:** Long Tail — Analytics, Data & Media with CoinGecko Data
**Listing:** https://superteam.fun/earn/listing/long-tail-analytics-data-and-media-with-coingecko-data/
**Submit closes:** 15 Dec 2026 23:59 UTC (= 16 Dec 2026 06:59 WIB). Results: 22 Dec 2026.
**Prizes (cash):** 1st $3,000 / 2nd $2,000 / 3rd $1,250 (+ Lite plan 1 yr for top 3; 4th/5th Analyst plan, not cash).

## URLs (ready for the submit form)

- **Repo (public):** https://github.com/0xfactzoo/longtail-analytics
- **Live dashboard (GitHub Pages):** https://0xfactzoo.github.io/longtail-analytics/public/
- **README:** https://github.com/0xfactzoo/longtail-analytics#readme
- **Anomaly analysis:** https://github.com/0xfactzoo/longtail-analytics/blob/master/docs/anomaly-analysis.md
- **Demo video (45 s, mp4):** https://github.com/0xfactzoo/longtail-analytics/blob/master/docs/demo-video/demo.mp4
- **Demo video (webm):** https://github.com/0xfactzoo/longtail-analytics/blob/master/docs/demo-video/demo.webm
- **Cohort data (JSON):** https://raw.githubusercontent.com/0xfactzoo/longtail-analytics/master/data/survival.json
- **Screenshots:** https://github.com/0xfactzoo/longtail-analytics/tree/master/docs/screenshots

## Key numbers (verified from data/survival.json, data_quality=full)

| Cohort (born) | Pools | Alive | Survival |
|---|---|---|---|
| Day-7 (2026-12-04) | 460 | 9 | **1.96%** |
| Day-30 (2026-11-11) | 417 | 76 | **18.23%** |

ALIVE = reserve_in_usd ≥ $100 AND 24h volume > $0 at that age.
Headline: 4 Dec was a launch flood — 98% of pools dead within a week; 11 Nov was quiet and 18% were still traded on day 30. Anomaly (day-30 > day-7) is real and reproduced in two independent runs; causes: volume leg of the ALIVE definition, 30–60x launch-rate collapse between 11 Nov and 4 Dec, and the SOL crash ($83 → $58) in between. Full reasoning: docs/anomaly-analysis.md.

## Security (verified before publish, 11 Dec 2026)

- No raw API key anywhere in the repo: grep clean for `CG-` / `gho_` / `sk-` / `COINGECKO_API_KEY` values / `load_dotenv`. The only key mentions are the variable *name* in comments/docs.
- No `.env` file in the repo (deleted permanently 11 Dec 13:53 WIB; `.env` was never in git history). `.gitignore` ignores `.env`, `__pycache__/`, `*.pyc`, `node_modules/`.
- PRO cohorts were fetched via the stored CoinGecko connector (Secure Vault surrogate) — `scripts/fetch_survival_pro.py`. The old raw-key PRO mode in `fetch_survival.py` was removed; that script is now sample-only and refuses a bare run.
- The 32+ char strings in data files are Solana token mint addresses / on-chain amounts, not credentials.

## Checklist — what is still missing for the Superteam submit

- [x] Repo public, README renders, dashboard live on Pages
- [x] Demo video (mp4 + webm) in repo, playable/downloadable
- [x] Cohort data full + anomaly analysis written
- [x] No key / no .env in repo (verified)
- [ ] Submit the form on the Superteam listing (browser step — NOT done here)
- [x] Pages dashboard confirmed live: status `built`, dashboard 200, cohort table present, app.js 200, data/survival.json 200 via Pages (verified 11 Dec ~14:29 WIB; first build briefly `errored`, second build `built`)
