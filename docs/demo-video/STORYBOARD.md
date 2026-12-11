# Demo video — storyboard (≤3 min)

**File:** `docs/demo-video/demo.mp4` — real screencast of the dashboard, recorded
11 Dec 2026 with headless Chromium (`scripts/record_demo.py`, Playwright
`record_video`). **No audio** — silent walkthrough; narration text below is for a
voiceover re-record (user's call; the silent version is submittable as-is).

**Total runtime:** 45 s (verified with ffprobe on the submitted file; hard limit 180 s).

## Second-by-second plan

| Time | On screen | Narration (for voiceover version) |
|---|---|---|
| 0:00–0:08 | Headline box: "Born 4 Dec, only 1.96% alive at day 7 — born 11 Nov, 18.23% still trading at day 30." | "Which Solana launchpads keep their pools alive? We measured birth cohorts — and the answer depends on which day you were born." |
| 0:08–0:20 | Survival by cohort table (n, alive, %, Wilson CI). | "460 pools born 4 December: 9 alive at day 7. 417 born 11 November: 76 alive at day 30. Same definition, same measurement day." |
| 0:20–0:40 | Survival by launchpad chart, scroll through pump-fun / pumpswap. | "Same story inside every launchpad. Pump.fun: 1.1% vs 18.2%. This is not a mix effect." |
| 0:40–0:52 | DEX filter used live: select pumpswap, then back to all. | "Filter by launchpad — the gap stays." |
| 0:52–1:08 | Decomposition: reserve leg vs volume leg bars + table. | "The gap is the volume leg. Reserve is useless here — median reserve is $1,301 in both cohorts. That's bonding-curve accounting, not real liquidity. Only 2% of the Dec-4 cohort traded at all." |
| 1:08–1:22 | Flood section: minute clustering + SOL prices. | "Why? 4 December was a 30-to-60-times launch flood — every hour's latest pools were born within two minutes. 11 November was quiet. And SOL fell from $83 to $58 in between." |
| 1:22–1:30 | Back to top, headline. Close on the shareable line. | "Survival isn't about age. It's about which day you were born into. Full method and anomaly analysis in the repo." |

## Re-record with voiceover (optional)

```bash
cd ~/workspace/superteam/longtail-analytics
python3 -m http.server 8123 &   # serve repo root
~/workspace/superteam/.venv-video/bin/python scripts/record_demo.py
ffmpeg -y -i docs/demo-video/demo.webm -c:v libx264 -pix_fmt yuv420p docs/demo-video/demo.mp4
# add voiceover track (replace VOICEOVER.mp3 with your recording):
ffmpeg -y -i docs/demo-video/demo.mp4 -i VOICEOVER.mp3 -c:v copy -c:a aac -shortest docs/demo-video/demo-vo.mp4
```

## Commands used for the submitted file

```bash
~/workspace/superteam/.venv-video/bin/python scripts/record_demo.py
ffmpeg -y -i docs/demo-video/demo.webm -c:v libx264 -pix_fmt yuv420p docs/demo-video/demo.mp4
ffprobe docs/demo-video/demo.mp4  # duration + resolution check (must be ≤180 s)
```
