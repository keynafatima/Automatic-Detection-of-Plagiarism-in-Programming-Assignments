(() => {
  const $ = (s) => document.querySelector(s);
  const views = ["upload", "loading", "results", "compare"];
  const LEVEL = { high: "Tinggi", review: "Perlu dicek", low: "Aman" };

  let picked = [];
  let result = null;
  let filter = "flag";
  let resultsScroll = 0;

  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const pct = (v) => Math.round(Math.max(0, v) * 100) + "%";
  const sim = (p) => Math.max(p.score, Math.min(p.coverage[0], p.coverage[1]));

  function show(name) {
    views.forEach((v) => ($("#view-" + v).hidden = v !== name));
    window.scrollTo(0, 0);
  }

  /* ---------- upload ---------- */
  const drop = $("#drop");
  const input = $("#file-input");

  function addFiles(list) {
    $("#upload-error").hidden = true;
    for (const f of list) {
      const n = f.name.toLowerCase();
      if (!n.endsWith(".py") && !n.endsWith(".zip")) continue;
      if (picked.some((p) => p.name === f.name && p.size === f.size)) continue;
      picked.push(f);
    }
    renderPicked();
  }

  function renderPicked() {
    const box = $("#picked");
    box.hidden = picked.length === 0;
    $("#run").disabled = picked.length === 0;
    $("#run").textContent = picked.length ? `Periksa ${picked.length} file` : "Periksa";
    $("#picked-count").textContent = `${picked.length} file dipilih`;
    $("#picked-list").innerHTML = picked
      .map((f, i) => `<li><span title="${esc(f.name)}">${esc(f.name)}</span><button type="button" data-i="${i}" aria-label="Hapus ${esc(f.name)}">×</button></li>`)
      .join("");
  }

  input.addEventListener("change", () => { addFiles(input.files); input.value = ""; });
  ["dragenter", "dragover"].forEach((e) => drop.addEventListener(e, (ev) => { ev.preventDefault(); drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach((e) => drop.addEventListener(e, () => drop.classList.remove("over")));
  drop.addEventListener("drop", async (ev) => {
    ev.preventDefault();
    const items = [...(ev.dataTransfer.items || [])].map((it) => it.webkitGetAsEntry && it.webkitGetAsEntry()).filter(Boolean);
    if (items.length && items.some((e) => e.isDirectory)) {
      addFiles(await readEntries(items));
    } else {
      addFiles(ev.dataTransfer.files);
    }
  });

  // Mendukung drag satu folder berisi tugas.
  async function readEntries(entries) {
    const out = [];
    async function walk(entry) {
      if (entry.isFile) {
        out.push(await new Promise((res, rej) => entry.file(res, rej)));
      } else if (entry.isDirectory) {
        const reader = entry.createReader();
        let batch;
        do {
          batch = await new Promise((res, rej) => reader.readEntries(res, rej));
          for (const e of batch) await walk(e);
        } while (batch.length);
      }
    }
    for (const e of entries) await walk(e);
    return out;
  }

  $("#picked-list").addEventListener("click", (e) => {
    const i = e.target.dataset.i;
    if (i !== undefined) { picked.splice(+i, 1); renderPicked(); }
  });
  $("#clear-files").addEventListener("click", () => { picked = []; renderPicked(); });

  async function run(request, label) {
    $("#loading-text").textContent = label;
    show("loading");
    try {
      const res = await request();
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Terjadi kesalahan.");
      result = data;
      filter = result.pairs.some((p) => p.level !== "low") ? "flag" : "all";
      $("#search").value = "";
      renderResults();
      history.replaceState(null, "", "#hasil");
      show("results");
    } catch (err) {
      show("upload");
      const box = $("#upload-error");
      box.textContent = err.message === "Failed to fetch" ? "Server tidak bisa dihubungi. Pastikan aplikasi masih berjalan." : err.message;
      box.hidden = false;
    }
  }

  $("#run").addEventListener("click", () => {
    const fd = new FormData();
    picked.forEach((f) => fd.append("files", f, f.name));
    run(() => fetch("/api/analyze", { method: "POST", body: fd }), `Memeriksa ${picked.length} file…`);
  });
  $("#run-example").addEventListener("click", () =>
    run(() => fetch("/api/example", { method: "POST" }), "Memeriksa file contoh…"));

  /* ---------- hasil ---------- */
  const name = (i) => result.files[i].name;

  function renderResults() {
    const pairs = result.pairs;
    const nHigh = pairs.filter((p) => p.level === "high").length;
    const nReview = pairs.filter((p) => p.level === "review").length;
    const nFiles = result.files.length;

    if (nHigh + nReview === 0) {
      $("#headline").textContent = "Tidak ada pasangan yang mencurigakan";
    } else {
      $("#headline").textContent = `${nHigh + nReview} pasangan perlu perhatian`;
    }
    const parts = [`${nFiles} file, ${pairs.length} pasangan diperiksa.`];
    if (nHigh) parts.push(`${nHigh} kemiripan tinggi`);
    if (nReview) parts.push(`${nReview} perlu dicek`);
    $("#subline").textContent = parts.length > 1 ? `${parts[0]} ${parts.slice(1).join(", ")}.` : parts[0];

    $("#groups").innerHTML = result.groups
      .map((g, k) => `<div class="group"><span class="group-label">Kelompok ${k + 1}</span><span class="group-files">${g.map((i) => `<span>${esc(name(i))}</span>`).join("")}</span></div>`)
      .join("");

    $("#n-flag").textContent = nHigh + nReview;
    $("#n-all").textContent = pairs.length;
    renderTable();
  }

  function renderTable() {
    document.querySelectorAll("#filter button").forEach((b) => b.classList.toggle("on", b.dataset.f === filter));
    const isMatrix = filter === "matrix";
    $("#pairs").hidden = isMatrix;
    $("#matrix").hidden = !isMatrix;
    $("#search").hidden = isMatrix;
    if (isMatrix) { $("#pairs-empty").hidden = true; renderMatrix(); return; }

    const q = $("#search").value.trim().toLowerCase();
    const rows = result.pairs.filter((p) =>
      (filter === "all" || p.level !== "low") &&
      (!q || name(p.a).toLowerCase().includes(q) || name(p.b).toLowerCase().includes(q)));

    $("#pairs tbody").innerHTML = rows.map((p) => `
      <tr class="${p.level}" data-a="${p.a}" data-b="${p.b}" tabindex="0">
        <td class="pair-names">${esc(name(p.a))}<span class="sep">dan</span>${esc(name(p.b))}</td>
        <td class="num"><span class="score"><span class="score-bar"><i style="width:${pct(sim(p))}"></i></span><span class="pv">${pct(sim(p))}</span></span></td>
        <td class="num cov">${pct(p.coverage[0])} · ${pct(p.coverage[1])}</td>
        <td><span class="badge ${p.level}">${LEVEL[p.level]}</span></td>
      </tr>`).join("");

    const empty = $("#pairs-empty");
    empty.hidden = rows.length > 0;
    $("#pairs").hidden = rows.length === 0;
    empty.textContent = q ? "Tidak ada pasangan dengan nama file itu." : "Tidak ada pasangan yang perlu diperhatikan.";
  }

  function pairOf(a, b) {
    const [x, y] = a < b ? [a, b] : [b, a];
    return result.pairs.find((p) => p.a === x && p.b === y);
  }

  function cellColor(p) {
    const s = Math.max(0, p.sim ?? sim(p));
    if (p.level === "high") return `rgba(180,35,24,${0.55 + 0.45 * s})`;
    if (p.level === "review") return `rgba(214,148,26,${0.45 + 0.4 * s})`;
    return `rgba(109,106,99,${0.04 + 0.3 * s})`;
  }

  function renderMatrix() {
    const n = result.files.length;
    let html = `<table class="matrix"><thead><tr><th></th>`;
    for (let j = 0; j < n; j++) html += `<th><div title="${esc(name(j))}">${esc(name(j))}</div></th>`;
    html += `</tr></thead><tbody>`;
    for (let i = 0; i < n; i++) {
      html += `<tr><th title="${esc(name(i))}">${esc(name(i))}</th>`;
      for (let j = 0; j < n; j++) {
        if (i === j) { html += `<td class="self"></td>`; continue; }
        const p = pairOf(i, j);
        html += `<td data-a="${p.a}" data-b="${p.b}" style="background:${cellColor(p)}" title="${esc(name(i))} dan ${esc(name(j))}: ${pct(sim(p))} (${LEVEL[p.level]})">${Math.round(Math.max(0, sim(p)) * 100)}</td>`;
      }
      html += `</tr>`;
    }
    html += `</tbody></table>
      <div class="matrix-legend">
        <span><i style="background:${cellColor({ level: "high", sim: 1 })}"></i>Tinggi</span>
        <span><i style="background:${cellColor({ level: "review", sim: 0.85 })}"></i>Perlu dicek</span>
        <span><i style="background:${cellColor({ level: "low", sim: 0.4 })}"></i>Aman</span>
        <span>Klik kotak untuk membandingkan.</span>
      </div>`;
    $("#matrix").innerHTML = html;
  }

  $("#filter").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (b) { filter = b.dataset.f; renderTable(); }
  });
  $("#search").addEventListener("input", renderTable);

  function openFromEvent(e) {
    const el = e.target.closest("[data-a]");
    if (!el) return;
    resultsScroll = window.scrollY;
    location.hash = `#banding-${el.dataset.a}-${el.dataset.b}`;
  }
  $("#pairs").addEventListener("click", openFromEvent);
  $("#pairs").addEventListener("keydown", (e) => { if (e.key === "Enter") openFromEvent(e); });
  $("#matrix").addEventListener("click", openFromEvent);

  $("#restart").addEventListener("click", () => {
    result = null; picked = []; renderPicked();
    history.replaceState(null, "", "/");
    show("upload");
  });

  $("#export").addEventListener("click", () => {
    const head = ["file_a", "file_b", "kemiripan_persen", "skor_file_persen", "bagian_sama_a_persen", "bagian_sama_b_persen", "status"];
    const q = (s) => `"${String(s).replace(/"/g, '""')}"`;
    const lines = [head.join(",")].concat(result.pairs.map((p) => [
      q(name(p.a)), q(name(p.b)),
      Math.round(Math.max(0, sim(p)) * 100),
      Math.round(Math.max(0, p.score) * 100),
      Math.round(p.coverage[0] * 100), Math.round(p.coverage[1] * 100),
      q(LEVEL[p.level]),
    ].join(",")));
    const blob = new Blob(["﻿" + lines.join("\n")], { type: "text/csv;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "hasil_kemiripan.csv";
    a.click();
    URL.revokeObjectURL(a.href);
  });

  /* ---------- bandingkan ---------- */
  const KW = "def|class|return|if|elif|else|for|while|in|not|and|or|import|from|as|with|try|except|finally|raise|pass|break|continue|lambda|None|True|False|yield|global|nonlocal|is|del|assert|async|await";
  const TOKEN = new RegExp(
    `(#[^\\n]*)|("""[\\s\\S]*?"""|'''[\\s\\S]*?'''|"(?:\\\\.|[^"\\\\\\n])*"|'(?:\\\\.|[^'\\\\\\n])*')|\\b(\\d+(?:\\.\\d+)?)\\b|\\b(${KW})\\b|([A-Za-z_]\\w*)(?=\\s*\\()`,
    "g");

  function highlightLines(code) {
    const lines = [""];
    const push = (text, cls) => {
      text.split("\n").forEach((part, i) => {
        if (i > 0) lines.push("");
        if (part) lines[lines.length - 1] += cls ? `<span class="${cls}">${esc(part)}</span>` : esc(part);
      });
    };
    let last = 0;
    for (const m of code.matchAll(TOKEN)) {
      push(code.slice(last, m.index));
      const cls = m[1] ? "tok-c" : m[2] ? "tok-s" : m[3] ? "tok-n" : m[4] ? "tok-k" : "tok-f";
      push(m[0], cls);
      last = m.index + m[0].length;
    }
    push(code.slice(last));
    if (lines.length > 1 && lines[lines.length - 1] === "" && code.endsWith("\n")) lines.pop();
    return lines;
  }

  function renderPane(el, file, ranges, cov) {
    const marks = {};
    ranges.forEach(([s, e], k) => { for (let l = s; l <= e; l++) marks[l] = { k: k + 1, first: l === s }; });
    const body = highlightLines(file.code.replace(/\r\n?/g, "\n")).map((html, i) => {
      const no = i + 1;
      const m = marks[no];
      const cls = m ? ` m${m.first ? " first" : ""}` : "";
      const data = m ? ` data-k="${m.k}"` : "";
      return `<div class="ln${cls}"${data} data-l="${no}"><span class="no">${no}</span><span class="tx"${data}>${html || " "}</span></div>`;
    }).join("");
    el.innerHTML = `<div class="pane-head"><span>${esc(file.name)}</span><span>${pct(cov)} bagian sama</span></div><div class="code">${body}</div>`;
  }

  function focusBlock(k) {
    document.querySelectorAll(".ln.focus").forEach((l) => l.classList.remove("focus"));
    document.querySelectorAll("#cmp-blocks button").forEach((b) => b.classList.toggle("on", b.dataset.k === String(k)));
    ["#pane-a", "#pane-b"].forEach((sel) => {
      const lines = document.querySelectorAll(`${sel} .ln[data-k="${k}"]`);
      lines.forEach((l) => l.classList.add("focus"));
      if (lines[0]) {
        const box = document.querySelector(`${sel} .code`);
        box.scrollTo({ top: lines[0].offsetTop - 40, behavior: "smooth" });
      }
    });
  }

  function renderCompare(a, b) {
    const p = pairOf(a, b);
    if (!p) return false;
    const fa = result.files[p.a], fb = result.files[p.b];
    $("#cmp-title").textContent = `${fa.name}  dan  ${fb.name}`;
    $("#cmp-stats").innerHTML = `
      <div class="stat"><small>Skor file</small><b>${pct(p.score)}</b></div>
      <div class="stat"><small>Bagian sama</small><b>${pct(p.coverage[0])} · ${pct(p.coverage[1])}</b></div>
      <div class="stat"><small>Status</small><span class="badge ${p.level}">${LEVEL[p.level]}</span></div>`;
    $("#cmp-blocks").innerHTML = p.blocks.length
      ? p.blocks.map((bl, k) => `<li><button type="button" data-k="${k + 1}"><span class="k">${k + 1}</span>baris ${bl.a[0]}–${bl.a[1]} ↔ baris ${bl.b[0]}–${bl.b[1]}</button></li>`).join("")
      : `<li class="none">Tidak ada bagian kode yang sama persis strukturnya.</li>`;
    renderPane($("#pane-a"), fa, p.blocks.map((bl) => bl.a), p.coverage[0]);
    renderPane($("#pane-b"), fb, p.blocks.map((bl) => bl.b), p.coverage[1]);
    show("compare");
    return true;
  }

  $("#cmp-blocks").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (b) focusBlock(b.dataset.k);
  });
  document.querySelector(".panes").addEventListener("click", (e) => {
    const l = e.target.closest(".ln[data-k]");
    if (l) focusBlock(l.dataset.k);
  });

  $("#back").addEventListener("click", () => { location.hash = "#hasil"; });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !$("#view-compare").hidden) location.hash = "#hasil";
  });

  function route() {
    const m = location.hash.match(/^#banding-(\d+)-(\d+)$/);
    if (result && m && renderCompare(+m[1], +m[2])) return;
    if (result && location.hash === "#hasil") {
      const fromCompare = !$("#view-compare").hidden;
      show("results");
      if (fromCompare) window.scrollTo(0, resultsScroll);
      return;
    }
    if (!result) { history.replaceState(null, "", "/"); show("upload"); }
  }
  window.addEventListener("hashchange", route);

  renderPicked();
  route();
})();
