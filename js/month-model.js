// Turns a month's approved Asana tasks (Ready For Use) into the same shape as window.DECK:
// departments -> categories (brand + creative type) -> items, plus the hero stats.
(function () {
  const DEPTS = [
    ['UA', 'UA'], ['CRM', 'CRM'], ['SOCIAL', 'Social'], ['SEO', 'SEO'],
    ['INFLUENCERS', 'Influencers & Partnership'], ['MARKETING', 'Creative Marketing'], ['ASO_VIP_HR', 'ASO / VIP / HR']
  ];
  // RealPlay and RP+LS tasks are counted under RP, as in the monthly report
  const brandOf = b => /^\s*LS\b|lone\s*star/i.test(b || '') && !/RP|real/i.test(b || '') ? 'LS' : 'RP';
  const dayLabel = iso => {
    const d = new Date(iso);
    return isNaN(d) ? '' : 'Ready ' + d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', timeZone: 'Asia/Jerusalem' });
  };

  window.buildMonth = function (tasks, brands) {
    const depts = DEPTS.map(([key, name], i) => ({ id: 'm' + i, key, name, total: 0, categories: [], items: [] }));
    const items = [];
    const stats = { tasks: 0, concepts: 0, videos: 0, files: 0 };
    const sorted = tasks.slice().sort((a, b) => String(a.firstReady).localeCompare(String(b.firstReady)));
    for (const t of sorted) {
      const dept = depts.find(d => d.key === t.dept);
      if (!dept) continue;
      const concepts = +t.concepts || 1;
      stats.tasks++; stats.concepts += concepts; stats.files += +t.totalFiles || concepts * (+t.sizes || 1);
      dept.total += concepts;
      // counted in the numbers, but no card (e.g. its Drive folder can't be opened)
      if (t.hidden) continue;
      const brand = brandOf(t.brand);
      const catName = (t.creativeType || 'Other').trim();
      // videos delivered: new videos + iterations (no resizes); already part of the concepts total
      if (/video|cinemagraph/i.test(catName) && !/resize/i.test(catName)) stats.videos += concepts;
      const catId = `${dept.id}|${brand}|${catName}`;
      let cat = dept.categories.find(c => c.id === catId);
      if (!cat) { cat = { id: catId, name: catName, brand, dept, items: [] }; dept.categories.push(cat); }
      const item = {
        title: t.name.trim(), href: t.link || `https://app.asana.com/0/0/${t.gid}`, img: t.thumb || '',
        brand, brandName: brands[brand], dept, cat, note: dayLabel(t.firstReady), qty: concepts
      };
      cat.items.push(item); dept.items.push(item); items.push(item);
    }
    return { depts: depts.filter(d => d.items.length), items, brands, stats };
  };

  // Playable ads (UA only, from the creatives list): one card per game, weight = playable versions
  const LIST_URL = 'https://docs.google.com/spreadsheets/d/1FSu7kpaOtbd-lgKm1_jshLseK_v-q9BiST6g3IEN9S4/edit?gid=438477462';
  // allFiles: count every file incl. network exports (Ofir's months); Hila's months count versions only
  window.addPlayables = function (model, games, allFiles) {
    const ua = model.depts.find(d => d.name === 'UA');
    if (!ua || !games || !games.length) return;
    for (const g of games) {
      const brand = g.brand === 'RP' ? 'RP' : 'LS';
      const catId = `${ua.id}|${brand}|Playables Ad`;
      let cat = ua.categories.find(c => c.id === catId);
      if (!cat) { cat = { id: catId, name: 'Playables Ad', brand, dept: ua, items: [] }; ua.categories.push(cat); }
      const item = {
        title: `${brand} - ${g.game}`, href: g.link || LIST_URL, img: g.thumb || '', brand, brandName: model.brands[brand], dept: ua, cat,
        qty: g.versions, note: `${g.files} files · ${g.networks} networks`
      };
      cat.items.push(item); ua.items.push(item); model.items.push(item);
      ua.total += g.versions;
      model.stats.files = (model.stats.files || 0) + (allFiles ? g.files : g.versions);
    }
  };
})();
