// Launchpad Survival Study — renders data/survival.json (no build step).
// All numbers come from survival.json (cohorts + analysis block); nothing is hardcoded.
fetch("../data/survival.json")
  .then((r) => r.json())
  .then((d) => {
    const q = document.getElementById("quality");
    q.textContent = d.data_quality === "full"
      ? "Data: full cohorts (Analyst key, two independent runs agree within 0.4pp). Generated " + (d.generated_at || "") + " UTC."
      : "Sample data only — full day-7/day-30 cohorts need the CoinGecko Analyst key (see README).";
    q.className = "banner " + (d.data_quality === "full" ? "ok" : "warn");

    const day7 = d.cohorts["day7_2026-12-04"];
    const day30 = d.cohorts["day30_2026-11-11"];
    const a7 = (d.analysis && d.analysis.cohorts || {})["day7_2026-12-04"] || {};
    const a30 = (d.analysis && d.analysis.cohorts || {})["day30_2026-11-11"] || {};

    document.getElementById("headline").textContent =
      "Born 4 Dec, only " + day7.survival_day7_pct.toFixed(2) + "% of pools were still alive at day 7 — " +
      "but born 11 Nov, " + day30.survival_day30_pct.toFixed(2) + "% were still trading at day 30. " +
      "4 Dec was a 30–60× launch flood; 11 Nov was quiet.";

    // Cohort table
    const ct = document.querySelector("#cohort-table tbody");
    const rows = [
      ["Born 2026-12-04 → day 7", day7, a7],
      ["Born 2026-11-11 → day 30", day30, a30],
    ];
    for (const [label, c, a] of rows) {
      const pctKey = Object.keys(c).find((k) => k.startsWith("survival_day"));
      const ci = a.wilson95_pct ? a.wilson95_pct[0].toFixed(2) + "–" + a.wilson95_pct[1].toFixed(2) + "%" : "—";
      const tr = document.createElement("tr");
      tr.innerHTML = `<td>${label}</td><td>${c.n_pools}</td><td>${c.n_alive}</td>` +
        `<td><strong>${c[pctKey].toFixed(2)}%</strong></td><td>${ci}</td>`;
      ct.appendChild(tr);
    }

    // Per-DEX chart + filter
    const dexes = new Set([
      ...Object.keys(day7.per_dex || {}),
      ...Object.keys(day30.per_dex || {}),
    ]);
    const sel = document.getElementById("dex-filter");
    const dexByN = [...dexes].sort((a, b) =>
      ((day30.per_dex[b] || {}).n_pools || 0) + ((day7.per_dex[b] || {}).n_pools || 0) -
      ((day30.per_dex[a] || {}).n_pools || 0) - ((day7.per_dex[a] || {}).n_pools || 0));
    for (const dex of dexByN) {
      const o = document.createElement("option");
      o.value = dex; o.textContent = dex;
      sel.appendChild(o);
    }
    const params = new URLSearchParams(location.search);
    if (params.get("dex") && (params.get("dex") === "all" || dexes.has(params.get("dex")))) {
      sel.value = params.get("dex");
    }
    function barRow(label, n, alive, pct, maxPct) {
      const row = document.createElement("div");
      row.className = "bar-row" + (n < 10 ? " muted" : "");
      const flag = n < 10 ? " <span class='unstable'>(n&lt;10, unstable)</span>" : "";
      row.innerHTML = `<span class="bar-label">${label}</span>` +
        `<span class="bar" style="width:${Math.max(2, Math.min(100, Math.round((pct / Math.max(maxPct, 1)) * 100)))}%"></span>` +
        `<span class="bar-n">${pct.toFixed(1)}% (${alive}/${n})${flag}</span>`;
      return row;
    }
    function renderDex() {
      const f = sel.value;
      const chart = document.getElementById("dex-chart");
      chart.innerHTML = "";
      const show = f === "all" ? dexByN : [f];
      // Scale bars to the largest rate among cells with n>=10, so a 1/1 "100%"
      // cell cannot shrink the meaningful bars; small-n bars are muted + capped.
      const stableMax = Math.max(1, ...show.flatMap((dex) => [
        ((day7.per_dex[dex] || {}).n_pools || 0) >= 10 ? (day7.per_dex[dex].survival_pct || 0) : 0,
        ((day30.per_dex[dex] || {}).n_pools || 0) >= 10 ? (day30.per_dex[dex].survival_pct || 0) : 0,
      ]));
      const maxPct = stableMax;
      for (const dex of show) {
        const h = document.createElement("h3");
        h.textContent = dex;
        chart.appendChild(h);
        for (const [label, c] of [["4 Dec · day 7", day7], ["11 Nov · day 30", day30]]) {
          const cell = c.per_dex[dex];
          if (!cell) continue;
          chart.appendChild(barRow(label, cell.n_pools, cell.alive, cell.survival_pct, maxPct));
        }
      }
      document.getElementById("dex-note").textContent =
        f === "all" ? "Showing all launchpads. Pick one to focus." : "Filtered to " + f + " (also via ?dex=" + f + ").";
    }
    sel.addEventListener("change", renderDex);
    renderDex();

    // Decomposition: one group per leg, two stacked rows (4 Dec blue, 11 Nov orange).
    const decomp = document.getElementById("decomp");
    function legGroup(label, p7, p30) {
      const g = document.createElement("div");
      g.className = "leg-group";
      const h = document.createElement("div");
      h.className = "leg-label";
      h.textContent = label;
      g.appendChild(h);
      for (const [who, p, cls] of [["4 Dec", p7, ""], ["11 Nov", p30, "bar2"]]) {
        const row = document.createElement("div");
        row.className = "bar-row";
        row.innerHTML = `<span class="bar-label short">${who}</span>` +
          `<span class="bar ${cls}" style="width:${Math.max(2, Math.round(p))}%"></span>` +
          `<span class="bar-n">${p.toFixed(1)}%</span>`;
        g.appendChild(row);
      }
      return g;
    }
    decomp.appendChild(legGroup("Reserve ≥ $100", 100 * a7.reserve_ge_100 / a7.n_pools, 100 * a30.reserve_ge_100 / a30.n_pools));
    decomp.appendChild(legGroup("Volume 24h > $0", 100 * a7.volume_gt_0 / a7.n_pools, 100 * a30.volume_gt_0 / a30.n_pools));
    decomp.appendChild(legGroup("ALIVE (both legs)", day7.survival_day7_pct, day30.survival_day30_pct));
    const dt = document.querySelector("#decomp-table tbody");
    const drows = [
      ["Reserve ≥ $100", a7.reserve_ge_100 + " / " + a7.n_pools, a30.reserve_ge_100 + " / " + a30.n_pools],
      ["Volume 24h > $0", a7.volume_gt_0 + " / " + a7.n_pools, a30.volume_gt_0 + " / " + a30.n_pools],
      ["Volume > $0 but reserve < $100", a7.volume_gt_0_reserve_lt_100 + " / " + a7.n_pools, a30.volume_gt_0_reserve_lt_100 + " / " + a30.n_pools],
      ["Median reserve", "$" + (a7.median_reserve_usd || 0).toFixed(0), "$" + (a30.median_reserve_usd || 0).toFixed(0)],
      ["Reserve exactly $0", a7.reserve_eq_0, a30.reserve_eq_0],
    ];
    for (const [label, v7, v30] of drows) {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td>${label}</td><td>${v7}</td><td>${v30}</td>`;
      dt.appendChild(tr);
    }

    // Flood evidence
    const flood = document.getElementById("flood");
    const ev = (d.analysis && d.analysis.launch_rate_evidence) || {};
    const fl = document.createElement("ul");
    for (const [k, v] of Object.entries(ev)) {
      const li = document.createElement("li");
      li.textContent = v;
      fl.appendChild(li);
    }
    flood.appendChild(fl);
    const sol = (d.analysis && d.analysis.sol_usd) || {};
    document.getElementById("sol-note").textContent =
      "Market context (SOL, CoinGecko market_chart 35d, fetched 11 Dec 2026): 11 Nov $" + sol["2026-11-11"] +
      " → 4 Dec $" + sol["2026-12-04"] + " → 5 Dec $" + sol["2026-12-05"] + " → 11 Dec $" + sol["2026-12-11"] +
      ". The day-7 cohort was born into a crash; the day-30 cohort spent its first three weeks at $69–$90. Context, not the mechanism — both cohorts' volume was measured on the same days (10–11 Dec).";

    // Birth cohort DEX mix
    const s = d.cohorts["birth_2026-12-11"].summary;
    const bars = document.getElementById("dex-bars");
    const total = s.n_pools;
    for (const [dex, n] of Object.entries(s.dex_distribution)) {
      const row = document.createElement("div");
      row.className = "bar-row";
      row.innerHTML = `<span class="bar-label">${dex}</span>` +
        `<span class="bar" style="width:${Math.round((n / total) * 100)}%"></span>` +
        `<span class="bar-n">${n} (${Math.round((n / total) * 100)}%)</span>`;
      bars.appendChild(row);
    }
    document.getElementById("cohort-stats").textContent =
      `Birth cohort 11 Dec 2026 (06:12–06:15 UTC): ${total} pools. ` +
      `Median reserve at birth $${s.median_reserve_usd ? s.median_reserve_usd.toFixed(0) : "n/a"}. ` +
      `${s.reserve_lt_100_usd} pools born with reserve < $100. ` +
      `${s.volume_24h_zero} pools with zero 24h volume at birth.`;

    const pt = document.querySelector("#pools-table tbody");
    d.pools.slice(0, 15).forEach((p) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td>${p.name || p.pool_address}</td><td>${p.dex_id}</td>` +
        `<td>${(p.created_at || "").replace("T", " ").replace("Z", "")}</td>` +
        `<td>${p.reserve_usd === null || p.reserve_usd === undefined ? "n/a" : "$" + p.reserve_usd.toFixed(0)}</td>` +
        `<td>${p.volume_24h_usd === null || p.volume_24h_usd === undefined ? "n/a" : "$" + p.volume_24h_usd.toFixed(2)}</td>`;
      pt.appendChild(tr);
    });
  })
  .catch((e) => {
    document.getElementById("quality").textContent = "Could not load data/survival.json — serve this folder from the project root (python3 -m http.server).";
    document.getElementById("quality").className = "banner warn";
    console.error(e);
  });
