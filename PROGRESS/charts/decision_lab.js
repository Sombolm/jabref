// Decision Lab (dashboard tab "panel-lab"): re-runs the Stage 2 selection rules in the browser.
// Data: DATA.lab = { defaults, hs: [...], pairs: [...], kl: [...] } built by generate_dashboard.py:build_lab().
(function () {
  const L = DATA.lab;
  const D = L.defaults;
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const pct = (v) => Math.round(v * 100) + '%';

  function stateBox(el, same, diffText) {
    el.className = 'lab-state ' + (same ? 'same' : 'diff');
    el.innerHTML = same ? '&#10003; On the report setting: the numbers match PROGRESS/SUMMARY.md'
                        : '&#9888; Changed from the report setting: ' + diffText;
  }

  function funnel(el, steps) {
    const max = Math.max(...steps.map((s) => s[1]), 1);
    el.innerHTML = steps.map(([lbl, v], i) =>
      `<div class="fr${i === steps.length - 1 ? ' last' : ''}"><div>${i + 1}. ${lbl}</div>` +
      `<div class="ft"><div class="ff" style="width:${(Math.log10(v + 1) / Math.log10(max + 1) * 100).toFixed(1)}%"></div></div>` +
      `<div class="fv">${v.toLocaleString()}</div></div>`).join('') +
      '<div class="lab-note">Bar length on a log scale, so small final counts stay visible.</div>';
  }

  // ------------------------------------------------------------------ 2.1 hotspots
  const lmax = (k) => Math.log1p(Math.max(...L.hs.map((r) => r[k])));
  const MX = { cog: lmax('cog'), sloc: lmax('sloc'), cbo: lmax('cbo'), c24: lmax('c24'), c12: lmax('c12') };
  const n = (r, k) => (MX[k] > 0 ? Math.log1p(r[k]) / MX[k] : 0);

  function renderHotspots() {
    const w = { cog: +$('lab-wcog').value, sloc: +$('lab-wsloc').value, cbo: +$('lab-wcbo').value };
    const win = $('lab-win').value, topn = +$('lab-topn').value;
    const sw = w.cog + w.sloc + w.cbo || 1;
    ['cog', 'sloc', 'cbo'].forEach((k) => ($('lab-w' + k + '-v').textContent = (w[k] / sw).toFixed(2)));
    const scored = L.hs.map((r) => ({ r, s: ((w.cog * n(r, 'cog') + w.sloc * n(r, 'sloc') + w.cbo * n(r, 'cbo')) / sw) * n(r, win) * 100 }));
    scored.sort((a, b) => b.s - a.s);
    const top = scored.slice(0, topn);
    const m1top5 = L.hs.filter((r) => r.m1 <= 5);
    const newRank = new Map(scored.map((x, i) => [x.r.f, i + 1]));
    const kept5 = m1top5.filter((r) => newRank.get(r.f) <= 5).length;
    const kept10 = m1top5.filter((r) => newRank.get(r.f) <= 10).length;
    $('lab-hs-summary').innerHTML = `Of the report's top 5 (M1), <strong>${kept5}/5</strong> stay in the top 5 and <strong>${kept10}/5</strong> stay in the top 10 under this definition.`;
    $('lab-hs-table').innerHTML = '<thead><tr><th>#</th><th>File</th><th>Module</th><th>Score</th><th>Report rank (M1)</th><th>Change</th><th>Cog</th><th>SLOC</th><th>CBO</th><th>Commits 24m / 12m</th><th>Quadrant</th></tr></thead><tbody>' +
      top.map((x, i) => {
        const d = x.r.m1 - (i + 1);
        const delta = d === 0 ? '=' : d > 0 ? `<span class="delta-up">&#9650; ${d}</span>` : `<span class="delta-down">&#9660; ${-d}</span>`;
        return `<tr><td><strong>${i + 1}</strong></td><td><strong>${esc(x.r.n)}</strong><div class="path" title="${esc(x.r.f)}">${esc(x.r.f)}</div></td>` +
          `<td><span class="badge b-blue">${x.r.m}</span></td><td><strong>${x.s.toFixed(2)}</strong></td><td>${x.r.m1}</td><td>${delta}</td>` +
          `<td>${x.r.cog}</td><td>${x.r.sloc.toLocaleString()}</td><td>${x.r.cbo}</td><td>${x.r.c24} / ${x.r.c12}</td>` +
          `<td>${x.r.q === 'Hotspot' ? '<span class="badge b-red">Hotspot</span>' : esc(x.r.q)}</td></tr>`;
      }).join('') + '</tbody>';
    const same = Math.abs(w.cog / sw - D.w_cog) < 1e-9 && Math.abs(w.sloc / sw - D.w_sloc) < 1e-9 && Math.abs(w.cbo / sw - D.w_cbo) < 1e-9 && win === 'c24';
    stateBox($('lab-hs-state'), same, `weights ${(w.cog / sw).toFixed(2)} / ${(w.sloc / sw).toFixed(2)} / ${(w.cbo / sw).toFixed(2)}, window ${win === 'c24' ? '24' : '12'} months`);
  }
  function resetHotspots() {
    $('lab-wcog').value = D.w_cog; $('lab-wsloc').value = D.w_sloc; $('lab-wcbo').value = D.w_cbo; $('lab-win').value = 'c24';
    renderHotspots();
  }

  // ------------------------------------------------------------------ 2.2 coupling
  function renderCoupling() {
    const sup = +$('lab-sup').value, conf = +$('lab-conf').value, cross = $('lab-cross').checked;
    $('lab-sup-v').textContent = sup; $('lab-conf-v').textContent = pct(conf);
    const s1 = L.pairs.filter((p) => p.s >= sup);
    const s2 = s1.filter((p) => Math.max(p.cab, p.cba) > conf + 1e-9);
    const s3 = s2.filter((p) => !p.dep);
    const s4 = cross ? s3.filter((p) => p.ma !== p.mb) : s3;
    const steps = [
      ['Universe: production pairs, ≥ 3 shared, ≥ 50%', L.pairs.length],
      [`Support: ≥ ${sup} shared commits`, s1.length],
      [`Confidence: > ${pct(conf)} in at least one direction`, s2.length],
      ['No direct static dependency (hidden coupling)', s3.length],
    ];
    if (cross) steps.push(['Crosses a module boundary', s4.length]);
    funnel($('lab-cpl-funnel'), steps);
    const rows = [...s2].sort((a, b) => (a.dep - b.dep) || (b.s - a.s) || (Math.max(b.cab, b.cba) - Math.max(a.cab, a.cba)))
      .filter((p) => !cross || p.ma !== p.mb);
    $('lab-cpl-table').innerHTML = '<thead><tr><th>File A</th><th>File B</th><th>Modules</th><th>Shared</th><th>A&rarr;B</th><th>B&rarr;A</th><th>Status</th></tr></thead><tbody>' +
      rows.map((p) => `<tr><td><strong>${esc(p.a)}</strong></td><td><strong>${esc(p.b)}</strong></td><td>${p.ma === p.mb ? p.ma : p.ma + ' &harr; ' + p.mb}</td>` +
        `<td>${p.s}</td><td>${pct(p.cab)}</td><td>${pct(p.cba)}</td>` +
        `<td>${p.dep ? '<span class="badge b-warn" title="' + esc(p.why) + '">direct dependency</span>' : '<span class="badge b-red">hidden coupling</span>'}</td></tr>`).join('') + '</tbody>';
    stateBox($('lab-cpl-state'), sup === D.sup && Math.abs(conf - D.conf) < 1e-9 && !cross, `support ≥ ${sup}, confidence > ${pct(conf)}${cross ? ', cross-module only' : ''}`);
  }
  function resetCoupling() { $('lab-sup').value = D.sup; $('lab-conf').value = D.conf; $('lab-cross').checked = false; renderCoupling(); }

  // ------------------------------------------------------------------ 2.3 knowledge loss
  function renderKL() {
    const sloc = +$('lab-sloc').value, cog = +$('lab-cog').value, cbo = +$('lab-cbo').value, own = +$('lab-own').value;
    const confAt = $('lab-conf-at').checked, inact = $('lab-inact').checked;
    $('lab-sloc-v').textContent = sloc; $('lab-cog-v').textContent = cog; $('lab-cbo-v').textContent = cbo; $('lab-own-v').textContent = pct(own);
    const s1 = L.kl.filter((r) => r.sloc >= sloc);
    const s2 = s1.filter((r) => r.cog >= cog || r.cbo >= cbo);
    const s3 = s2.filter((r) => r.own >= own - 1e-9);
    const s4 = confAt ? s3.filter((r) => r.at >= own - 1e-9 && r.atAuthor === r.owner) : s3;
    const s5 = inact ? s4.filter((r) => !r.act) : s4;
    const steps = [['Production code files', L.kl.length], [`Substantial: SLOC ≥ ${sloc}`, s1.length],
      [`Complex: Cognitive ≥ ${cog} or CBO ≥ ${cbo}`, s2.length], [`Concentrated: 24m owner ≥ ${pct(own)}`, s3.length]];
    if (confAt) steps.push([`Confirmed: same owner ≥ ${pct(own)} of whole history`, s4.length]);
    if (inact) steps.push(['Owner inactive > 6 months', s5.length]);
    funnel($('lab-kl-funnel'), steps);
    const rows = [...s5].sort((a, b) => (a.act - b.act) || (b.cog - a.cog));
    $('lab-kl-table').innerHTML = '<thead><tr><th>File</th><th>Module</th><th>SLOC</th><th>Cog</th><th>CBO</th><th>Fan-in</th><th>24m owner (non-bulk)</th><th>Whole history</th><th>Owner</th></tr></thead><tbody>' +
      rows.slice(0, 300).map((r) => `<tr><td><strong>${esc(r.n)}</strong><div class="path" title="${esc(r.f)}">${esc(r.f)}</div></td><td><span class="badge b-blue">${r.m}</span></td>` +
        `<td>${r.sloc}</td><td>${r.cog}</td><td>${r.cbo}</td><td>${r.fanin}</td><td>${esc(r.owner)} ${pct(r.own)}</td><td>${esc(r.atAuthor)} ${pct(r.at)} (${r.atAuthors} authors)</td>` +
        `<td>${r.act ? '<span class="badge b-ok">active</span>' : '<span class="badge b-red">inactive</span>'}</td></tr>`).join('') + '</tbody>' +
      "";
    const same = sloc === D.sloc && cog === D.cog && cbo === D.cbo && Math.abs(own - D.own) < 1e-9 && confAt && inact;
    stateBox($('lab-kl-state'), same, `SLOC ≥ ${sloc}, Cog ≥ ${cog} or CBO ≥ ${cbo}, owner ≥ ${pct(own)}${confAt ? ', confirmed' : ''}${inact ? ', inactive' : ''}`);
  }
  function resetKL() {
    $('lab-sloc').value = D.sloc; $('lab-cog').value = D.cog; $('lab-cbo').value = D.cbo; $('lab-own').value = D.own;
    $('lab-conf-at').checked = true; $('lab-inact').checked = true; renderKL();
  }

  ['lab-wcog', 'lab-wsloc', 'lab-wcbo', 'lab-win', 'lab-topn'].forEach((id) => $(id).addEventListener('input', renderHotspots));
  ['lab-sup', 'lab-conf', 'lab-cross'].forEach((id) => $(id).addEventListener('input', renderCoupling));
  ['lab-sloc', 'lab-cog', 'lab-cbo', 'lab-own', 'lab-conf-at', 'lab-inact'].forEach((id) => $(id).addEventListener('input', renderKL));
  $('lab-hs-reset').addEventListener('click', resetHotspots);
  $('lab-cpl-reset').addEventListener('click', resetCoupling);
  $('lab-kl-reset').addEventListener('click', resetKL);
  resetHotspots(); resetCoupling(); resetKL();
})();
