// Turns the raw slide data (deck-data.js) into departments, categories and items.
(function () {
  const S = window.DECK_SLIDES;
  const BRANDS = { RP: 'RealPrize', LS: 'LoneStar' };
  const fixText = t => t.replace('CreativeMarketing', 'Creative Marketing');
  const nice = n => (n === n.toUpperCase() && n.length > 4 && !n.includes('/'))
    ? n.toLowerCase().replace(/(^|\s)\S/g, c => c.toUpperCase()) : n;

  const depts = [], items = [];
  let cur = null;
  for (const s of S) {
    s.texts = (s.texts || []).map(fixText);
    s.items = s.items || [];
    const last = s.num === S.length;
    if (s.num === 1) { s.kind = 'cover'; continue; }
    if (last) { s.kind = 'end'; s.dept = null; continue; }
    if (!s.items.length && s.maxSz >= 4000) {
      const name = s.texts.filter(t => !/^total/i.test(t)).join(' ');
      const m = s.texts.join(' ').match(/total of\s+(\d+)/i);
      cur = { id: 'd' + depts.length, name: nice(name), total: m ? +m[1] : 0, start: s.num, end: s.num, categories: [], items: [] };
      depts.push(cur);
      s.kind = 'divider'; s.dept = cur;
      continue;
    }
    s.kind = 'content'; s.dept = cur;
    if (cur) cur.end = s.num;
    s.brand = s.logo ? 'RP' : 'LS';
    s.label = s.texts[0] || '';
    const catName = s.label.replace(/\s*\(?\s*\d+\s*\/\s*\d+\s*\)?\s*$/, '').trim();
    for (const it of s.items) {
      // the item's own RP/LS prefix wins over the slide's brand, so a stray LS task on an RP slide lands in LS
      const pre = (it.title.match(/^\s*(RP|LS)\b/i) || [])[1];
      const brand = pre ? pre.toUpperCase() : s.brand;
      const catId = `${cur.id}|${brand}|${catName}`;
      let cat = cur.categories.find(c => c.id === catId);
      if (!cat) { cat = { id: catId, name: catName, brand, dept: cur, slides: [], items: [] }; cur.categories.push(cat); }
      if (!cat.slides.includes(s.num)) cat.slides.push(s.num);
      const item = {
        title: it.title.trim() || catName, href: it.href, img: it.img, ratio: it.ratio,
        brand, slide: s.num, dept: cur, cat
      };
      item.brandName = BRANDS[item.brand];
      cat.items.push(item); cur.items.push(item); items.push(item);
    }
  }
  const cover = S[0].texts.join(' ');
  const num = re => { const m = cover.match(re); return m ? +m[1] : null; };
  window.DECK = {
    slides: S, depts, items, brands: BRANDS,
    title: 'Creative Marketing', period: 'September – October 2026',
    stats: { tasks: num(/(\d+)\s*tasks/i), concepts: num(/(\d+)\s*concepts/i), files: num(/(\d+)\s*files/i) }
  };
})();
