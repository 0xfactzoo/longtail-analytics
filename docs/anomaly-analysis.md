# Anomaly analysis — why day-30 survival (18.2%) exceeds day-7 survival (2.0%)

**Date:** 11 Dec 2026. **Author:** Long Tail Analytics worker (analysis written by the
human-supervised author; AI assisted drafting only — see §7).
**Data:** `data/survival.json` (run 2, canonical), `data/pro_cohort_day7.json`,
`data/pro_cohort_day30.json`, `data/survival_run1_env.json` (run 1, archived),
verification re-fetch log `docs/anomaly_verify_run.log`.

## 0. Verdict in one paragraph

The anomaly is **real, reproduced, and not a coding error** — but the naive reading
of it ("pools survive better at day 30 than at day 7") is **wrong**. The two rates
come from **different birth cohorts** (born 4 Dec vs born 11 Nov 2026), so no
monotonicity law is violated: a quiet birth day can have a higher survival rate than
a spam-flood birth day at any age. The gap is driven almost entirely by the **volume
leg** of the ALIVE definition, and it tracks a **30–60× collapse in the launch rate**
between 11 Nov and 4 Dec plus a **SOL crash ($83 → $58)** in between. The honest
headline is not "survival improves with age" but **"4 Dec was a launch flood and
98% of its pools were dead in a week; 11 Nov was quiet and 18% still traded at day
30."** That is the narrative this project defends (§6). The numbers below are
recomputable from the files in this repo.

## 1. The two runs agree — this is not a one-run fluke

Two independent megafilter runs, minutes apart, same design (24 hour slices,
1 page/hour, `sort=pool_created_at_desc`, no `checks` filter):

| Cohort | Run 1 (.env key, 06:33–06:40 UTC) | Run 2 (surrogate connector, 06:41–06:44 UTC) | Published |
|---|---|---|---|
| Day-7 (born 2026-12-04) | 10/460 = 2.17% | 9/460 = 1.96% | **1.96%** (run 2) |
| Day-30 (born 2026-11-11) | 75/420 = 17.86% | 76/417 = 18.23% | **18.23%** (run 2) |

Run 2 is published because its per-pool files are the ones in the repo, so every
number is recomputable; run 1 is archived in `data/survival_run1_env.json`. The
headline gap differs by ≤0.4pp between runs. Per-DEX small-n cells do differ
between runs (e.g. day-7 pumpswap alive 3 vs 2) — small-n per-DEX claims are
therefore reported with n shown and not over-interpreted.

Wilson 95% intervals (run 2): day-7 **1.03–3.68%**, day-30 **14.82–22.22%**.
They do not overlap. The gap is not sampling noise. (Difference of proportions:
z ≈ 8, p ≪ 0.001.)

Provenance note, updated: the surrogate run (run 2) was interrupted after writing
the day-30 cohort file — its day-30 enrichment and final `survival.json` write
never happened in that process. The enrichment was then completed in a fixed
rerun (see §4): both `pro_enrich_day7_2026-12-04.json` (06:48 UTC) and
`pro_enrich_day30_2026-11-11.json` (06:49 UTC) exist with 10/10 on all three
endpoints. `data/survival.json` (generated 06:49:17Z) is the merged canonical
file built from the run-2 cohort files with the same `cohort_block()` code, and
run-1 numbers were archived untouched.

## 2. Decomposition: the gap is the volume leg, not the reserve leg

ALIVE = `reserve_in_usd >= $100` **AND** `volume_24h_usd > $0`, both read on
11 Dec 2026 (the fetch day). Decomposing the two legs (run 2):

| Leg (run 2) | Day-7 (n=460) | Day-30 (n=417) |
|---|---|---|
| Reserve ≥ $100 | 333 (72.4%) | 250 (60.0%) |
| Volume 24h > $0 | 9 (2.0%) | 110 (26.4%) |
| Both (ALIVE) | 9 (1.96%) | 76 (18.23%) |
| Volume > $0 but reserve < $100 | 0 | 34 |

The reserve leg actually **favours day 7** (72% vs 60%). The entire gap is the
volume leg: 2.0% vs 26.4% of pools traded at all in the 24h before the fetch.
Two consequences:

1. **Reserve is nearly uninformative for pump.fun pools.** Median reserve is
   almost identical in both cohorts — **$1,301.33 (day-7) vs $1,301.64 (day-30)**
   — with 110/460 day-7 pools sitting in the $1,200–$1,400 band. That is the
   bonding-curve accounting value, not withdrawable liquidity: a dead pump.fun
   pool still reports ~$1,300 of "reserve". Any survival study that used reserve
   alone would call 72% of the day-7 cohort alive. Volume is the only leg that
   discriminates, and the dashboard says so.
2. **Volume is measured on the same day for both cohorts** (10–11 Dec). So the
   comparison is really: "of pools born 4 Dec, 2% traded on 10–11 Dec; of pools
   born 11 Nov, 26% traded on 10–11 Dec." That is a statement about **which birth
   days produced pools that still trade**, not about a lifecycle curve. A lifecycle
   claim would need the *same* cohort measured at day 7 and day 30 — we do not
   have that, and we do not claim it.

## 3. Hypothesis tests (all from the raw data, not assumptions)

### H1 — DEX-mix composition: REJECTED as the main cause

Day-7 is 80% pump-fun (370/460 in run 1; 360/460 in run 2); day-30 is 35%
pump-fun / 49% pumpswap. But the gap persists **within the same DEX**:

| DEX (run 2) | Day-7 alive | Day-30 alive |
|---|---|---|
| pump-fun | 4/360 = 1.11% | 27/148 = 18.24% |
| pumpswap | 2/34 = 5.88% | 28/199 = 14.07% |

Composition explains at most a small part. Note also a measurement caveat: DEX id
is **current** (11 Dec), not at birth — a pool born as pump-fun on 11 Nov that
graduated is counted as pumpswap today. Graduation selects winners by
construction, so the day-30 pumpswap share (49% vs 7% at day 7) is partly a
**graduation artifact**, not a birth-mix fact. It does not explain the
within-pump-fun gap (1.1% vs 18.2%).

### H2 — Launch-rate regime change: SUPPORTED (strongest mechanism)

Minute-of-hour distribution of `pool_created_at` in the raw cohort files:

- **Day-7: all 460 pools were created in minutes :35–:41 of their hour, 384 of
  them in minutes :39–:40.** Every hour contributed exactly 20 pools.
- **Day-30: pools span all 60 minutes of the hour**, 9–23 pools per hour.

Why: each "hour slice" is a 2-hour megafilter window (see §4) and page 1 takes
the **latest 20 pools** in that window. On 4 Dec the latest 20 spanned ~1–2
minutes; on 11 Nov they spanned ~1 hour. Verification re-fetch (11 Dec
06:47–06:48 UTC, `docs/anomaly_verify_run.log`) confirms it live:

| Re-fetch (hour 12, both pages) | Pools | Alive | Created minutes |
|---|---|---|---|
| 2026-12-04, pages 1+2 | 40 | 0 | **all in :46–:47** (≥20 pools/minute) |
| 2026-11-11, pages 1+2 | 40 | 6 (15%) | spread 00–57 |

So the launch rate in the sampled minutes was **≥20 pools/minute on 4 Dec vs
~0.3 pools/minute on 11 Nov — a 30–60× difference**. Corroboration: the Fase 1
birth snapshot (11 Dec 06:12–06:15 UTC) caught **40 pools in 3 minutes
(~13/min)** — December's regime is a flood, November 11 was quiet. The Dec-4
cohort is therefore dominated by flood launches (copycat/bot spam that never
trades again); the Nov-11 cohort is a normal day's launches. A flood dilutes the
survival rate mechanically: the denominator is full of stillborn pools.

What we **cannot** verify from this data: *why* the launch rate exploded (bot
wave, launchpad incentive, viral meta, or a timestamp artifact). The rate gap is
measured; its cause is **unknown** and is stated as unknown in the dashboard.

### H3 — Market regime: SUPPORTED as context, not as the mechanism

SOL (CoinGecko `market_chart`, 35d daily, fetched 11 Dec via the surrogate
connector): **11 Nov $83.27 → 4 Dec $68.79 → 5 Dec $57.54 → 11 Dec $57.80**
(35d range $56.57–$90.06). The day-7 cohort was born into a crash — SOL fell
16% on its first day of life (4→5 Dec) — while the day-30 cohort spent its first
three weeks at $69–$90. A crash week plausibly kills marginal launches faster.
But both cohorts' volume was measured on the **same** days (10–11 Dec, SOL
~$58–62), so the market cannot explain the volume-leg gap by itself; it is
context for H2, not an alternative to it.

### H4 — Sampling/coverage artifact: PRESENT, quantified, does not reverse the gap

The slice design has three known defects (all apply to both cohorts, but bite
differently because the launch rate differs):

1. **2-hour windows, not 1-hour.** `pool_created_hour_min = floor(age of window
   end)`, `max = ceil(age of window start)` → each slice spans 2 hours and
   overlaps its neighbour by 1 hour; dedupe by address then removes the overlap.
2. **Tail-minute sampling.** Page 1 + `sort=pool_created_at_desc` takes the
   latest 20 pools per window. Effective coverage of the birth day is ~23 × 2
   min ≈ 3% of minutes on 4 Dec, but ~most of the day on 11 Nov (latest 20
   spanned ~1h per window). If launches are bursty *within* the day, the Dec-4
   sample (only minutes :35–:41 of each hour) could misrepresent the day. We
   tested the only alternative sort available — `pool_created_at_asc` returns
   **HTTP 400** (megafilter accepts `desc` only, verified 11 Dec 06:48 UTC) — so
   the head of each window cannot be sampled through this endpoint to check.
3. **Hour-00 hole.** No slice's sampled tail covers 00:35–00:41 of the birth
   day (slice 0 samples hour 01's tail; slice 23's tail falls on the next day
   and is filtered out). Day-30 hour 00 has n=1. Effect on the totals is ≤1/24
   of a day — negligible (excluding hour 00 entirely moves day-30 by <0.1pp).

Net: the sampling is **stratified but thin and tail-biased on flood days**. It
does not manufacture a 16pp gap — the re-fetch of two fresh, independent pages
(Dec-4 h12: 0/40 alive; Nov-11 h12: 6/40 alive) reproduces the gap outside the
original samples — but a future version should sample **multiple pages per slice
and several birth dates** (see §7).

### H5 — Survivorship bias (dead pools dropping out of the index): NO EVIDENCE

If CoinGecko dropped dead pools from megafilter over time, the *older* cohort
would look artificially healthier. The data points the other way: the day-30
sample retains **more** near-dead pools than day-7 (reserve < $1: 134 vs 68;
reserve exactly $0: 4 vs 21 is the one exception, and 34 day-30 pools traded in
the last 24h with reserve < $100 vs 0 at day 7). Dead pools are still in the
index at day 30. No survivorship-bias correction is needed — but the claim rests
on these counts, not on an assumption about the index.

### H6 — Definition gaming (threshold choice): CHECKED

The $100 / volume>0 thresholds are ours, stated in the README. Sensitivity: the
reserve threshold barely matters (median reserve ~$1,300 in both cohorts); the
binding leg is volume>0, which is threshold-free in the sense that any
"traded at all" definition gives the same split (day-7 has only 9 pools with
any volume). Moving the reserve bar to $0 would add 0 pools at day 7 and 34 at
day 30 — it would widen, not close, the gap. The gap is not a threshold artifact.

## 4. Method note — how the sample was actually drawn (for reproducibility)

`scripts/fetch_survival.py` `fetch_cohort()` / `scripts/fetch_survival_pro.py`:
for each hour h of the birth day, `pool_created_hour_min/max` computed from
`now` (fetch time) as above → 2-hour window → `page=1, sort=pool_created_at_desc`
→ client-side filter `pool_created_at startswith <birth date>` → dedupe by pool
address. Max 480 pools/cohort (24 × 20). No `checks` filter (probe showed
`checks=good_gt_score` returns 1 pool/hour — it would select only already-"good"
pools and destroy the design). Enrichment check (run 2, 10 pools/cohort):
pool-detail `reserve_in_usd` and `volume_24h` matched megafilter **exactly 10/10
in both cohorts**, and pool detail / token info / OHLCV all returned HTTP 200
10/10. (An earlier enrich attempt returned token-info 404s because
`base_token_address` carried a `solana_` prefix; stripping the prefix fixed it —
see BUILD.md Fase 2.)

## 5. What the numbers can and cannot support

**Can support:** (a) birth-day cohorts differ enormously in survival (2% vs 18%);
(b) the difference is a volume/activity difference, not a reserve difference;
(c) 4 Dec was a ~30–60× busier launch day than 11 Nov; (d) pump.fun bonding-curve
reserve (~$1,300 median) does not measure real liquidity.

**Cannot support:** (a) any lifecycle claim ("pools get safer with age" — would
need the same cohort at two ages); (b) a per-launchpad ranking with tight
confidence (small-n cells move between runs); (c) the *cause* of the Nov→Dec
launch flood; (d) a full-day census (coverage is ~3% of minutes on flood days).

## 6. Final narrative (defended in dashboard, README, and video)

> **"Solana's 4 Dec launch flood was 30–60× busier than 11 Nov — and 98% of its
> pools were dead within a week. The quieter 11 Nov cohort: 18% were still trading
> at day 30. Survival isn't about age; it's about which day you were born into —
> and whether anyone ever traded you at all."**

Rules applied everywhere the numbers appear:
- Always label cohorts by **birth date + age** ("born 4 Dec, measured at day 7"),
  never "day-7 survival vs day-30 survival" without the dates.
- Never claim survival improves with age.
- Show the volume-leg decomposition next to the headline rate.
- Show the launch-rate evidence (minute clustering) next to the anomaly callout.
- Per-DEX rates are shown with n; cells with n<10 are flagged as unstable.

## 7. Authorship, limits, and what would strengthen this

- The analysis above was written substantively by the author (numbers recomputed
  from the raw cohort files, hypotheses tested against the data, verification
  re-fetch run live); AI assisted drafting and arithmetic only. No content is
  submitted as human work that was not checked against the data.
- API access used the registered `custom.coingecko` surrogate connector
  (`bin/coingecko.py`); no raw key appears in any file, log, or command in this
  repo (verified by grep; `.env` is git-ignored).
- **Not done (future work, stated honestly):** more birth dates (5–6 cohorts
  across Nov–Dec would show whether survival tracks launch volume rather than
  age); multi-page sampling per slice (to widen flood-day coverage beyond tail
  minutes); same-cohort day-7→day-30 tracking (needs a cohort born ≥30 days ago
  re-measured — the 11 Nov cohort at day 7 was never measured, so its lifecycle
  is unknowable retrospectively from this design).
