(() => {
  "use strict";

  const PAGE_TITLES = {
    dashboard: "Beranda",
    items: "Daftar Item",
    add_item: "Tambah Item",
    add_scenario: "Tambah Skenario",
    algorithms: "Lab Algoritma",
    summary: "Rekap & Benchmark",
    profile: "Profil & Laporan",
  };

  const state = {
    page: "dashboard",
    prevPage: "dashboard",
    userName: "Kelompok 05",
    scenarios: [],
    activeScenarioId: "",
    algorithms: [],
    selectedAlgos: ["brute_force", "greedy", "dp", "backtracking", "branch_and_bound"],
    limits: { bf_max_n: 25, node_limit: 5000000, dp_max_cells: 20000000 },
    lastSolve: null,
    greedyFailure: { cases: [] },
    benchmark: { tables: {}, images: [] },
    docs: [],
    team: [],
    dialogItemIndex: -1,
    dialogReturnEl: null,
  };

  const $ = (id) => document.getElementById(id);

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function fmtNum(val) {
    if (val === null || val === undefined || val === "") return "-";
    const num = Number(val);
    if (Number.isNaN(num)) return String(val);
    return num.toLocaleString("id-ID");
  }

  function showStatus(msg, kind = "info") {
    const el = $("global-status");
    el.textContent = msg;
    el.className = `status-banner is-${kind}`;
  }

  function clearStatus() {
    const el = $("global-status");
    el.className = "status-banner is-hidden";
    el.textContent = "";
  }

  async function apiJson(url, options = {}) {
    const resp = await fetch(url, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
    const data = await resp.json();
    if (!resp.ok) {
      throw new Error(data.error || `Permintaan gagal (${resp.status}).`);
    }
    return data;
  }

  function getActiveScenario() {
    return state.scenarios.find((s) => s.id === state.activeScenarioId) || state.scenarios[0] || null;
  }

  function getSelectedItemNamesSet() {
    const best = state.lastSolve && state.lastSolve.best;
    if (!best) return new Set();
    return new Set(best.selected_names || []);
  }

  function getInitials(name) {
    const parts = String(name || "K5").trim().split(/\s+/);
    if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
    return String(name || "K5").slice(0, 2).toUpperCase();
  }

  // ---------------- Theme & Navigation ----------------
  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("kp_theme", theme);
    $("theme-toggle-label").textContent = theme === "dark" ? "Mode Terang" : "Mode Gelap";
  }

  function toggleTheme() {
    const cur = document.documentElement.getAttribute("data-theme") || "light";
    applyTheme(cur === "dark" ? "light" : "dark");
  }

  function navigate(page, updateHash = true) {
    if (!PAGE_TITLES[page]) page = "dashboard";
    if (page !== state.page) {
      state.prevPage = state.page;
    }
    state.page = page;

    document.querySelectorAll(".view-section").forEach((sec) => {
      sec.classList.toggle("is-hidden", sec.id !== `view-${page}`);
    });

    const navTarget = page === "add_scenario" ? "dashboard" : page;
    document.querySelectorAll("[data-nav]").forEach((link) => {
      link.classList.toggle("is-active", link.getAttribute("data-nav") === navTarget);
    });

    const isSubPage = page === "add_item" || page === "add_scenario";
    $("back-btn").classList.toggle("is-hidden", !isSubPage);
    $("topbar-page-title").textContent = PAGE_TITLES[page] || "Knapsack Planner";

    if (updateHash && window.location.hash !== `#${page}`) {
      history.replaceState(null, "", `#${page}`);
    }

    if (page === "algorithms") {
      renderAlgorithmLab();
    } else if (page === "summary") {
      renderSummaryPage();
    } else if (page === "items") {
      renderItemsPage();
    } else if (page === "profile") {
      renderProfilePage();
    }
  }

  // ---------------- Core Solver ----------------
  async function runSolve(showLoading = false) {
    const sc = getActiveScenario();
    if (!sc) return;
    if (!state.selectedAlgos.length) {
      showStatus("Centang minimal satu algoritma untuk menghitung rencana.", "error");
      return;
    }
    if (showLoading) {
      showStatus("Menjalankan algoritma terpilih pada skenario aktif...", "info");
    }
    try {
      const data = await apiJson("/api/solve", {
        method: "POST",
        body: JSON.stringify({
          items: sc.items,
          budget: sc.budget,
          algorithms: state.selectedAlgos,
          bf_max_n: state.limits.bf_max_n,
          node_limit: state.limits.node_limit,
          dp_max_cells: state.limits.dp_max_cells,
        }),
      });
      state.lastSolve = data;
      if (showLoading) clearStatus();
      renderDashboard();
      if (state.page === "items") renderItemsPage();
      if (state.page === "algorithms") renderAlgorithmLab();
      if (state.page === "summary") renderSummaryPage();
    } catch (err) {
      showStatus(err.message, "error");
    }
  }

  // ---------------- Dashboard ----------------
  function renderScenarioSelect() {
    const sel = $("scenario-select");
    sel.innerHTML = state.scenarios
      .map((s) => `<option value="${esc(s.id)}">${esc(s.name)} (${s.items.length} item)</option>`)
      .join("");
    sel.value = state.activeScenarioId;
  }

  function renderAlgoCheckboxes() {
    const wrap = $("dashboard-algo-checks");
    wrap.innerHTML = state.algorithms
      .map((a) => {
        const checked = state.selectedAlgos.includes(a.key) ? "checked" : "";
        return `
          <label class="algo-check-pill">
            <input type="checkbox" value="${esc(a.key)}" ${checked}>
            <span>${esc(a.name)}</span>
          </label>
        `;
      })
      .join("");

    wrap.querySelectorAll("input[type='checkbox']").forEach((cb) => {
      cb.addEventListener("change", () => {
        const checkedBoxes = Array.from(wrap.querySelectorAll("input:checked")).map((x) => x.value);
        state.selectedAlgos = checkedBoxes;
        $("run-solve-btn").disabled = checkedBoxes.length === 0;
        if (checkedBoxes.length === 0) {
          showStatus("Centang minimal satu algoritma untuk menghitung rencana.", "error");
        } else {
          clearStatus();
        }
      });
    });
  }

  function renderDashboard() {
    const sc = getActiveScenario();
    if (!sc) return;

    $("hero-greeting").textContent = `Halo, ${state.userName}`;
    $("header-avatar-initials").textContent = getInitials(state.userName);
    $("hero-scenario-desc").textContent = sc.description || `Sumber: ${sc.source}`;
    $("hero-budget-label").textContent = `Anggaran (${sc.name})`;
    $("hero-budget-value").textContent = `${fmtNum(sc.budget)} ${sc.unit}`;
    $("hero-budget-meta").textContent = `${sc.items.length} item tersedia • Sumber: ${sc.source}`;
    $("dashboard-unit-label").textContent = sc.unit;
    $("dashboard-budget-input").value = sc.budget;

    const best = state.lastSolve && state.lastSolve.best;
    const optVal = state.lastSolve ? state.lastSolve.optimal_value : null;

    if (best) {
      $("hero-optimal-value").textContent = fmtNum(best.value);
      $("hero-used-cost").textContent = `${fmtNum(best.cost)} ${sc.unit}`;
      $("hero-remaining-budget").textContent = `${fmtNum(sc.budget - best.cost)} ${sc.unit}`;

      const banner = $("dashboard-solve-banner");
      const greedyRow = (state.lastSolve.results || []).find((r) => r.key === "greedy");
      let extra = "";
      if (optVal !== null && greedyRow && "value" in greedyRow && greedyRow.value < optVal) {
        extra = ` • Catatan: Greedy hanya mencapai ${fmtNum(greedyRow.value)} (selisih -${fmtNum(optVal - greedyRow.value)} dari optimal)`;
      } else if (optVal === null) {
        extra = " • Peringatan: hanya Greedy yang dijalankan, belum tentu optimal";
      }
      banner.textContent = `Rencana terbaik (${best.nama}): nilai ${fmtNum(best.value)}, biaya ${fmtNum(best.cost)} dari anggaran ${fmtNum(sc.budget)} ${sc.unit}${extra}`;
      banner.classList.remove("is-hidden");

      const selected = best.selected || [];
      $("selected-list-subtitle").textContent = `${selected.length} dari ${sc.items.length} item dipilih oleh ${best.nama}`;
      renderItemCards($("dashboard-selected-list"), selected, true);
    } else {
      $("hero-optimal-value").textContent = "-";
      $("hero-used-cost").textContent = "-";
      $("hero-remaining-budget").textContent = "-";
      $("dashboard-solve-banner").classList.add("is-hidden");
      $("selected-list-subtitle").textContent = "Belum ada rencana terpilih.";
      $("dashboard-selected-list").innerHTML = `
        <div class="empty-state">
          <p>Belum ada item terpilih. Tambahkan item atau jalankan algoritma yang sesuai dengan anggaran.</p>
          <button type="button" class="btn-primary" id="empty-add-item-btn">+ Tambah Item</button>
        </div>
      `;
      const emptyBtn = $("empty-add-item-btn");
      if (emptyBtn) emptyBtn.addEventListener("click", () => openAddItemForm(-1));
    }
  }

  function renderItemCards(container, items, forceSelectedStyle = false) {
    const sc = getActiveScenario();
    if (!items.length) {
      container.innerHTML = `
        <div class="empty-state">
          <p>Tidak ada item yang ditampilkan untuk filter atau skenario ini.</p>
        </div>
      `;
      return;
    }

    const selectedSet = getSelectedItemNamesSet();
    container.innerHTML = items
      .map((it) => {
        const realIdx = sc.items.findIndex((x) => x.name === it.name && x.cost === it.cost && x.value === it.value);
        const isSelected = forceSelectedStyle || selectedSet.has(it.name);
        const badgeCls = isSelected ? "is-selected" : "is-unselected";
        const badgeText = isSelected ? "OK" : "CAD";
        const valCls = isSelected ? "" : "is-muted";
        return `
          <button type="button" class="item-card" data-item-index="${realIdx}">
            <div class="item-left">
              <span class="item-badge ${badgeCls}" aria-hidden="true">${badgeText}</span>
              <div class="item-info">
                <div class="item-title">${esc(it.name)}</div>
                <div class="item-meta">Rasio v/c: ${esc(it.ratio_text)} • ${isSelected ? "Masuk rencana optimal" : "Cadangan"}</div>
              </div>
            </div>
            <div class="item-right">
              <span class="item-val ${valCls}">+${fmtNum(it.value)} nilai</span>
              <span class="item-cost">${fmtNum(it.cost)} ${esc(sc.unit)}</span>
            </div>
          </button>
        `;
      })
      .join("");

    container.querySelectorAll(".item-card").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.getAttribute("data-item-index"));
        openItemDialog(idx, btn);
      });
    });
  }

  // ---------------- Items Page & Detail Modal ----------------
  function renderItemsPage() {
    const sc = getActiveScenario();
    if (!sc) return;

    const totalCost = sc.items.reduce((acc, it) => acc + it.cost, 0);
    $("items-summary-strip").textContent =
      `${sc.name} • ${sc.items.length} item • Total biaya semua item: ${fmtNum(totalCost)} ${sc.unit} • Anggaran: ${fmtNum(sc.budget)} ${sc.unit}`;

    const q = $("items-search-input").value.trim().toLowerCase();
    const filter = $("items-filter-select").value;
    const sortBy = $("items-sort-select").value;
    const selectedSet = getSelectedItemNamesSet();

    let list = sc.items.filter((it) => {
      if (q && !it.name.toLowerCase().includes(q)) return false;
      if (filter === "selected" && !selectedSet.has(it.name)) return false;
      if (filter === "unselected" && selectedSet.has(it.name)) return false;
      return true;
    });

    if (sortBy === "ratio_desc") {
      list = [...list].sort((a, b) => (b.ratio ?? 1e12) - (a.ratio ?? 1e12));
    } else if (sortBy === "value_desc") {
      list = [...list].sort((a, b) => b.value - a.value);
    } else if (sortBy === "cost_asc") {
      list = [...list].sort((a, b) => a.cost - b.cost);
    }

    renderItemCards($("items-card-list"), list, false);
  }

  function openItemDialog(idx, triggerEl) {
    const sc = getActiveScenario();
    if (!sc || idx < 0 || idx >= sc.items.length) return;
    const it = sc.items[idx];
    const selectedSet = getSelectedItemNamesSet();
    const isSelected = selectedSet.has(it.name);
    const pctBudget = sc.budget > 0 ? ((it.cost / sc.budget) * 100).toFixed(1) : "0.0";

    state.dialogItemIndex = idx;
    state.dialogReturnEl = triggerEl || null;

    $("dialog-title").textContent = it.name;
    $("dialog-detail-body").innerHTML = `
      <div class="detail-row"><dt>Status Rencana</dt><dd>${isSelected ? "Terpilih Optimal" : "Tidak Terpilih"}</dd></div>
      <div class="detail-row"><dt>Biaya</dt><dd>${fmtNum(it.cost)} ${esc(sc.unit)}</dd></div>
      <div class="detail-row"><dt>Nilai Manfaat</dt><dd>${fmtNum(it.value)}</dd></div>
      <div class="detail-row"><dt>Rasio Nilai / Biaya</dt><dd>${esc(it.ratio_text)} (${it.ratio !== null ? it.ratio : "Tak hingga"})</dd></div>
      <div class="detail-row"><dt>Porsi terhadap Anggaran</dt><dd>${pctBudget}%</dd></div>
    `;

    const dialog = $("item-detail-dialog");
    if (typeof dialog.showModal === "function") {
      dialog.showModal();
    } else {
      dialog.setAttribute("open", "true");
    }
  }

  function closeItemDialog() {
    const dialog = $("item-detail-dialog");
    if (typeof dialog.close === "function" && dialog.open) {
      dialog.close();
    } else {
      dialog.removeAttribute("open");
    }
    if (state.dialogReturnEl && document.contains(state.dialogReturnEl)) {
      state.dialogReturnEl.focus();
    }
  }

  function openAddItemForm(editIndex = -1) {
    const sc = getActiveScenario();
    if (!sc) return;
    $("edit-item-index").value = String(editIndex);
    if (editIndex >= 0 && sc.items[editIndex]) {
      const it = sc.items[editIndex];
      $("add-item-heading").textContent = "Edit Item Anggaran";
      $("save-item-submit-btn").textContent = "Simpan Perubahan";
      $("item-name-input").value = it.name;
      $("item-cost-input").value = it.cost;
      $("item-value-input").value = it.value;
    } else {
      $("add-item-heading").textContent = "Tambah Item Anggaran";
      $("save-item-submit-btn").textContent = "Simpan Item";
      $("add-item-form").reset();
      $("edit-item-index").value = "-1";
    }
    $("add-item-scenario-hint").textContent = `Skenario aktif: ${sc.name} (satuan ${sc.unit}).`;
    updateRatioPreview();
    navigate("add_item");
  }

  function updateRatioPreview() {
    const c = Number($("item-cost-input").value);
    const v = Number($("item-value-input").value);
    if (Number.isNaN(c) || Number.isNaN(v) || c < 0 || v < 0) {
      $("item-ratio-preview").textContent = "-";
      return;
    }
    if (c === 0) {
      $("item-ratio-preview").textContent = v > 0 ? "Tak hingga" : "0";
      return;
    }
    $("item-ratio-preview").textContent = (v / c).toFixed(3);
  }

  // ---------------- Algorithm Lab & DP Table & Greedy Failure ----------------
  function renderAlgorithmLab() {
    const sc = getActiveScenario();
    if (!sc) return;

    const results = (state.lastSolve && state.lastSolve.results) || [];
    const tbody = $("algo-comparison-tbody");
    if (!results.length) {
      tbody.innerHTML = `<tr><td colspan="7">Belum ada hasil perbandingan. Klik Jalankan Ulang Semua.</td></tr>`;
    } else {
      tbody.innerHTML = results
        .map((r) => {
          const isSkipped = "dilewati" in r;
          const itemsStr = isSkipped ? "-" : ((r.selected_names || []).join(", ") || "(tidak ada)");
          return `
            <tr>
              <td><strong>${esc(r.nama)}</strong></td>
              <td><span class="badge-chip ${esc(r.status_kind)}">${esc(r.status)}</span></td>
              <td class="num">${isSkipped ? "-" : fmtNum(r.value)}</td>
              <td class="num">${isSkipped ? "-" : fmtNum(r.cost)}</td>
              <td class="num">${isSkipped ? "-" : fmtNum(r.nodes)}</td>
              <td class="num">${isSkipped ? "-" : r.ms}</td>
              <td>${esc(itemsStr)}</td>
            </tr>
          `;
        })
        .join("");
    }

    renderTimeBarChart(results);
    renderGreedyRatioList(sc.items);
    renderGreedyFailureCards();
  }

  function renderTimeBarChart(results) {
    const box = $("algo-time-chart");
    const valid = results.filter((r) => "ms" in r);
    if (!valid.length) {
      box.innerHTML = `<p class="panel-sub">Tidak ada data waktu eksekusi untuk digambar.</p>`;
      return;
    }
    const maxMs = Math.max(...valid.map((r) => r.ms), 0.001);
    const barH = 32;
    const gap = 14;
    const height = valid.length * (barH + gap) + 20;
    const width = 460;
    const labelW = 145;
    const chartW = width - labelW - 70;

    const bars = valid
      .map((r, i) => {
        const y = 10 + i * (barH + gap);
        const w = Math.max(4, (r.ms / maxMs) * chartW);
        const color = r.status_kind === "suboptimal" ? "#B45309" : "#0369A1";
        return `
          <text x="4" y="${y + 20}" font-size="12" font-weight="600" fill="currentColor">${esc(r.nama)}</text>
          <rect x="${labelW}" y="${y + 4}" width="${w}" height="22" rx="6" fill="${color}" />
          <text x="${labelW + w + 8}" y="${y + 20}" font-size="12" font-weight="700" fill="currentColor">${r.ms} ms</text>
        `;
      })
      .join("");

    box.innerHTML = `
      <svg viewBox="0 0 ${width} ${height}" width="100%" role="img" aria-label="Grafik batang waktu eksekusi tiap algoritma dalam milidetik">
        ${bars}
      </svg>
    `;
  }

  function renderGreedyRatioList(items) {
    const box = $("greedy-ratio-list");
    if (!items.length) {
      box.innerHTML = `<p class="panel-sub">Belum ada item untuk diurutkan.</p>`;
      return;
    }
    const sorted = [...items].sort((a, b) => (b.ratio ?? 1e12) - (a.ratio ?? 1e12));
    box.innerHTML = sorted
      .slice(0, 8)
      .map((it, idx) => `
        <div class="mini-row">
          <span><strong>#${idx + 1} ${esc(it.name)}</strong> (c=${fmtNum(it.cost)}, v=${fmtNum(it.value)})</span>
          <strong>Rasio ${esc(it.ratio_text)}</strong>
        </div>
      `)
      .join("");
  }

  async function loadDpTable() {
    const sc = getActiveScenario();
    if (!sc) return;
    const wrap = $("dp-table-container");
    wrap.innerHTML = `<p class="panel-sub" style="padding:12px;">Menyusun tabel dp[i][c]...</p>`;
    try {
      const data = await apiJson("/api/dp-table", {
        method: "POST",
        body: JSON.stringify({ items: sc.items, budget: sc.budget }),
      });
      if (data.empty) {
        wrap.innerHTML = `<p class="panel-sub" style="padding:12px;">${esc(data.reason)}</p>`;
        return;
      }
      if (data.too_large) {
        wrap.innerHTML = `<p class="panel-sub" style="padding:12px;">${esc(data.message)}</p>`;
        return;
      }

      const traceSet = new Set(data.traceback_cells.map(([r, c]) => `${r}:${c}`));
      const chosenRows = new Set(data.chosen_indices.map((i) => i + 1));

      const headerCols = data.col_indices
        .map((c) => `<th>${fmtNum(c * data.scale)}</th>`)
        .join("");
      const bodyRows = data.table_subset
        .map((rowVals, rIdx) => {
          const cells = rowVals
            .map((val, cPos) => {
              const realCol = data.col_indices[cPos];
              const isTrace = traceSet.has(`${rIdx}:${realCol}`);
              let cls = val === -1 ? "is-unreach" : "";
              if (isTrace) {
                cls = chosenRows.has(rIdx) ? "is-chosen" : "is-trace";
              }
              return `<td class="${cls}">${val === -1 ? "-" : val}</td>`;
            })
            .join("");
          return `<tr><th>${esc(data.row_labels[rIdx])}</th>${cells}</tr>`;
        })
        .join("");

      const scaleNote = data.scale > 1
        ? `Biaya diskalakan dengan FPB = ${fmtNum(data.scale)} agar tabel muat di layar. `
        : "";
      const colNote = data.cols_compressed
        ? "Menampilkan kolom kapasitas representatif + jalur optimal."
        : "Menampilkan seluruh kolom kapasitas 0..anggaran.";

      wrap.innerHTML = `
        <div class="info-pill-bar" style="margin:10px;">
          ${scaleNote}${colNote} Nilai optimal = ${fmtNum(data.best_value)} pada biaya ${fmtNum(data.best_cost)}.
        </div>
        <table class="dp-matrix">
          <thead><tr><th>Item \\ Kapasitas</th>${headerCols}</tr></thead>
          <tbody>${bodyRows}</tbody>
        </table>
      `;
    } catch (err) {
      wrap.innerHTML = `<p class="panel-sub" style="padding:12px;">Gagal menyusun tabel DP: ${esc(err.message)}</p>`;
    }
  }

  function renderGreedyFailureCards() {
    const grid = $("greedy-cases-grid");
    const cases = (state.greedyFailure && state.greedyFailure.cases) || [];
    grid.innerHTML = cases
      .map((c) => `
        <article class="subcard">
          <div>
            <h4>${esc(c.judul)}</h4>
            <p>${esc(c.penjelasan)}</p>
          </div>
          <div>
            <div class="mini-row">
              <span>Greedy (${esc(c.greedy_items.join("+") || "-")})</span>
              <strong>${fmtNum(c.greedy_value)}</strong>
            </div>
            <div class="mini-row" style="margin-top:6px;">
              <span>Optimal DP (${esc(c.optimal_items.join("+") || "-")})</span>
              <strong>${fmtNum(c.optimal_value)}</strong>
            </div>
          </div>
          <button type="button" class="btn-secondary" data-load-scenario="${esc(c.scenario_id)}">
            Muat ke Perencana
          </button>
        </article>
      `)
      .join("");

    grid.querySelectorAll("[data-load-scenario]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        state.activeScenarioId = btn.getAttribute("data-load-scenario");
        renderScenarioSelect();
        await runSolve(true);
        navigate("dashboard");
      });
    });
  }

  // ---------------- Summary & Benchmark Page ----------------
  function renderSummaryPage() {
    const sc = getActiveScenario();
    const best = state.lastSolve && state.lastSolve.best;

    if (sc && best) {
      $("sum-opt-value").textContent = fmtNum(best.value);
      $("sum-opt-algo").textContent = `Metode: ${best.nama} (${best.selected_names.length} item terpilih)`;
      $("sum-used-cost").textContent = `${fmtNum(best.cost)} ${sc.unit}`;
      const pct = sc.budget > 0 ? ((best.cost / sc.budget) * 100).toFixed(1) : "0.0";
      $("sum-used-pct").textContent = `${pct}% dari anggaran ${fmtNum(sc.budget)} ${sc.unit} (Sisa ${fmtNum(sc.budget - best.cost)})`;
      renderBudgetDonutChart(best.selected || [], sc.budget, best.cost, sc.unit);
    } else {
      $("sum-opt-value").textContent = "-";
      $("sum-used-cost").textContent = "-";
      $("sum-used-pct").textContent = "Jalankan perhitungan terlebih dahulu.";
    }

    renderPruningBarChart();
    renderBenchmarkTable();
    renderPngGallery();
  }

  function renderBudgetDonutChart(selectedItems, budget, usedCost, unit) {
    const box = $("summary-donut-chart");
    if (budget <= 0 && usedCost <= 0) {
      box.innerHTML = `<p class="panel-sub">Anggaran bernilai 0 sehingga proporsi biaya belum dapat divisualisasikan.</p>`;
      return;
    }

    const totalBase = Math.max(budget, usedCost, 1);
    const remaining = Math.max(0, budget - usedCost);
    const palette = ["#0369A1", "#0284C7", "#0EA5E9", "#38BDF8", "#15803D", "#0D9488", "#6366F1"];

    const slices = selectedItems.map((it, idx) => ({
      label: it.name,
      value: it.cost,
      color: palette[idx % palette.length],
    }));
    if (remaining > 0) {
      slices.push({ label: "Sisa Anggaran", value: remaining, color: "#CBD5E1" });
    }

    const radius = 64;
    const cx = 90;
    const cy = 90;
    const circumference = 2 * Math.PI * radius;
    let offset = 0;

    const arcs = slices
      .filter((s) => s.value > 0)
      .map((s) => {
        const len = (s.value / totalBase) * circumference;
        const svgArc = `
          <circle
            cx="${cx}" cy="${cy}" r="${radius}"
            fill="transparent"
            stroke="${s.color}"
            stroke-width="26"
            stroke-dasharray="${len} ${circumference - len}"
            stroke-dashoffset="${-offset}"
            transform="rotate(-90 ${cx} ${cy})"
          />
        `;
        offset += len;
        return svgArc;
      })
      .join("");

    const pctUsed = budget > 0 ? Math.round((usedCost / budget) * 100) : 0;
    const legend = slices
      .slice(0, 8)
      .map((s) => `
        <span class="legend-item">
          <span class="legend-swatch" style="background:${s.color};"></span>
          <span>${esc(s.label)}: ${fmtNum(s.value)} ${esc(unit)}</span>
        </span>
      `)
      .join("");

    box.innerHTML = `
      <div style="display:flex; flex-wrap:wrap; align-items:center; gap:16px;">
        <svg width="180" height="180" viewBox="0 0 180 180" role="img" aria-label="Diagram donat proporsi biaya terpakai dan sisa anggaran">
          ${arcs}
          <text x="${cx}" y="${cy - 4}" text-anchor="middle" font-size="20" font-weight="700" fill="currentColor">${pctUsed}%</text>
          <text x="${cx}" y="${cy + 14}" text-anchor="middle" font-size="11" fill="currentColor">Terpakai</text>
        </svg>
        <div class="chart-legend" style="flex:1 1 180px;">${legend}</div>
      </div>
    `;
  }

  function renderPruningBarChart() {
    const box = $("summary-pruning-chart");
    const rows = (state.benchmark.tables && state.benchmark.tables.pemangkasan_bt_vs_bnb) || [];
    if (!rows.length) {
      box.innerHTML = `<p class="panel-sub">Data pemangkasan_bt_vs_bnb.csv belum tersedia.</p>`;
      return;
    }
    const sample = rows.slice(-5);
    const width = 460;
    const barH = 28;
    const gap = 14;
    const height = sample.length * (barH + gap) + 34;

    const bars = sample
      .map((r, idx) => {
        const y = 10 + idx * (barH + gap);
        const pBt = Number(r.pangkas_backtracking_persen || 0);
        const pBnb = Number(r.pangkas_bnb_persen || 0);
        const wBt = Math.max(4, (pBt / 100) * 260);
        const wBnb = Math.max(4, (pBnb / 100) * 260);
        return `
          <text x="4" y="${y + 18}" font-size="12" font-weight="700" fill="currentColor">n=${esc(r.n)}</text>
          <rect x="65" y="${y}" width="${wBt}" height="11" rx="4" fill="#0EA5E9" />
          <text x="${70 + wBt}" y="${y + 10}" font-size="10" fill="currentColor">BT ${pBt.toFixed(1)}%</text>
          <rect x="65" y="${y + 14}" width="${wBnb}" height="11" rx="4" fill="#0369A1" />
          <text x="${70 + wBnb}" y="${y + 24}" font-size="10" font-weight="700" fill="currentColor">B&amp;B ${pBnb.toFixed(2)}%</text>
        `;
      })
      .join("");

    box.innerHTML = `
      <svg viewBox="0 0 ${width} ${height}" width="100%" role="img" aria-label="Persentase node terpangkas Backtracking dibanding Branch and Bound">
        ${bars}
      </svg>
      <div class="chart-legend">
        <span class="legend-item"><span class="legend-swatch" style="background:#0EA5E9;"></span><span>Backtracking (% pangkas)</span></span>
        <span class="legend-item"><span class="legend-swatch" style="background:#0369A1;"></span><span>Branch and Bound (% pangkas)</span></span>
      </div>
    `;
  }

  function renderBenchmarkTable() {
    const key = $("bench-table-select").value;
    const rows = (state.benchmark.tables && state.benchmark.tables[key]) || [];
    const thead = $("bench-thead");
    const tbody = $("bench-tbody");

    if (!rows.length) {
      thead.innerHTML = "";
      tbody.innerHTML = `<tr><td>Berkas CSV ${esc(key)} kosong atau belum dibuat.</td></tr>`;
      return;
    }

    const cols = Object.keys(rows[0]);
    thead.innerHTML = `<tr>${cols.map((c) => `<th>${esc(c)}</th>`).join("")}</tr>`;
    tbody.innerHTML = rows
      .slice(0, 80)
      .map((r) => `<tr>${cols.map((c) => `<td>${esc(r[c])}</td>`).join("")}</tr>`)
      .join("");
  }

  function renderPngGallery() {
    const gallery = $("bench-png-gallery");
    const imgs = (state.benchmark && state.benchmark.images) || [];
    if (!imgs.length) {
      gallery.innerHTML = `<p class="panel-sub">Belum ada grafik PNG di benchmark/hasil/. Klik Jalankan Benchmark Cepat untuk membuatnya.</p>`;
      return;
    }
    gallery.innerHTML = imgs
      .map((im) => `
        <figure class="png-card" style="margin:0;">
          <h4>${esc(im.title)}</h4>
          <img src="${esc(im.url)}" alt="${esc(im.title)}" width="${im.width}" height="${im.height}" loading="lazy">
        </figure>
      `)
      .join("");
  }

  // ---------------- Profile, Team & Docs ----------------
  function renderProfilePage() {
    $("profile-avatar-badge").textContent = getInitials(state.userName);
    $("set-user-name").value = state.userName;
    $("set-bf-max").value = state.limits.bf_max_n;
    $("set-node-limit").value = state.limits.node_limit;
    $("set-dp-cells").value = state.limits.dp_max_cells;

    $("team-list").innerHTML = state.team
      .map((m) => `
        <div class="mini-row">
          <div>
            <strong>${esc(m.role)}: ${esc(m.name)}</strong>
            <div class="item-meta">${esc(m.files)}</div>
          </div>
        </div>
      `)
      .join("");
  }

  function renderMarkdownBasic(md) {
    const lines = String(md || "").split(/\r?\n/);
    let html = "";
    let inCode = false;
    let inList = false;

    for (const raw of lines) {
      if (raw.trim().startsWith("```")) {
        if (inList) { html += "</ul>"; inList = false; }
        html += inCode ? "</pre>" : "<pre>";
        inCode = !inCode;
        continue;
      }
      if (inCode) {
        html += `${esc(raw)}\n`;
        continue;
      }
      const line = raw.trim();
      if (!line) {
        if (inList) { html += "</ul>"; inList = false; }
        continue;
      }
      if (line.startsWith("### ")) {
        if (inList) { html += "</ul>"; inList = false; }
        html += `<h3>${esc(line.slice(4))}</h3>`;
      } else if (line.startsWith("## ")) {
        if (inList) { html += "</ul>"; inList = false; }
        html += `<h2>${esc(line.slice(3))}</h2>`;
      } else if (line.startsWith("# ")) {
        if (inList) { html += "</ul>"; inList = false; }
        html += `<h3>${esc(line.slice(2))}</h3>`;
      } else if (line.startsWith("- ") || line.startsWith("* ")) {
        if (!inList) { html += "<ul>"; inList = true; }
        html += `<li>${esc(line.slice(2))}</li>`;
      } else {
        if (inList) { html += "</ul>"; inList = false; }
        html += `<p>${esc(line)}</p>`;
      }
    }
    if (inList) html += "</ul>";
    if (inCode) html += "</pre>";
    return html;
  }

  async function loadDoc(slug) {
    const reader = $("docs-reader");
    reader.innerHTML = "<p>Memuat dokumen...</p>";
    try {
      const data = await apiJson(`/api/docs?slug=${encodeURIComponent(slug)}`);
      reader.innerHTML = renderMarkdownBasic(data.content);
    } catch (err) {
      reader.innerHTML = `<p>${esc(err.message)}</p>`;
    }
  }

  function downloadCsvFile(filename, csvText) {
    const blob = new Blob([csvText], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  // ---------------- Event Wiring & Bootstrap ----------------
  function bindEvents() {
    document.querySelectorAll("[data-nav]").forEach((el) => {
      el.addEventListener("click", (e) => {
        e.preventDefault();
        navigate(el.getAttribute("data-nav"));
      });
    });

    document.querySelectorAll("[data-goto]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = btn.getAttribute("data-goto");
        if (target === "add_item") {
          openAddItemForm(-1);
        } else {
          navigate(target);
        }
      });
    });

    $("rail-collapse-btn").addEventListener("click", () => {
      const shell = $("app-shell");
      const collapsed = shell.getAttribute("data-rail") === "collapsed";
      shell.setAttribute("data-rail", collapsed ? "expanded" : "collapsed");
      $("rail-collapse-btn").setAttribute("aria-expanded", String(collapsed));
    });

    $("theme-toggle-btn").addEventListener("click", toggleTheme);
    $("back-btn").addEventListener("click", () => navigate(state.prevPage || "dashboard"));
    $("goto-add-scenario-btn").addEventListener("click", () => navigate("add_scenario"));

    $("scenario-select").addEventListener("change", async (e) => {
      state.activeScenarioId = e.target.value;
      clearStatus();
      await runSolve(true);
    });

    $("run-solve-btn").addEventListener("click", async () => {
      const sc = getActiveScenario();
      if (!sc) return;
      const val = Number($("dashboard-budget-input").value);
      if (Number.isNaN(val) || val < 0 || !Number.isInteger(val)) {
        showStatus("Anggaran harus berupa bilangan bulat minimal 0.", "error");
        return;
      }
      sc.budget = val;
      await runSolve(true);
    });

    $("algo-rerun-btn").addEventListener("click", () => runSolve(true));

    $("download-plan-csv-btn").addEventListener("click", async () => {
      const best = state.lastSolve && state.lastSolve.best;
      if (!best || !best.selected || !best.selected.length) {
        showStatus("Belum ada item terpilih untuk diunduh.", "error");
        return;
      }
      const data = await apiJson("/api/export-csv", {
        method: "POST",
        body: JSON.stringify({ items: best.selected }),
      });
      downloadCsvFile("rencana_knapsack_optimal.csv", data.csv_text);
    });

    $("export-items-csv-btn").addEventListener("click", async () => {
      const sc = getActiveScenario();
      if (!sc || !sc.items.length) {
        showStatus("Dataset kosong, tidak ada item untuk diekspor.", "error");
        return;
      }
      const data = await apiJson("/api/export-csv", {
        method: "POST",
        body: JSON.stringify({ items: sc.items }),
      });
      downloadCsvFile("dataset_knapsack.csv", data.csv_text);
    });

    $("items-search-input").addEventListener("input", renderItemsPage);
    $("items-filter-select").addEventListener("change", renderItemsPage);
    $("items-sort-select").addEventListener("change", renderItemsPage);

    // Modal Dialog
    $("dialog-close-btn").addEventListener("click", closeItemDialog);
    $("item-detail-dialog").addEventListener("click", (e) => {
      if (e.target === $("item-detail-dialog")) closeItemDialog();
    });
    $("item-detail-dialog").addEventListener("cancel", () => {
      if (state.dialogReturnEl && document.contains(state.dialogReturnEl)) {
        setTimeout(() => state.dialogReturnEl.focus(), 0);
      }
    });
    $("dialog-delete-btn").addEventListener("click", async () => {
      const sc = getActiveScenario();
      if (!sc || state.dialogItemIndex < 0) return;
      const removed = sc.items.splice(state.dialogItemIndex, 1)[0];
      closeItemDialog();
      renderScenarioSelect();
      showStatus(`Item '${removed.name}' dihapus dari skenario.`, "ok");
      await runSolve(false);
    });
    $("dialog-edit-btn").addEventListener("click", () => {
      const idx = state.dialogItemIndex;
      closeItemDialog();
      openAddItemForm(idx);
    });

    // Add/Edit Item Form
    $("item-cost-input").addEventListener("input", updateRatioPreview);
    $("item-value-input").addEventListener("input", updateRatioPreview);
    $("cancel-add-item-btn").addEventListener("click", () => navigate(state.prevPage || "items"));
    $("add-item-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const sc = getActiveScenario();
      if (!sc) return;
      const name = $("item-name-input").value.trim();
      const cost = Number($("item-cost-input").value);
      const value = Number($("item-value-input").value);
      if (!name || !Number.isInteger(cost) || cost < 0 || !Number.isInteger(value) || value < 0) {
        showStatus("Nama wajib diisi, biaya dan nilai harus bilangan bulat minimal 0.", "error");
        return;
      }
      const ratioText = cost === 0 ? (value > 0 ? "Tak hingga" : "0") : (value / cost).toFixed(2);
      const itemObj = {
        name,
        cost,
        value,
        ratio: cost === 0 ? null : Number((value / cost).toFixed(4)),
        ratio_text: ratioText,
      };
      const editIdx = Number($("edit-item-index").value);
      if (editIdx >= 0 && editIdx < sc.items.length) {
        sc.items[editIdx] = itemObj;
        showStatus(`Perubahan pada '${name}' disimpan.`, "ok");
      } else {
        sc.items.push(itemObj);
        showStatus(`Item '${name}' ditambahkan ke ${sc.name}.`, "ok");
      }
      renderScenarioSelect();
      await runSolve(false);
      navigate("items");
    });

    // Add Scenario Form
    $("add-scenario-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const name = $("scenario-name-input").value.trim();
      const unit = $("scenario-unit-input").value.trim() || "unit";
      const budget = Number($("scenario-budget-input").value);
      const tpl = $("scenario-template-select").value;
      if (!name || !Number.isInteger(budget) || budget < 0) {
        showStatus("Nama skenario dan anggaran bulat minimal 0 wajib diisi.", "error");
        return;
      }
      let seedItems = [];
      if (tpl === "kampus") {
        const src = state.scenarios.find((s) => s.id === "studi-kampus");
        seedItems = src ? JSON.parse(JSON.stringify(src.items)) : [];
      } else if (tpl === "contoh") {
        const src = state.scenarios.find((s) => s.id === "contoh-kecil");
        seedItems = src ? JSON.parse(JSON.stringify(src.items)) : [];
      }
      const newId = `custom-${Date.now()}`;
      state.scenarios.push({
        id: newId,
        name,
        source: "Skenario Kustom Pengguna",
        unit,
        budget,
        description: `Skenario buatan pengguna (${seedItems.length} item awal).`,
        items: seedItems,
      });
      state.activeScenarioId = newId;
      $("add-scenario-form").reset();
      renderScenarioSelect();
      showStatus(`Skenario '${name}' berhasil dibuat.`, "ok");
      await runSolve(false);
      navigate("dashboard");
    });

    // CSV Upload
    $("csv-file-input").addEventListener("change", async (e) => {
      const file = e.target.files && e.target.files[0];
      if (!file) return;
      const text = await file.text();
      $("csv-text-input").value = text;
    });

    $("apply-csv-btn").addEventListener("click", async () => {
      const sc = getActiveScenario();
      if (!sc) return;
      const csvText = $("csv-text-input").value;
      try {
        const data = await apiJson("/api/parse-csv", {
          method: "POST",
          body: JSON.stringify({ csv_text: csvText }),
        });
        sc.items = data.items;
        const customBudget = $("csv-budget-input").value.trim();
        if (customBudget !== "") {
          sc.budget = Number(customBudget);
        } else {
          sc.budget = Math.floor(data.items.reduce((acc, it) => acc + it.cost, 0) / 2);
        }
        sc.source = "Unggahan CSV";
        renderScenarioSelect();
        showStatus(`Berhasil memuat ${data.items.length} item dari CSV.`, "ok");
        await runSolve(false);
        renderItemsPage();
      } catch (err) {
        showStatus(err.message, "error");
      }
    });

    // Random Data Generator
    $("generator-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const sc = getActiveScenario();
      if (!sc) return;
      try {
        const data = await apiJson("/api/generate", {
          method: "POST",
          body: JSON.stringify({
            n: Number($("gen-n").value),
            seed: Number($("gen-seed").value),
            ratio: Number($("gen-ratio").value),
            cost_min: 1,
            cost_max: Number($("gen-cost-max").value),
            val_min: 1,
            val_max: 200,
          }),
        });
        sc.items = data.items;
        sc.budget = data.budget;
        sc.source = `data/generator.py (n=${$("gen-n").value}, seed=${$("gen-seed").value})`;
        renderScenarioSelect();
        showStatus(`Dataset acak ${data.items.length} item (anggaran ${data.budget}) berhasil dibuat.`, "ok");
        await runSolve(false);
        renderItemsPage();
      } catch (err) {
        showStatus(err.message, "error");
      }
    });

    // DP Table & Greedy Stats
    $("load-dp-table-btn").addEventListener("click", loadDpTable);
    $("greedy-stats-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const resBox = $("greedy-stats-result");
      resBox.classList.remove("is-hidden");
      resBox.innerHTML = `<div class="stat-mini-card"><span>Menghitung simulasi...</span><strong>...</strong></div>`;
      try {
        const data = await apiJson("/api/greedy-stats", {
          method: "POST",
          body: JSON.stringify({
            n: Number($("gs-n").value),
            trials: Number($("gs-trials").value),
            seed: Number($("gs-seed").value),
            ratio: Number($("gs-ratio").value),
          }),
        });
        resBox.innerHTML = `
          <div class="stat-mini-card"><span>Persentase Tepat Optimal (${data.trials} uji)</span><strong>${data.persen_optimal}%</strong></div>
          <div class="stat-mini-card"><span>Rata-rata Rasio terhadap DP</span><strong>${data.rata_rata_rasio_persen}%</strong></div>
          <div class="stat-mini-card"><span>Rasio Terburuk</span><strong>${data.rasio_terburuk_persen}%</strong></div>
        `;
      } catch (err) {
        resBox.innerHTML = `<div class="stat-mini-card"><span>Gagal</span><strong>${esc(err.message)}</strong></div>`;
      }
    });

    // Benchmark Table & Live Runner
    $("bench-table-select").addEventListener("change", renderBenchmarkTable);
    $("bench-run-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const logBox = $("bench-run-log");
      const btn = $("bench-run-btn");
      btn.disabled = true;
      logBox.className = "status-banner is-info";
      logBox.textContent = "Menjalankan benchmark/runner.py dan membuat grafik PNG...";
      try {
        const sizes = $("bench-sizes").value
          .split(",")
          .map((x) => Number(x.trim()))
          .filter((x) => !Number.isNaN(x) && x > 0);
        const data = await apiJson("/api/benchmark/run", {
          method: "POST",
          body: JSON.stringify({
            sizes,
            repeats: Number($("bench-repeats").value),
            bf_max_n: Number($("bench-bf-max").value),
            plot: true,
          }),
        });
        state.benchmark = data.benchmark;
        logBox.className = "status-banner is-ok";
        logBox.textContent = `Benchmark selesai (${data.logs.length} langkah tercatat). Batas praktis Brute Force: n = ${data.batas_n ?? "belum terlampaui"}.`;
        renderSummaryPage();
      } catch (err) {
        logBox.className = "status-banner is-error";
        logBox.textContent = err.message;
      } finally {
        btn.disabled = false;
      }
    });

    // Settings & Docs
    $("settings-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      state.userName = $("set-user-name").value.trim() || "Kelompok 05";
      state.limits.bf_max_n = Number($("set-bf-max").value) || 25;
      state.limits.node_limit = Number($("set-node-limit").value) || 5000000;
      state.limits.dp_max_cells = Number($("set-dp-cells").value) || 20000000;
      renderDashboard();
      renderProfilePage();
      showStatus("Pengaturan pengguna dan batas algoritma disimpan.", "ok");
      await runSolve(false);
    });

    $("docs-select").addEventListener("change", (e) => loadDoc(e.target.value));
    window.addEventListener("hashchange", () => {
      const h = window.location.hash.replace(/^#/, "");
      if (h) navigate(h, false);
    });
  }

  async function bootstrap() {
    applyTheme(localStorage.getItem("kp_theme") || "light");
    showStatus("Memuat data skenario, algoritma, dan hasil benchmark...", "info");
    bindEvents();

    try {
      const data = await apiJson("/api/bootstrap");
      state.scenarios = data.scenarios || [];
      state.activeScenarioId = state.scenarios[0] ? state.scenarios[0].id : "";
      state.algorithms = data.algorithms || [];
      state.limits = data.limits || state.limits;
      state.greedyFailure = data.greedy_failure || { cases: [] };
      state.benchmark = data.benchmark || { tables: {}, images: [] };
      state.docs = data.docs || [];
      state.team = data.team || [];

      renderScenarioSelect();
      renderAlgoCheckboxes();

      const docsSel = $("docs-select");
      docsSel.innerHTML = state.docs
        .filter((d) => d.exists)
        .map((d) => `<option value="${esc(d.slug)}">${esc(d.title)}</option>`)
        .join("");
      if (docsSel.value) {
        loadDoc(docsSel.value);
      }

      clearStatus();
      await runSolve(false);

      const initialHash = window.location.hash.replace(/^#/, "");
      if (initialHash && PAGE_TITLES[initialHash]) {
        navigate(initialHash, false);
      }
    } catch (err) {
      showStatus(`Gagal memuat aplikasi: ${err.message}`, "error");
    }
  }

  document.addEventListener("DOMContentLoaded", bootstrap);
})();
