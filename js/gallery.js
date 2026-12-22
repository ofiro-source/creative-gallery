const SEPOCT = window.DECK;
// cards removed from the gallery on request (broken Drive link)
const HIDDEN = ['1DrBAo2dsa4NK1aP4ADIsE86dU_L6317K', '1Qz7w2rVwfTdti9Kg-EMZMv3jABtIhv1f'];
const keep = it => !HIDDEN.some(id => it.href.includes(id));
SEPOCT.items = SEPOCT.items.filter(keep);
for (const d of SEPOCT.depts) {
  d.items = d.items.filter(keep);
  d.categories.forEach(c => { c.items = c.items.filter(keep); });
  d.categories = d.categories.filter(c => c.items.length);
}
// tasks the deck left out (data/sepoct-extra.js): videos get their own category, the rest joins the department's artworks
for (const x of window.SEPOCT_EXTRA || []) {
  const d = SEPOCT.depts.find(y => y.name === x.dept);
  if (!d) continue;
  const art = d.categories.find(c => /artworks/i.test(c.name));
  const name = /video|cinemagraph/i.test(x.type) || !art ? x.type : art.name;
  let cat = d.categories.find(c => c.brand === x.brand && c.name === name);
  if (!cat) { cat = { id: `${d.id}|${x.brand}|${name}`, name, brand: x.brand, dept: d, slides: [], items: [] }; d.categories.push(cat); }
  const item = { title: x.title, href: x.href, img: x.img, brand: x.brand, brandName: SEPOCT.brands[x.brand], dept: d, cat, qty: x.qty };
  cat.items.push(item); d.items.push(item); SEPOCT.items.push(item);
}
// never show more creatives in a department than its total
for (const d of SEPOCT.depts) d.total = Math.max(d.total, d.items.reduce((a, it) => a + (it.qty || 1), 0));
// videos delivered in Sep-Oct (new + iterations, no resizes), from the Asana monthly reports: 59 Sep + 133 Oct
SEPOCT.stats.videos = 192;
// one entry per month button; each model has the same shape (depts, items, stats, brands)
const MONTHS = [
  { key: 'sep-oct', label: 'Sep – Oct 2026', sub: 'Our work through September–October', model: SEPOCT },
  { key: 'nov', label: 'Nov 2026', sub: 'Our work through November', model: window.buildMonth(window.NOV_TASKS || [], SEPOCT.brands) },
  // Dec 2026 and later: data/months.js, written by the daily run
  ...(window.MONTH_LIST || []).map(m => ({ ...m, model: window.buildMonth((window.MONTH_TASKS || {})[m.key] || [], SEPOCT.brands) }))
];
// every playable file counts, and Files Delivered is the Requests Board total for the month (tools/sync_board.py)
MONTHS.forEach(m => {
  window.addPlayables(m.model, (window.PLAYABLES || {})[m.key], true);
  const total = (window.BOARD_TOTALS || {})[m.key];
  if (total) m.model.stats.files = total;
});
// only two video categories: New Video Design and Video Iteration. Every other video type (adjustment,
// cinemagraph, combined…) joins Video Iteration and keeps its type as a tag on the thumbnail
const videoTag = n => n.replace(/\bvideos?\b|\bdesign\b/gi, '').replace(/\s+/g, ' ').trim();
// Social has no iterations: every Social video is a New Video Design
function mergeVideoCats(model) {
  for (const d of model.depts) {
    const target = /^social$/i.test(d.name) ? 'New Video Design' : 'Video Iteration';
    for (const c of [...d.categories]) {
      if (!/video|cinemagraph/i.test(c.name) || c.name.trim().toLowerCase() === target.toLowerCase()) continue;
      if (target === 'Video Iteration' && /new video/i.test(c.name)) continue;
      let t = d.categories.find(x => x.brand === c.brand && x.name.trim().toLowerCase() === target.toLowerCase());
      if (!t) {
        t = { id: `${d.id}|${c.brand}|${target}`, name: target, brand: c.brand, dept: d, items: [], slides: [] };
        d.categories.splice(d.categories.indexOf(c), 0, t);
      }
      c.items.forEach(it => { if (!/iteration/i.test(c.name)) it.tag = videoTag(c.name); it.cat = t; t.items.push(it); });
      d.categories.splice(d.categories.indexOf(c), 1);
    }
  }
}
MONTHS.forEach(m => mergeVideoCats(m.model));
let month = MONTHS[0];
let D = month.model;
const state = { q: '', dept: 'all', brand: 'all' };
// a card can hold several creatives (e.g. a tweak task with 35 videos): counts add them all up
const qty = its => its.reduce((a, it) => a + (it.qty || 1), 0);
const esc = s => s.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const heroText = document.getElementById('heroText'), coLogo = document.getElementById('coLogo');
const fitLogo = () => { coLogo.style.height = heroText.offsetHeight + 'px'; };
new ResizeObserver(fitLogo).observe(heroText);
fitLogo();
const fmt = n => n == null ? '–' : n.toLocaleString('en-US');

// light / dark toggle: follows the system until the viewer picks one
const themeBtn = document.getElementById('themeBtn');
const root = document.documentElement;
const isDark = () => (root.dataset.theme || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light')) === 'dark';
function paintThemeBtn() {
  const dark = isDark();
  themeBtn.querySelector('.ico').textContent = dark ? '☀' : '☾';
  themeBtn.querySelector('.txt').textContent = dark ? 'Light mode' : 'Dark mode';
  themeBtn.setAttribute('aria-label', dark ? 'Switch to light mode' : 'Switch to dark mode');
}
try { const saved = localStorage.getItem('gallery-theme'); if (saved) root.dataset.theme = saved; } catch (e) {}
themeBtn.addEventListener('click', () => {
  root.dataset.theme = isDark() ? 'light' : 'dark';
  try { localStorage.setItem('gallery-theme', root.dataset.theme); } catch (e) {}
  paintThemeBtn();
});
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', paintThemeBtn);
paintThemeBtn();
const bars = document.getElementById('bars');
const tip = document.getElementById('tip');
let sumTotal = 1;
// UA workload split: videos = every mp4 type, banners = banner/static design, other = CPP, icons, landing pages, Figma…
const KINDS = [['banner', 'Banners'], ['video', 'Videos'], ['playable', 'Playables'], ['other', 'Other']];
const kindOf = it => /video|cinemagraph/i.test(it.cat.name) ? 'video' : /playable/i.test(it.cat.name) ? 'playable'
  : /banner|^design$/i.test(it.cat.name.trim()) ? 'banner' : 'other';
const mix = d => { const m = { banner: 0, video: 0, playable: 0, other: 0 }; d.items.forEach(it => { m[kindOf(it)] += it.qty || 1; }); return m; };
// hero text, stats and the workload chart for the selected month
function renderHeader() {
  document.getElementById('months').innerHTML = MONTHS.map(m =>
    `<button type="button" data-k="${m.key}" aria-pressed="${m === month}">${m.label}</button>`).join('');
  document.getElementById('sub').textContent = month.sub;
  document.getElementById('stats').innerHTML = [['files', 'Files Delivered']]
    .map(([k, l]) => `<div class="stat"><b>${fmt(D.stats[k])}</b><span>${l}</span></div>`).join('');
  const maxTotal = Math.max(1, ...D.depts.map(d => d.total));
  sumTotal = Math.max(1, D.depts.reduce((a, d) => a + d.total, 0));
  const pct = n => Math.round(n / sumTotal * 100);
  const byLoad = D.depts.map((d, i) => ({ d, i })).sort((a, b) => b.d.total - a.d.total);
  bars.innerHTML = byLoad.map(({ d, i }) => {
    const m = d.name === 'UA' ? mix(d) : null;
    const fill = m
      ? `<span class="fill stack" style="width:${d.total / maxTotal * 85}%">${KINDS.map(([k]) => m[k] ? `<span class="wseg ${k}" style="flex:${m[k]}"></span>` : '').join('')}</span>`
      : `<span class="fill" style="width:${d.total / maxTotal * 85}%"></span>`;
    const legend = m ? `<div class="mixrow"><span></span><span class="mix">${KINDS.map(([k, l]) => `<span><i class="${k}"></i>${l} <b>${m[k]}</b></span>`).join('')}</span></div>` : '';
    return `<div class="barrow" role="listitem" data-i="${i}" aria-label="${esc(d.name)}: ${d.total} new designs, ${pct(d.total)}%${m ? KINDS.map(([k, l]) => `, ${l} ${m[k]}`).join('') : ''}">
  <span class="lbl">${esc(d.name)}</span><span class="lane">${fill}<span class="val">${d.total} · ${pct(d.total)}%</span></span></div>${legend}`;
  }).join('');
}
document.getElementById('months').addEventListener('click', e => {
  const b = e.target.closest('button');
  const m = b && MONTHS.find(x => x.key === b.dataset.k);
  if (!m || m === month) return;
  month = m; D = m.model;
  state.dept = 'all';
  renderHeader(); render();
});
bars.addEventListener('mousemove', e => {
  const b = e.target.closest('.barrow');
  if (!b) { tip.style.opacity = 0; return; }
  const d = D.depts[+b.dataset.i];
  const m = d.name === 'UA' ? mix(d) : null;
  tip.innerHTML = `<b>${esc(d.name)}</b> · ${d.total} new designs (${Math.round(d.total / sumTotal * 100)}%) · ${d.items.length} in gallery` +
    (m ? `<br>${KINDS.map(([k, l]) => `${l} ${m[k]}`).join(' · ')}` : '');
  tip.style.left = Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 8) + 'px';
  tip.style.top = (e.clientY + 16) + 'px';
  tip.style.opacity = 1;
});
bars.addEventListener('mouseleave', () => { tip.style.opacity = 0; });

function hl(text) {
  const t = esc(text);
  if (!state.q) return t;
  const re = new RegExp('(' + state.q.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')', 'ig');
  return t.replace(re, '<mark>$1</mark>');
}
function matches(it, ignoreDept) {
  if (!ignoreDept && state.dept !== 'all' && it.dept.id !== state.dept) return false;
  if (state.brand !== 'all' && it.brand !== state.brand) return false;
  if (state.q) {
    const hay = `${it.title} ${it.cat.name} ${it.dept.name} ${it.brandName}`.toLowerCase();
    if (!state.q.toLowerCase().split(/\s+/).every(w => hay.includes(w))) return false;
  }
  return true;
}

function renderControls() {
  const brandEl = document.getElementById('brand');
  brandEl.innerHTML = [['all', 'All brands'], ['RP', '<span class="blogo rp" role="img" aria-label="RealPrize"></span>'], ['LS', '<span class="blogo ls" role="img" aria-label="LoneStar"></span>']]
    .map(([k, l]) => `<button data-k="${k}" aria-pressed="${state.brand === k}">${l}</button>`).join('');
  const deptEl = document.getElementById('depts');
  const all = qty(D.items.filter(it => matches(it, true)));
  deptEl.innerHTML = `<button class="chip" data-k="all" aria-pressed="${state.dept === 'all'}">All<span class="n">${all}</span></button>` +
    D.depts.map(d => `<button class="chip" data-k="${d.id}" aria-pressed="${state.dept === d.id}">${esc(d.name)}<span class="n">${qty(d.items.filter(it => matches(it, true)))}</span></button>`).join('');
}

// within a department: new videos first, then the other videos, then banners, then everything else;
// each creative type shows LS then RP before moving on to the next type
const typeRank = c => /new video/i.test(c.name) ? 0 : /video|cinemagraph/i.test(c.name) ? 1 : /banner/i.test(c.name) ? 2 : /playable/i.test(c.name) ? 3 : 4;
const isVideo = it => /video|cinemagraph/i.test(it.cat.name);

// any task with "Campaign" in its Asana name (and the tasks sharing its campaign name) is pulled out
// of its category and shown in the campaign's highlighted block
const CAMP_RE = /^\s*(?:RP|LS)\s*-\s*(.+?)\s+(?:(?:videos?|banners?|creatives?|designs?)\s+)?(?:for\s+)?campaign/i;
const stripBrand = t => t.replace(/^\s*(?:RP|LS)\s*-\s*/i, '');
function campaigns(d) {
  const names = [...new Set(d.items.map(it => (it.title.match(CAMP_RE) || [])[1]).filter(Boolean).map(n => n.toLowerCase()))];
  const out = new Map();
  for (const it of d.items) {
    const t = stripBrand(it.title);
    const n = names.find(n => t.toLowerCase().startsWith(n));
    if (!n) continue;
    const k = it.brand + '|' + n;
    if (!out.has(k)) out.set(k, { name: t.slice(0, n.length), brand: it.brand, items: [] });
    out.get(k).items.push(it);
  }
  return [...out.values()].sort((a, b) => brandRank(a) - brandRank(b));
}
const card = (it, sub) => `<a class="card" href="${esc(it.href)}" target="_blank" rel="noopener" title="${esc(it.title)}">
          <div class="thumb">${it.img ? `<img src="${it.img}" alt="" loading="lazy">` : `<span class="ph">${esc(it.cat.name)}</span>`}${(it.qty || 1) > 1 || (sub != null && isVideo(it)) ? `<span class="qty">${isVideo(it) ? '▶ ' : ''}${it.qty || 1} ${isVideo(it) ? (/new video/i.test(it.cat.name) ? 'new video' : 'video') : /playable/i.test(it.cat.name) ? 'playable' : 'design'}${(it.qty || 1) > 1 ? 's' : ''}</span>` : ''}${it.tag ? `<span class="vtag">${esc(it.tag)}</span>` : ''}<span class="open">Open ↗</span></div>
          <div class="meta"><div class="title">${hl(it.title)}</div>
          <div class="foot"><span class="badge ${it.brand}">${it.brand}</span><span>${sub != null ? esc(sub) : it.slide ? 'Slide ' + it.slide : esc(it.note || '')}</span></div></div></a>`;
const brandRank = c => c.brand === 'LS' ? 0 : 1;
const ordered = d => {
  const firstSeen = {};
  d.categories.forEach((c, i) => { const k = c.name.toLowerCase(); if (!(k in firstSeen)) firstSeen[k] = i; });
  return d.categories.map((c, i) => ({ c, i, g: firstSeen[c.name.toLowerCase()] }))
    .sort((a, b) => typeRank(a.c) - typeRank(b.c) || a.g - b.g || brandRank(a.c) - brandRank(b.c) || a.i - b.i)
    .map(x => x.c);
};

function render() {
  renderControls();
  const out = document.getElementById('out');
  let html = '', total = 0;
  for (const d of D.depts) {
    let dh = '';
    let dn = 0;
    const camps = campaigns(d);
    const inCamp = new Set(camps.flatMap(c => c.items));
    // order: new videos, then campaign blocks (new videos first inside), then iterations and the rest
    const cats = ordered(d);
    const blocks = [...cats.filter(c => typeRank(c) === 0), ...camps.map(c => ({ camp: c })), ...cats.filter(c => typeRank(c) !== 0)];
    for (const c of blocks) {
      if (!c.camp) continue;
      const its = c.camp.items.filter(it => matches(it)).sort((a, b) => typeRank(a.cat) - typeRank(b.cat));
      if (!its.length) { c.html = ''; continue; }
      c.qty = qty(its);
      c.html = `<section class="cat camp"><h3><span class="badge ${c.camp.brand} logo-badge"><span class="wlogo ${c.camp.brand}" role="img" aria-label="${D.brands[c.camp.brand]}"></span></span><span class="camp-tag">Campaign</span><b class="camp-name">${esc(c.camp.name)}</b><span class="n">· ${qty(its)} ${its.every(isVideo) ? 'videos' : 'creatives'}</span></h3><div class="grid">` +
        its.map(it => card(it, it.cat.name)).join('') + `</div></section>`;
    }
    for (const c of blocks) {
      if (c.camp) { dn += c.qty || 0; dh += c.html; continue; }
      const its = c.items.filter(it => !inCamp.has(it) && matches(it));
      if (!its.length) continue;
      dn += qty(its);
      dh += `<section class="cat"><h3><span class="badge ${c.brand} logo-badge"><span class="wlogo ${c.brand}" role="img" aria-label="${D.brands[c.brand]}"></span></span>${esc(c.name)}<span class="n">· ${qty(its)}</span></h3><div class="grid">` +
        its.map(it => card(it)).join('') + `</div></section>`;
    }
    if (!dn) continue;
    total += dn;
    html += `<section class="dept"><h2>${esc(d.name)} <small>${dn} shown · ${d.total} new designs this period</small></h2>${dh}</section>`;
  }
  out.innerHTML = html || `<div class="empty"><b>No creatives match</b>Try another word, or clear the brand/department filter.</div>`;
  document.getElementById('count').textContent = `${total} of ${qty(D.items)} creatives`;
}

document.getElementById('brand').addEventListener('click', e => { const b = e.target.closest('button'); if (b) { state.brand = b.dataset.k; render(); } });
document.getElementById('depts').addEventListener('click', e => { const b = e.target.closest('button'); if (b) { state.dept = b.dataset.k; render(); document.querySelector('.bar').scrollIntoView(); } });
renderHeader();
render();
