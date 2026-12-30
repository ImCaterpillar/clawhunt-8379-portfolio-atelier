(function () {
  "use strict";
  const DATA = (window.PORTFOLIO_DATA || []).slice();
  const LS_FAV = "syb_shortlist_v1";
  const LS_THEME = "syb_theme_v1";
  const state = { category: "all", year: "all", tag: null, search: "", sort: "year-desc", favs: loadJSON(LS_FAV, []), activeId: null, lastFocus: null };
  let audioCtx = null, osc = null, gainNode = null;

  function loadJSON(k, fallback) { try { const v = JSON.parse(localStorage.getItem(k)); return Array.isArray(v) ? v : fallback; } catch (e) { return fallback; } }
  function saveFavs() { try { localStorage.setItem(LS_FAV, JSON.stringify(state.favs)); } catch (e) {} }
  function escapeHtml(s) { return String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }

  function artworkSVG(p, big) {
    const [c1, c2, c3] = p.palette;
    const s = p.seed;
    const h = big ? 360 : 300, w = 480;
    let waves = "";
    for (let i = 0; i < 7; i++) {
      const y = 42 + i * 38;
      const amp = 12 + ((s * (i + 3)) % 26);
      let d = `M 0 ${y} `;
      for (let x = 0; x <= w; x += 24) {
        const yy = y + Math.sin((x + s * 9 + i * 31) / (26 + (s % 19))) * amp;
        d += `L ${x} ${yy.toFixed(1)} `;
      }
      waves += `<path d="${d}" fill="none" stroke="${i % 2 ? c1 : c3}" stroke-width="${i % 3 === 0 ? 2.4 : 1.2}" opacity="${0.35 + i * 0.09}"/>`;
    }
    const cx = 80 + (s * 13) % 300, cy = 70 + (s * 7) % 150, r = 32 + s % 42;
    return `<svg class="card-art" viewBox="0 0 ${w} ${h}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${escapeHtml(p.title)}声纹视觉">
      <rect width="${w}" height="${h}" fill="${c2}"/>
      <circle cx="${cx}" cy="${cy}" r="${r}" fill="${c1}" opacity="0.88"/>
      <circle cx="${cx}" cy="${cy}" r="${r * 0.58}" fill="none" stroke="${c3}" stroke-width="2"/>
      ${waves}
      <text x="22" y="${h - 20}" fill="${c3}" font-family="monospace" font-size="12" opacity="0.85">${p.year} · ${escapeHtml(p.category)}</text>
    </svg>`;
  }

  function initTheme() {
    let saved = null;
    try { saved = localStorage.getItem(LS_THEME); } catch (e) {}
    const t = saved === "light" || saved === "dark" ? saved : "dark";
    document.documentElement.setAttribute("data-theme", t);
  }

  function filteredProjects() {
    let list = DATA.filter(p => {
      if (state.category !== "all" && p.category !== state.category) return false;
      if (state.year !== "all" && String(p.year) !== String(state.year)) return false;
      if (state.tag && !(p.tags || []).includes(state.tag)) return false;
      if (state.search) {
        const hay = [p.title, p.en, p.venue, p.materials, p.summary, (p.tags || []).join(" ")].join(" ").toLowerCase();
        if (!hay.includes(state.search.toLowerCase())) return false;
      }
      return true;
    });
    list.sort((a, b) => {
      if (state.sort === "year-asc") return a.year - b.year || a.id.localeCompare(b.id);
      if (state.sort === "title") return a.en.localeCompare(b.en);
      return b.year - a.year || a.id.localeCompare(b.id);
    });
    return list;
  }

  function renderTags() {
    const counts = {};
    DATA.forEach(p => p.tags.forEach(t => counts[t] = (counts[t] || 0) + 1));
    const top = Object.entries(counts).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, 8);
    document.getElementById("active-tags").innerHTML = top.map(([t, n]) =>
      `<button type="button" class="tag-btn" data-tag="${escapeHtml(t)}" aria-pressed="${state.tag === t}"># ${escapeHtml(t)} (${n})</button>`
    ).join("");
  }

  function renderGrid() {
    const list = filteredProjects();
    const grid = document.getElementById("project-grid");
    grid.dataset.count = String(list.length);
    document.getElementById("result-count").textContent = `显示 ${list.length} / ${DATA.length} 件作品`;
    document.getElementById("empty-state").hidden = list.length !== 0;
    grid.innerHTML = list.map(p => `
      <article class="project-card" data-project-id="${p.id}" data-year="${p.year}" data-category="${escapeHtml(p.category)}">
        <button type="button" class="card-art-btn" data-open="${p.id}" aria-label="查看《${escapeHtml(p.title)}》详情">
          ${artworkSVG(p)}
        </button>
        <div class="card-body">
          <div class="card-top"><span>${escapeHtml(p.category)}</span><span>${p.year} · ${escapeHtml(p.duration)}</span></div>
          <h3 class="card-title">${escapeHtml(p.title)}</h3>
          <p class="card-en">${escapeHtml(p.en)}</p>
          <p class="card-venue">展出于：${escapeHtml(p.venue)}</p>
          <div class="card-foot">
            <button type="button" class="card-detail-btn" data-open="${p.id}">查看作品档案 →</button>
            <button type="button" class="fav-btn" data-fav="${p.id}" aria-pressed="${state.favs.includes(p.id)}" aria-label="收藏 ${escapeHtml(p.title)}">${state.favs.includes(p.id) ? "★" : "☆"}</button>
          </div>
        </div>
      </article>`).join("");
    renderShortlist();
  }

  function toggleFav(id) {
    if (state.favs.includes(id)) state.favs = state.favs.filter(x => x !== id);
    else state.favs.push(id);
    saveFavs();
    document.getElementById("shortlist-count").textContent = String(state.favs.length);
    renderGrid();
    if (state.activeId) syncDrawerFav();
  }

  function renderShortlist() {
    document.getElementById("shortlist-count").textContent = String(state.favs.length);
    const items = state.favs.map(id => DATA.find(p => p.id === id)).filter(Boolean);
    document.getElementById("shortlist-items").innerHTML = items.length
      ? items.map(p => `<li><span>${escapeHtml(p.title)} <small>(${p.year})</small></span><button type="button" class="ghost-btn" data-fav="${p.id}">移除</button></li>`).join("")
      : `<li style="color:var(--muted)">暂无收藏作品，点击卡片 ☆ 添加。</li>`;
  }

  function syncDrawerFav() {
    const on = state.favs.includes(state.activeId);
    const btn = document.getElementById("drawer-fav");
    btn.textContent = on ? "★ 已在短名单（点击移除）" : "加入短名单";
    btn.setAttribute("aria-pressed", String(on));
  }

  function openProject(id) {
    const p = DATA.find(x => x.id === id);
    if (!p) return;
    state.activeId = id;
    state.lastFocus = document.activeElement;
    document.getElementById("drawer-meta").textContent = `${p.category} · ${p.year} · ${p.duration}`;
    document.getElementById("drawer-art").innerHTML = artworkSVG(p, true);
    document.getElementById("drawer-title").textContent = p.title;
    document.getElementById("drawer-en").textContent = p.en;
    document.getElementById("drawer-summary").textContent = p.summary;
    document.getElementById("drawer-facts").innerHTML = `
      <div><dt>展出机构</dt><dd>${escapeHtml(p.venue)}</dd></div>
      <div><dt>主要材质</dt><dd>${escapeHtml(p.materials)}</dd></div>`;
    document.getElementById("drawer-specs-table").innerHTML = Object.entries(p.specs).map(([k, v]) => `<tr><td>${escapeHtml(k)}</td><td>${escapeHtml(v)}</td></tr>`).join("");
    document.getElementById("drawer-backdrop").hidden = false;
    const drawer = document.getElementById("project-drawer");
    drawer.hidden = false;
    syncDrawerFav();
    stopAudio();
    drawer.setAttribute("data-open", "true");
    document.getElementById("drawer-close").focus();
    document.body.dataset.drawerOpen = p.id;
  }

  function closeProject() {
    const drawer = document.getElementById("project-drawer");
    if (drawer.hidden) return;
    drawer.hidden = true;
    drawer.removeAttribute("data-open");
    document.getElementById("drawer-backdrop").hidden = true;
    delete document.body.dataset.drawerOpen;
    stopAudio();
    if (state.lastFocus && state.lastFocus.focus) state.lastFocus.focus();
    state.activeId = null;
  }

  function startAudio(seed) {
    try {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return;
      audioCtx = audioCtx || new AC();
      stopAudio();
      osc = audioCtx.createOscillator();
      gainNode = audioCtx.createGain();
      osc.type = seed % 2 ? "sine" : "triangle";
      osc.frequency.value = 110 + (seed % 7) * 36;
      gainNode.gain.value = 0.035;
      osc.connect(gainNode).connect(audioCtx.destination);
      osc.start();
      document.getElementById("drawer-play").setAttribute("aria-pressed", "true");
      document.getElementById("drawer-play").textContent = "■ 停止试听";
      document.getElementById("audio-status").textContent = `正在以 Web Audio 合成基频 ${osc.frequency.value} Hz 声纹（原创实时合成）`;
    } catch (e) {
      document.getElementById("audio-status").textContent = "当前浏览器不支持 Web Audio 音频预览。";
    }
  }

  function stopAudio() {
    if (osc) { try { osc.stop(); osc.disconnect(); } catch (e) {} osc = null; }
    document.getElementById("drawer-play").setAttribute("aria-pressed", "false");
    document.getElementById("drawer-play").textContent = "▶ 试听声纹";
    document.getElementById("audio-status").textContent = "";
  }

  function resetFilters() {
    state.category = "all"; state.year = "all"; state.tag = null; state.search = ""; state.sort = "year-desc";
    document.getElementById("search-input").value = "";
    document.getElementById("year-select").value = "all";
    document.getElementById("sort-select").value = "year-desc";
    document.querySelectorAll("#category-filters .chip").forEach(b => {
      const on = b.dataset.category === "all";
      b.classList.toggle("active", on); b.setAttribute("aria-pressed", String(on));
    });
    renderTags(); renderGrid();
  }

  function bindEvents() {
    document.getElementById("theme-toggle").addEventListener("click", () => {
      const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      try { localStorage.setItem(LS_THEME, next); } catch (e) {}
    });
    document.getElementById("menu-toggle").addEventListener("click", (e) => {
      const nav = document.getElementById("main-nav");
      const open = nav.classList.toggle("open");
      e.currentTarget.setAttribute("aria-expanded", String(open));
    });
    document.querySelectorAll("#main-nav a").forEach(a => a.addEventListener("click", () => {
      document.getElementById("main-nav").classList.remove("open");
      document.getElementById("menu-toggle").setAttribute("aria-expanded", "false");
    }));
    document.getElementById("category-filters").addEventListener("click", (e) => {
      const b = e.target.closest("[data-category]"); if (!b) return;
      state.category = b.dataset.category;
      document.querySelectorAll("#category-filters .chip").forEach(x => {
        const on = x === b; x.classList.toggle("active", on); x.setAttribute("aria-pressed", String(on));
      });
      renderGrid();
    });
    document.getElementById("search-input").addEventListener("input", e => { state.search = e.target.value.trim(); renderGrid(); });
    document.getElementById("year-select").addEventListener("change", e => { state.year = e.target.value; renderGrid(); });
    document.getElementById("sort-select").addEventListener("change", e => { state.sort = e.target.value; renderGrid(); });
    document.getElementById("reset-filters").addEventListener("click", resetFilters);
    document.getElementById("empty-reset").addEventListener("click", resetFilters);
    document.getElementById("active-tags").addEventListener("click", e => {
      const b = e.target.closest("[data-tag]"); if (!b) return;
      state.tag = state.tag === b.dataset.tag ? null : b.dataset.tag;
      renderTags(); renderGrid();
    });
    document.body.addEventListener("click", e => {
      const openBtn = e.target.closest("[data-open]");
      if (openBtn) { openProject(openBtn.dataset.open); return; }
      const favBtn = e.target.closest("[data-fav]");
      if (favBtn) { toggleFav(favBtn.dataset.fav); }
    });
    document.getElementById("drawer-close").addEventListener("click", closeProject);
    document.getElementById("drawer-backdrop").addEventListener("click", closeProject);
    document.getElementById("drawer-fav").addEventListener("click", () => state.activeId && toggleFav(state.activeId));
    document.getElementById("drawer-play").addEventListener("click", () => {
      if (osc) stopAudio();
      else { const p = DATA.find(x => x.id === state.activeId); if (p) startAudio(p.seed); }
    });
    document.addEventListener("keydown", e => {
      if (e.key === "Escape") {
        closeProject();
        document.getElementById("shortlist-panel").hidden = true;
      }
      if (e.key === "Tab" && !document.getElementById("project-drawer").hidden) {
        const d = document.getElementById("project-drawer");
        const focusables = Array.from(d.querySelectorAll("button, [href], input, [tabindex]:not([tabindex='-1'])"));
        if (!focusables.length) return;
        const first = focusables[0], last = focusables[focusables.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    });
    const panel = document.getElementById("shortlist-panel");
    document.getElementById("shortlist-btn").addEventListener("click", () => { renderShortlist(); panel.hidden = !panel.hidden; });
    document.getElementById("shortlist-close").addEventListener("click", () => { panel.hidden = true; });
    document.getElementById("shortlist-clear").addEventListener("click", () => { state.favs = []; saveFavs(); renderGrid(); });

    document.getElementById("contact-form").addEventListener("submit", e => {
      e.preventDefault();
      const name = document.getElementById("cf-name").value.trim();
      const email = document.getElementById("cf-email").value.trim();
      const msg = document.getElementById("cf-message").value.trim();
      let ok = true;
      document.getElementById("err-name").textContent = name.length >= 2 ? "" : "请填写至少 2 个字符的联系人姓名。"; if (name.length < 2) ok = false;
      const emailOk = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
      document.getElementById("err-email").textContent = emailOk ? "" : "请填写有效的电子邮箱地址。"; if (!emailOk) ok = false;
      document.getElementById("err-message").textContent = msg.length >= 12 ? "" : "项目简述需不少于 12 个字（当前 " + msg.length + " 字）。"; if (msg.length < 12) ok = false;
      const status = document.getElementById("form-status");
      if (!ok) { status.textContent = ""; status.dataset.state = "error"; return; }
      const code = "SYB-" + String(1000 + (name.length * 37 + msg.length * 11) % 8999);
      status.dataset.state = "success";
      status.textContent = `已收到委托意向，预约编号：${code}。我们会在 3 个工作日内回复（演示环境本地确认）。`;
      document.getElementById("contact-form").reset();
    });
  }

  initTheme();
  document.getElementById("stat-total").textContent = String(DATA.length);
  document.getElementById("stat-venues").textContent = String(DATA.reduce((acc, p) => acc + Number(p.specs["巡展城市"] || 0), 0));
  renderTags();
  renderGrid();
  bindEvents();
})();
