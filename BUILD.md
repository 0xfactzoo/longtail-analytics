# BUILD — Long Tail Analytics: Launchpad Survival Study (Fase 1)

- **Tanggal:** 11 Des 2026, ~13:15–13:35 WIB (06:15–06:35 UTC)
- **Status Fase 1:** SELESAI — scaffold jalan + validasi data dengan bukti run.
- **Submit tutup:** 15 Des 2026 23:59 UTC (= 16 Des 06:59 WIB). Hasil: 22 Des.
- **Hadiah track:** cash 1st $3.000 / 2nd $2.000 / 3rd $1.250 + plan Lite 1 thn; 4th/5th plan Analyst (bukan cash).

## Yang sudah jalan (dengan bukti)

1. **Validasi endpoint CoinGecko publik — selesai, bukti `docs/probe_run1.log`, `docs/probe_run2.log`, raw di `data/probe_raw/` (22 file).**
   - 200 andal tanpa key: `/ping`, `/simple/price` (SOL $57,45), `/coins/markets`, `/coins/solana/market_chart` (7d SOL −14,9%).
   - Keyless onchain: `new_pools?page=1` dan `trending_pools` sempat 200 (20 pool, 11 Des 06:12–06:13 UTC), lalu **401 berulang** — pesan: *"Requests without API key are not allowed for this endpoint."* Kesimpulan: keyless onchain TIDAK bisa diandalkan sebagai backbone.
   - 401 tanpa key (butuh key): `new_pools?page=2`, `tokens/{address}/info`, `tokens/{address}?include=top_pools`, `pools/{address}`, `pools/{address}/ohlcv/day`, `megafilter`, `top_holders`.
   - **GeckoTerminal (tanpa key) 200 andal:** `new_pools` p1 dan p10 — tapi paginasi hanya menjangkau ~5 menit ke belakang (10 halaman ≈ 5 menit pool), jadi TIDAK bisa tarik kohort hari 7/30. Dipakai hanya sebagai fallback snapshot.
2. **Scaffold repo — selesai, terverifikasi via HTTP server lokal** (`index` 200, `survival.json` 200, JSON valid, 40 pool).
   - `public/index.html` + `app.js` + `style.css` — dashboard statis tanpa build step, baca `data/survival.json`.
   - `scripts/fetch_survival.py` — mode FALLBACK (tanpa key) + mode PRO (terdokumentasi, butuh key). Run sukses: 40 pool sampel, dex pump-fun 37 / pumpswap 2 / meteora-damm-v2 1, median reserve lahir $1.712, 8/40 pool lahir dengan reserve < $100, 0 pool volume 24h nol.
   - `scripts/recap.py` — generator recap harian dari data cache, run sukses → `docs/recap-2026-12-11.md`.
   - `README.md` (setup, `.env.example`, seksi How CoinGecko API is used, How Solana is used, metodologi), `.env.example` (tanpa key asli), `.gitignore` (`.env` di-ignore).
3. **Satu bug ditemukan & diperbaiki:** `reserve_in_usd` dari API berupa string → `TypeError` di `summarize()`; diperbaiki dengan `fnum()` (7 pemakaian), rerun sukses.

## Temuan kunci (mengubah rencana)

- **Kohort hari 7 & 30 TIDAK BISA ditarik tanpa Analyst key.** Desain awal ("tarik semua pool via megafilter urut waktu pembuatan") butuh `megafilter` = Analyst+ (401 tanpa key). Alternatif keyless (GeckoTerminal) terlalu dangkal. Ini blocker #1 — bukan masalah effort, melainkan akses.
- **Kohort lahir 11 Des nyata:** 40 pool dalam 3 menit, 92,5% Pump.fun — insight awal yang genuine untuk dashboard (dominasi Pump.fun di kelahiran pool Solana).
- **SOL $57,45, −14,9% dalam 7 hari** (data cache probe) — konteks pasar untuk recap.

## Fase 2 PRO run — SELESAI 11 Des 2026 ~13:40 WIB (06:40 UTC)

- **Key Analyst terverifikasi:** `GET /ping` via pro-api 200; key di `.env` (600, tidak disentuh, tidak dicommit).
- **Mode PRO diimplementasi di `scripts/fetch_survival.py`** (sebelumnya stub): megafilter per kohort, 24 slice/jam × 1 halaman (20 pool, `sort=pool_created_at_desc`), filter client-side `pool_created_at` persis tanggal UTC + dedupe alamat. Jeda 2 dtk/call, maks 2 retry/endpoint.
- **Dua koreksi desain Fase 1 (berbasis bukti probe `scripts/probe_pro.py`):**
  1. Megafilter memakai `pool_created_hour_min/max` (umur jam), BUKAN `pool_created_at_min/max` — param itu tidak ada.
  2. `checks=good_gt_score` TIDAK dipakai: probe 1 slice/jam hasilnya 1 pool (dengan checks) vs 20 pool penuh (tanpa) — checks menyeleksi hanya pool yang sudah "bagus" dan merusak desain bebas survivorship bias.
- **Hasil (`data/survival.json`, `data_quality=full`, log `docs/pro_run.log` + `docs/pro_topup_day30_run.log`):**
  - Kohort hari-7 (lahir 2026-12-04): **n=460, hidup 10, survival 2,17%** — pump-fun 370 pool, hidup 0,81%; pumpswap 32 pool, hidup 9,38%.
  - Kohort hari-30 (lahir 2026-11-11): **n=420, hidup 75, survival 17,86%** — pumpswap 206, pump-fun 146.
  - **Anomali dicatat, bukan disembunyikan:** survival hari-30 (17,86%) > hari-7 (2,17%) — inversi vs ekspektasi; kandidat penyebab: rezim pasar/komposisi DEX beda antar tanggal + efek jam (slice 15–22 UTC hari-30 yang sempat gagal justru 24% hidup vs 13,85% di slice 00–14). Perlu analisis sebelum narasi final.
  - Run utama sempat gagal 8 slice hari-30 (jam 15–22) karena **egress tunnel VM 403 (bukan 401/429 CoinGecko)**; dilengkapi sekali via `scripts/topup_day30.py` (+160 pool, 0 error) — bukan retry membabi buta.
- **File baru/diubah:** `scripts/fetch_survival.py` (pro() riil), `scripts/probe_pro.py`, `scripts/topup_day30.py`, `data/survival.json`, `data/pro_cohort_day7.json`, `data/pro_cohort_day30.json`, `docs/pro_run.log`, `docs/probe_pro_run.log`, `docs/pro_topup_day30*.log`. `.env` tidak diubah.

## Yang masih butuh API key (Analyst, klaim sebelum 12 Des 23:59 UTC — keputusan user)

- `megafilter` dengan filter `pool_created_at` window 2026-12-04 (kohort hari-7) dan 2026-11-11 (kohort hari-30) + `checks=good_gt_score`.
- `pools/{address}` (reserve saat ini per pool kohort), `tokens/{address}/info` (mint/freeze authority), `ohlcv/day` (riwayat volume).
- Tanpa key, submission hanya bisa bawa: kohort lahir sampel + metodologi + konteks SOL live + generator recap — BUKAN angka survival hari 7/30. Itu melemahkan entry secara material.
- Opsi lain (bukan klaim Analyst): user bisa buat free Demo API key CoinGecko sendiri (signup, tanpa bayar) — itu membuka endpoint key (Demo) kecuali megafilter/top_holders (Analyst+). Tetap tidak cukup untuk kohort penuh, tapi membuka detail pool + OHLCV. Keputusan di tangan user; agen ini TIDAK membuat akun apa pun.

## Langkah berikutnya sampai submit (Fase 2–3)

1. **Keputusan user (paling mendesak, 12 Des 23:59 UTC):** klaim API key Analyst atau tidak. Bila YA → jalankan `fetch_survival.py` mode PRO, isi kohort hari-7 & hari-30, `data_quality=full`.
2. **Fase 2 (13–14 Des):** polish dashboard (chart survival per launchpad, filter DEX, tabel kohort), tambah 2–4 screenshot ke README, tulis analisis insight (narasi yang bisa dishare), uji README run dari nol.
3. **Fase 3 (15 Des):** freeze scope siang, rekam video demo ≤3 menit, buat repo GitHub publik, submit via listing Analytics Superteam sebelum 15 Des 23:59 UTC. Jangan submit setengah jadi.
4. **Tidak dilakukan di Fase 1 (sesuai larangan):** klaim API key, isi form tally.so, submit, commit key, buat akun, transaksi/modal. 0 pelanggaran.

## Fase 2 — PRO via connector (11 Des 2026, 13:38–13:49 WIB)

- **Status:** SELESAI — data_quality=full, bukti `docs/pro_run1.log`.
- **Auth:** konektor custom.coingecko (surrogate, tanpa key mentah). Ping Pro API 200 `{"gecko_says": "(V3) To the Moon!"}` via helper `~/workspace/custom-connectors/custom.coingecko/bin/coingecko.py` (py_compile OK).
- **Penyimpangan dari rencana (disengaja):** mode PRO `fetch_survival.py` TIDAK dijalankan karena mode itu membaca `COINGECKO_API_KEY` mentah dari `.env`. Sebagai gantinya dipakai `scripts/fetch_survival_pro.py` (surrogate-only, tidak pernah load `.env`), dengan logika kohort yang sama (megafilter 1 page/jam x 24 slice, tanpa checks filter).
- **Kohort hari-7 (lahir 2026-12-04):** n=460, alive=9, survival **1,96%**, errors 0. **Kohort hari-30 (lahir 2026-11-11):** n=417, alive=76, survival **18,23%**, errors 0.
- **Anomali:** survival hari-30 (18,23%) LEBIH TINGGI dari hari-7 (1,96%) — berlawanan dengan intuisi (pool yang lebih tua seharusnya lebih sedikit yang hidup). Analisis anomali sudah ditulis (agen paralel) di `docs/anomaly-analysis.md`: anomali nyata dan terreproduksi di dua run independen, bukan bug kode; penyebab utama adalah volume leg dari definisi ALIVE plus kolaps launch rate 30–60x antara 11 Nov dan 4 Des dan crash SOL ($83 → $58) di antaranya. Headline jujur: 4 Des adalah banjir launch dan 98% pool-nya mati dalam seminggu; 11 Nov sepi dan 18% masih traded di hari ke-30. Catatan: run 1 via key mentah jam 13:41 melaporkan angka sedikit berbeda (hari-7 2,17%, hari-30 17,86%, n=420) — drift data live antar run yang berselang menit, kesimpulan sama; run 2 (surrogate, ini) adalah kanonik karena file per-pool-nya ada di repo.
- **Enrichment sample (10/kohort):** pool detail 10/10, OHLCV 10/10, token info 10/10 setelah perbaikan. Detail reserve cocok persis dengan megafilter (contoh 1172,7288 = 1172,7288). Bug yang ditemukan: token info 404 di 20/20 sampel pertama karena `base_token_address` berprefix `solana_`; diperbaiki dengan strip prefix di `fetch_survival_pro.py`, rerun 10/10.
- **File baru:** `scripts/fetch_survival_pro.py`, `data/pro_cohort_day30.json`, `data/pro_megafilter_day7_raw.json`, `data/pro_megafilter_day30_raw.json`, `data/pro_enrich_day7_2026-12-04.json`, `data/pro_enrich_day30_2026-11-11.json`, `docs/pro_run1.log`. `data/survival.json` diupdate (data_quality=full; terakhir ditulis ulang 2026-12-11T06:49:17Z saat merge run 1 + run 2, run 2 kanonik). `data/pro_cohort_day7.json` ditulis ulang dari fetch surrogate (angka sama, n=460).
- **Keamanan — SELESAI 11 Des 13:53 WIB (perintah user "Gas, hapus .env + bersihin 2 script"):** `.env` dihapus permanen (`shred -u`, terverifikasi tidak ada), `scripts/probe_pro.py` dihapus, mode PRO `fetch_survival.py` dihapus total — script itu sekarang sample-only, tidak pernah baca key/`.env`, dan bare run menolak jalan (harus `--fallback`, plus `--force` untuk menimpa data full). Satu-satunya jalur PRO adalah `scripts/fetch_survival_pro.py` via konektor vault. `data/survival.json` tetap full (1,96% / 18,23%) setelah bersih-bersih. README juga diperbarui: tidak ada lagi instruksi buat `.env`.
- **Sisa ke submit:** analisis anomali, polish dashboard + screenshot, uji README dari nol, video demo ≤3 menit, repo publik, submit sebelum 15 Des 23:59 UTC.

## Fase 3 — Paket submit-ready (11 Des 2026, ~13:45–14:10 WIB)

- **Status:** SELESAI — paket submit-ready, BUKAN submit final (submit ke Superteam butuh aksi user).
- **Analisis anomali — SELESAI** (`docs/anomaly-analysis.md`, log verifikasi `docs/anomaly_verify_run.log`): anomali nyata + terreproduksi di 2 run independen (run 1: 2,17%/17,86%; run 2: 1,96%/18,23%; CI Wilson tidak overlap), BUKAN bug kode. Penyebab: (1) volume leg — hanya 9/460 (2,0%) kohort 4 Des yang traded vs 110/417 (26,4%) kohort 11 Nov; reserve leg malah mendukung 4 Des (72% vs 60%), median reserve identik ~$1.301 (bonding-curve accounting, bukan likuiditas); (2) kolaps launch rate 30–60x — semua 460 pool 4 Des lahir di menit :35–:41 tiap jam (re-fetch h12 p1+p2: 40 pool, 0 alive, semua :46–:47) vs 11 Nov tersebar 60 menit (40 pool, 6 alive); (3) crash SOL $83,27 → $57,80 sebagai konteks; (4) artefak sampling: window 2 jam + tail-minutes, hour-00 hole, DEX id = current (graduation artifact) — dikuantifikasi, tidak membalik gap. Komposisi DEX DITOLAK sebagai penyebab utama (pump-fun 1,11% vs 18,24% dalam DEX yang sama). Narasi final: "4 Des banjir launch, 98% mati seminggu; 11 Nov sepi, 18% masih traded hari-30" — JANGAN klaim survival membaik dengan umur. Koreksi pasca-tulis: enrich day-30 ternyata ADA (10/10 semua endpoint pasca-fix prefix `solana_`, 06:49 UTC) — doc sudah dikoreksi.
- **Konsistensi data:** `data/survival.json` dibangun ulang dari file kohort run-2 (yang ada di repo) + blok `analysis` (dekomposisi, Wilson CI, bukti launch rate, harga SOL) — semua angka dashboard bisa dihitung ulang dari file repo. Run-1 diarsipkan `data/survival_run1_env.json`.
- **Dashboard polish — SELESAI:** headline + tabel kohort (Wilson CI), chart survival per launchpad diurutkan n (filter DEX + `?dex=`), dekomposisi reserve-vs-volume, seksi flood + harga SOL, flag unstable n<10 (bar kecil-n dimuted + skala dari sel n≥10).
- **Screenshot — SELESAI (3):** `docs/screenshots/01-dashboard-top.png`, `02-dashboard-full.png`, `03-dashboard-pumpfun-filter.png` (Chrome headless 1280px, diverifikasi visual).
- **Video demo — SELESAI:** `docs/demo-video/demo.mp4`, **45 detik**, 1280×800 h264 — screencast ASLI dashboard (Playwright record, `scripts/record_demo.py`), tanpa audio (silent walkthrough) + storyboard detik-per-detik + naskah narasi di `docs/demo-video/STORYBOARD.md` untuk re-record voiceover bila mau.
- **README teruji dari nol — SELESAI** (log `docs/readme-test.log`): di scratch copy — bare run REFUSED, `--fallback` REFUSED (guard data full), `--fallback --force` rebuild sample-only 40 pool, `recap.py` OK, index/app.js/survival.json 200; data PRO repo asli tidak tersentuh. README ditulis ulang: angka final, screenshot, video, seksi key (tidak ada `.env`, jalur PRO hanya konektor), `.env.example` ditulis ulang (tanpa variabel key).
- **Repo publik siap:** `.gitignore` meng-ignore `.env`; grep memastikan tidak ada key mentah di file/log/script; repo git lokal di-init + commit (lihat bawah). YANG BELUM: `gh repo create` + `git push` + submit ke listing Superteam — butuh aksi/persetujuan user (tidak dilakukan agen).
- **Yang masih kurang ke submit (di luar domain ini / butuh user):** (1) buat repo GitHub publik + push; (2) upload video ke YouTube/Loom/X (file lokal `demo.mp4` siap); (3) submit via listing Analytics Superteam sebelum 15 Des 23:59 UTC; (4) cek kelengkapan profil Earn + wallet payout (koordinator).

## File

- Repo: `~/workspace/superteam/longtail-analytics/` — `README.md`, `BUILD.md`, `.env.example`, `.gitignore`, `public/`, `scripts/`, `data/survival.json`, `data/sample_pools.json`, `data/probe_raw/` (22 file), `docs/probe_run1.log`, `docs/probe_run2.log`, `docs/recap-2026-12-11.md`.
- Strategi & riset: `~/workspace/superteam/strategy-rank1.md`, `~/workspace/superteam/work/longtail-dev.md` (tidak diubah).
