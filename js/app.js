(function () {
  'use strict';

  const MONTHS = ['January','February','March','April','May','June','July','August','September','October','November','December'];
  const { reduceMotion, toast, share, badge, STATUS, note } = window.DW;
  const $ = s => document.querySelector(s);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  // Every maker sorts its releases its own way, so every tab has its own filters. `range` is called what the maker calls it.
  const BRANDS = {
    minigt: { name: 'MINI GT', range: 'Category', filters: ['range', 'year', 'month', 'kind', 'status', 'at', 'with', 'make', 'model', 'version', 'own'] },
    tarmac: { name: 'Tarmac Works', range: 'Series', filters: ['range', 'year', 'month', 'kind', 'status', 'at', 'with', 'make', 'model', 'version', 'scale', 'own'] },
    poprace: { name: 'Pop Race', range: 'Category', filters: ['range', 'year', 'month', 'kind', 'status', 'at', 'with', 'make', 'model', 'maker', 'version', 'scale', 'own'] },
    almostreal: { name: 'Almost Real', range: 'Line and scale', filters: ['range', 'year', 'month', 'kind', 'status', 'at', 'with', 'make', 'model', 'own'] }
  };
  const ALL_FILTERS = ['year', 'month', 'kind', 'status', 'at', 'with', 'make', 'model', 'scale', 'own'];
  const LABELS = { q: 'Search', range: 'Range', kind: 'Type', status: 'Status', at: 'Event or exclusive to', with: 'Collaboration', make: 'Make', model: 'Model', version: 'Version', scale: 'Scale', maker: 'Produced by', year: 'Year', month: 'Month', own: 'My collection' };
  const OWN_LABELS = { have: 'Owned', want: 'Wishlist', missing: 'Not owned' };
  const EXCLUSIVE = 'exclusives', LIMITS = ['Exclusive', 'Event exclusive', 'Dinner car', 'Gift car (not for sale)', 'OEM and dealer model'];   // the Exclusives tile: everything that was not on general sale

  let db = { updated: '', releases: [] };
  const byId = new Map();

  function fmtDate(d, short) {
    if (!d) return '';
    let m;
    if ((m = /^(\d{4})-(\d{2})(?:-(\d{2}))?$/.exec(d))) { const n = MONTHS[+m[2] - 1]; return `${m[3] ? +m[3] + ' ' : ''}${short ? n.slice(0, 3) : n} ${m[1]}`; }
    if ((m = /^(\d{4})-(Q[1-4])$/.exec(d))) return `${m[2]} ${m[1]}`;
    return d;
  }
  // A quarter counts as its last month, a bare year goes below that year's months
  const sortKey = d => !d ? '' : d[5] === 'Q' ? `${d.slice(0, 4)}-${String(+d[6] * 3).padStart(2, '0')}` : d.length === 4 ? d + '-00' : d;
  const periodKey = d => !d ? 'unknown' : d[5] === 'Q' || d.length === 4 ? d : d.slice(0, 7);

  let layout = 'grid';
  try { if (localStorage.getItem('dw-layout') === 'list') layout = 'list'; } catch (e) {}

  const st = { view: 'all', q: '', group: 'date', range: '', kind: '', status: '', at: '', with: '', make: '', model: '', version: '', scale: '', maker: '', year: '', month: '', own: '', sort: 'desc' };
  const DEFAULTS = Object.assign({}, st), FACETS = Object.keys(LABELS).filter(k => k !== 'q');
  const NO_FILTERS = Object.fromEntries(['q', ...FACETS].map(k => [k, '']));

  let coll = DW.readColl(), shared = null, beforeAdd = null;
  const ownOf = r => coll[r.id] || '';
  const saveColl = () => DW.saveColl(coll);
  const collIds = v => db.releases.filter(r => ownOf(r) === v).map(r => r.id);
  const inList = () => st.view === 'collection' || st.view === 'shared';
  const brand = () => BRANDS[st.view];
  // A joint release belongs to both makers: Tarmac Works × MINI GT is under either tab
  const under = (r, view) => !BRANDS[view] || r.brand === view || r.w.includes(BRANDS[view].name);
  const rangeOf = r => brand() && r.s === 'cancelled' ? 'Cancelled' : brand() && r.brand !== st.view ? `Made by ${BRANDS[r.brand].name}` : r.g;

  const VALUES = {
    range: r => [rangeOf(r)], kind: r => [r.t], status: r => [r.s], at: r => [r.x.replace(/ 20\d\d$/, '')], with: r => r.w, make: r => [r.k], model: r => [r.m], version: r => r.v, scale: r => [r.e],
    maker: r => [r.pb], year: r => [r.d.slice(0, 4)], month: r => [/^\d{4}-\d\d/.test(r.d) ? r.d.slice(5, 7) : ''],
    own: r => [ownOf(r), ownOf(r) !== 'have' && 'missing']
  };
  const named = { status: v => STATUS[v] || v, own: v => OWN_LABELS[v] || v, month: v => MONTHS[+v - 1] || v };
  const nameOf = (k, v) => named[k] ? named[k](v) : v;
  const labelOf = k => k === 'range' && brand() ? brand().range : LABELS[k];

  let search = null, look = { q: null };
  function looking() {
    search ||= carSearch(db.releases, {
      text: r => [r.n, r.m, r.k, BRANDS[r.brand].name, r.g, r.t, r.x, r.w.join(' '), r.c, r.a, r.l && r.l + ' pcs', /^Gift/.test(r.t) && "director's gift friends and family"].filter(Boolean).join(' '),
      names: r => `${r.n} ${r.k} ${r.m} ${r.w.join(' ')}`, codes: r => [r.c, r.id]
    });
    return look.q === st.q ? look : look = search(st.q);
  }
  const okKind = r => !st.kind || (st.kind === EXCLUSIVE ? LIMITS.includes(r.t) : r.t === st.kind);
  function matches(r, skip) {
    if (skip !== 'q' && st.q && !looking().has(r)) return false;
    for (const k of FACETS) if (st[k] && k !== skip && !(k === 'kind' ? okKind(r) : VALUES[k](r).includes(st[k]))) return false;
    return true;
  }
  const scope = () => st.view === 'shared' ? db.releases.filter(r => shared.have.includes(r.id) || shared.want.includes(r.id)) : st.view === 'collection' ? db.releases.filter(ownOf) : db.releases.filter(r => under(r, st.view));

  /* ---------------- the address ---------------- */
  function listParams(p, list) { for (const k of ['have', 'want']) if (list[k] && list[k].length) p.set(k, list[k].join('.')); return p; }
  function readShared(p) {
    const ids = k => [...new Set((p.get(k) || '').split('.'))].slice(0, 6000).filter(id => byId.has(id));
    const have = ids('have'), want = ids('want').filter(id => !have.includes(id));
    return have.length || want.length ? { have, want } : null;
  }
  function readHash() {
    const p = new URLSearchParams(location.hash.slice(1));
    shared = p.get('view') === 'shared' ? readShared(p) : null;
    beforeAdd = null;
    for (const k of Object.keys(st)) if (p.has(k)) st[k] = p.get(k);
    if (!(st.view === 'all' || BRANDS[st.view] || st.view === 'collection' || st.view === 'shared' && shared)) st.view = 'all';
    if (!GROUPS[st.group]) st.group = 'date';
    if (!['desc', 'asc', 'code', 'name'].includes(st.sort)) st.sort = 'desc';
  }
  let listAt = '';                                  // what the address says about the list
  function writeHash() {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries(st)) if (v && v !== DEFAULTS[k]) p.set(k, v);
    if (st.view === 'shared' && shared) listParams(p, shared);
    listAt = p.toString();
    history.replaceState(history.state, '', listAt ? '#' + listAt : location.pathname + location.search);
  }

  /* ---------------- order and groups ---------------- */
  const collator = new Intl.Collator('en', { numeric: true });
  const codeCmp = (a, b) => (a.c ? 0 : 1) - (b.c ? 0 : 1) || collator.compare(b.c || b.n, a.c || a.n);
  function sorted(list) {
    const dir = st.sort === 'asc' ? 1 : -1;
    if (st.sort === 'code') return list.slice().sort((a, b) => (a.c ? 0 : 1) - (b.c ? 0 : 1) || collator.compare(a.c || a.n, b.c || b.n));
    if (st.sort === 'name') return list.slice().sort((a, b) => collator.compare(a.n, b.n));
    return list.slice().sort((a, b) => a.sk && !b.sk ? -1 : !a.sk && b.sk ? 1 : (a.sk < b.sk ? -1 : a.sk > b.sk ? 1 : 0) * dir || codeCmp(a, b));
  }
  const GROUPS = {
    date: { label: 'Release date', of: r => periodKey(r.d), name: k => k === 'unknown' ? 'Date not known' : fmtDate(k), sort: (a, b) => a === 'unknown' ? 1 : b === 'unknown' ? -1 : (sortKey(a) < sortKey(b) ? -1 : sortKey(a) > sortKey(b) ? 1 : 0) * (st.sort === 'asc' ? 1 : -1) },
    range: { label: 'Range', of: r => brand() ? rangeOf(r) : BRANDS[r.brand].name },
    kind: { label: 'Release type', of: r => r.t },
    make: { label: 'Make', of: r => r.k || 'Other' }
  };
  function grouped(list) {
    if (st.group === 'date' && (st.sort === 'code' || st.sort === 'name')) return [{ k: 'all', label: st.sort === 'code' ? 'By product code' : 'By name', items: list }];
    const g = GROUPS[st.group], m = new Map();
    list.forEach(r => { const k = g.of(r); if (!m.has(k)) m.set(k, []); m.get(k).push(r); });
    const order = st.group === 'range' ? rangeOrder() : [];
    const cmp = g.sort || ((a, b) => (order.indexOf(a) + 1 || 99) - (order.indexOf(b) + 1 || 99) || collator.compare(a, b));
    return [...m.keys()].sort(cmp).map(k => ({ k, label: g.name ? g.name(k) : k, items: m.get(k) }));
  }
  const rangeOrder = () => brand() ? db.meta[st.view].ranges : Object.values(BRANDS).map(b => b.name);

  /* ---------------- the filter panel ---------------- */
  const activeFilters = () => (brand() ? brand().filters : ALL_FILTERS).filter(k => !(k === 'own' && inList()));
  function options(k, list) {
    const n = new Map();
    for (const r of list) if (matches(r, k)) for (const v of new Set(VALUES[k](r))) if (v) n.set(v, (n.get(v) || 0) + 1);
    let keys = [...n.keys()];
    if (k === 'range') { const o = rangeOrder(); keys.sort((a, b) => (o.indexOf(a) + 1 || 99) - (o.indexOf(b) + 1 || 99)); }
    else if (k === 'kind') { const o = [...new Set(Object.values(db.meta).flatMap(m => m.types))]; keys.sort((a, b) => o.indexOf(a) - o.indexOf(b)); }
    else if (k === 'status') keys = Object.keys(STATUS).filter(v => n.has(v));
    else if (k === 'own') keys = Object.keys(OWN_LABELS);
    else if (k === 'year') keys.sort().reverse();
    else if (k === 'month') keys.sort();
    else keys.sort(collator.compare);
    if (st[k] && !keys.includes(st[k]) && st[k] !== EXCLUSIVE) keys.unshift(st[k]);
    return keys.map(v => [v, nameOf(k, v), n.get(v) || 0]);
  }
  function renderFilters(list) {
    const opt = (k, [v, l, n]) => `<option value="${esc(v)}"${v === st[k] ? ' selected' : ''}>${esc(l)} (${n})</option>`;
    const box = $('#filters'), had = document.activeElement && document.activeElement.id, y = box.scrollTop;
    box.innerHTML = `<label>Group by <select id="f-group">${Object.entries(GROUPS).map(([k, g]) => `<option value="${k}"${k === st.group ? ' selected' : ''}>${esc(k === 'range' ? brand() ? brand().range : 'Brand' : g.label)}</option>`).join('')}</select></label>`
      + activeFilters().map(k => {
        const o = options(k, list);
        if (o.length < 2 && !st[k] && k !== 'own') return '';
        let inner;
        if (k === 'model' && !st.make) {           // models under their make
          const makes = new Map(); const of = new Map(); list.forEach(r => r.m && of.set(r.m, r.k));
          o.forEach(x => { const m = of.get(x[0]) || 'Other'; if (!makes.has(m)) makes.set(m, []); makes.get(m).push(x); });
          inner = [...makes.keys()].sort(collator.compare).map(m => `<optgroup label="${esc(m)}">${makes.get(m).map(x => opt(k, x)).join('')}</optgroup>`).join('');
        } else inner = o.map(x => opt(k, x)).join('');
        const all = k === 'kind' && st.kind === EXCLUSIVE ? `<option value="${EXCLUSIVE}" selected>All exclusives</option>` : '';
        return `<label>${esc(labelOf(k))} <select id="f-${k}" data-k="${k}"><option value="">All</option>${all}${inner}</select></label>`;
      }).join('') + `<label>Sort <select id="f-sort">${[['desc', 'Newest first'], ['asc', 'Oldest first'], ['code', 'Product code'], ['name', 'Name']].map(([v, l]) => `<option value="${v}"${v === st.sort ? ' selected' : ''}>${l}</option>`).join('')}</select></label><button id="clearBtn" type="button" class="btn" data-act="clear"${filtering() ? '' : ' disabled'}>Clear filters</button>`;
    box.scrollTop = y;
    if (had && /^f-/.test(had)) { const el = document.getElementById(had); if (el) el.focus({ preventScroll: true }); }
  }
  function renderRanges() {
    const el = $('#ranges');
    if (!brand()) { el.innerHTML = ''; return; }
    const mine = scope(), n = new Map();
    mine.forEach(r => { const g = rangeOf(r); n.set(g, (n.get(g) || 0) + 1); });
    const order = rangeOrder(), keys = [...n.keys()].sort((a, b) => (order.indexOf(a) + 1 || 99) - (order.indexOf(b) + 1 || 99));
    el.innerHTML = keys.length < 2 ? '' : [['', 'All', mine.length], ...keys.map(k => [k, k, n.get(k)])].map(([v, l, c]) => `<button type="button" class="range" data-act="range" data-id="${esc(v)}" aria-pressed="${st.range === v}">${esc(l)} <small>${c.toLocaleString('en')}</small></button>`).join('');
  }
  function renderControls(list) {
    if ($('#q').value !== st.q) $('#q').value = st.q;
    document.querySelectorAll('#tabs button').forEach(b => { const on = b.dataset.view === st.view; b.classList.toggle('active', on); b.setAttribute('aria-current', on ? 'page' : 'false'); });
    const n = FACETS.filter(k => st[k] && k !== 'range').length;
    $('#filtersLbl').innerHTML = n ? `Filters <span class="nbadge">${n}</span>` : 'Filters';
    $('#filtersBtn').classList.toggle('has', n > 0);
    document.querySelectorAll('[data-act="layout"]').forEach(b => b.setAttribute('aria-pressed', b.dataset.id === layout));
    renderFilters(list); renderChips();
  }
  function renderTabs() {
    document.querySelectorAll('.tcount').forEach(el => { const v = el.dataset.count; el.textContent = v === 'collection' ? collIds('have').length || '' : v === 'all' ? db.releases.length.toLocaleString('en') : db.releases.filter(r => under(r, v)).length.toLocaleString('en'); });
  }
  function renderChips() {
    const keys = ['q', ...FACETS].filter(k => st[k] && !(k === 'range' && brand())), el = $('#chips');
    const val = k => k === 'q' ? `“${st.q}”` : k === 'kind' && st.kind === EXCLUSIVE ? 'All exclusives' : nameOf(k, st[k]);
    el.classList.toggle('hidden', !keys.length);
    el.innerHTML = keys.map(k => `<button type="button" class="chip" data-act="unchip" data-id="${k}" aria-label="Remove ${esc(labelOf(k))} filter: ${esc(val(k))}"><span class="chip-k">${esc(labelOf(k))}</span> ${esc(val(k))}<span class="chip-x" aria-hidden="true">×</span></button>`).join('')
      + (keys.length > 1 ? `<button type="button" class="chip-clear" data-act="clear">Clear all</button>` : '');
  }

  /* ---------------- cards, added as you scroll ---------------- */
  let nth = 0;                                      // the first photos on the page load at once, the rest when they come near
  const carUrl = id => `r/${encodeURIComponent(id)}/`;
  const NOW = new Date().toISOString().slice(0, 7) + '-99';
  const WHEN = { r: 'Release', p: 'Expected', s: 'In shops by', a: 'Announced' };
  function card(r) {
    const special = r.t !== 'Regular', extra = [r.x && '★ ' + r.x, r.w.length && '× ' + r.w.slice(0, 2).join(', '), r.l && r.l.toLocaleString('en') + ' pcs'].filter(Boolean).join(' · ');
    const img = r.h ? `<img ${nth++ < 6 ? 'fetchpriority="high"' : 'loading="lazy"'} decoding="async" src="img/thumbs/${esc(encodeURIComponent(r.id))}.webp" alt="${esc(r.n)}">` : `<div class="noimg">Image not available</div>`;
    return `<a class="card${special ? ' exc' : ''}" href="${carUrl(r.id)}" data-id="${esc(r.id)}">
      <div class="thumb">${img}${badge(ownOf(r))}<span class="tbadge ${special ? 'exc' : 'reg'}">${esc(r.t)}</span>${r.p > 1 ? `<span class="pcount" aria-label="${r.p} photos"><svg width="12" height="12" viewBox="0 0 16 16" aria-hidden="true"><path d="M5.5 2 4.3 3.5H2.5A1.5 1.5 0 0 0 1 5v7.5A1.5 1.5 0 0 0 2.5 14h11a1.5 1.5 0 0 0 1.5-1.5V5a1.5 1.5 0 0 0-1.5-1.5h-1.8L10.5 2h-5ZM8 5.5a3 3 0 1 1 0 6 3 3 0 0 1 0-6Z" fill="currentColor"/></svg>${r.p}</span>` : ''}</div>
      <div class="cbody">
        <div class="pills"><span class="pill st ${esc(r.s)}"><i></i>${esc(STATUS[r.s])}</span></div>
        <h3 title="${esc(r.n)}">${esc(r.n).replace(/ – /g, '\u00a0– ')}</h3>
        <div class="sku">${r.c ? `<code>${esc(r.c)}</code>` : ''}${r.k ? `<span>${esc(r.k)}</span>` : ''}</div>
        <div class="evt" title="${esc(extra)}">${esc(extra) || '&nbsp;'}</div>
        <dl class="dates"><div><dt>${r.s === 'cancelled' ? 'Was planned' : r.sk > NOW && r.b !== 'a' ? 'Expected' : WHEN[r.b] || 'Release'}</dt><dd${r.i ? ` title="${esc(fmtDate(r.d))}, ${esc(r.i)} IST"` : ''}>${r.d ? esc(fmtDate(r.d, true)) : r.s === 'released' ? 'Not known' : 'TBA'}</dd></div><div><dt>${brand() ? esc(brand().range) : 'Brand'}</dt><dd title="${esc(r.g)}">${esc(brand() ? rangeOf(r) : BRANDS[r.brand].name)}</dd></div></dl>
      </div></a>`;
  }
  const STEP = 48;
  let plan = [], flat = [], at = { g: 0, i: 0 }, drawn = 0;
  const groupId = k => 'g-' + String(k).normalize('NFD').replace(/[^a-z0-9]+/gi, '-');
  function setPlan(groups) { plan = groups; flat = groups.flatMap(g => g.items.map(r => r.id)); at = { g: 0, i: 0 }; drawn = 0; nth = 0; }
  function drawMore(n = STEP) {
    const box = $('#list');
    while (box && n > 0 && at.g < plan.length) {
      const g = plan[at.g];
      if (!at.i) box.insertAdjacentHTML('beforeend', `<section class="group" id="${groupId(g.k)}"><h2>${esc(g.label).replace(/ (\d{4})$/, ' <span class="yr">$1</span>')} <small>${g.items.length.toLocaleString('en')}</small></h2><div class="grid ${layout}"></div></section>`);
      const part = g.items.slice(at.i, at.i + n);
      box.lastElementChild.lastElementChild.insertAdjacentHTML('beforeend', part.map(card).join(''));
      n -= part.length; at.i += part.length; drawn += part.length;
      if (at.i >= g.items.length) at = { g: at.g + 1, i: 0 };
    }
  }
  const drawTo = count => { if (drawn < count) drawMore(count - drawn); };
  const near = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { drawMore(); if (at.g < plan.length) { near.unobserve($('#more')); near.observe($('#more')); } } }, { rootMargin: '1600px' });
  const LIST = '<div id="list"></div><div id="more"></div>';
  addEventListener('beforeprint', () => drawTo(1200));

  function renderJump() {
    const sel = $('#jump');
    const now = new Date().toISOString().slice(0, 7), here = st.group === 'date' && plan.findIndex(g => sortKey(String(g.k)) <= now);
    sel.innerHTML = `<option value="">Jump to…</option>${here > 0 ? `<option value="${esc(String(plan[here].k))}">Latest releases</option>` : ''}` + plan.map(g => `<option value="${esc(String(g.k))}">${esc(g.label)} (${g.items.length})</option>`).join('');
    sel.disabled = plan.length < 2;
  }
  function jumpTo(k) {
    const i = plan.findIndex(g => String(g.k) === k); if (i < 0) return;
    drawTo(plan.slice(0, i).reduce((n, g) => n + g.items.length, 0) + 24);
    document.getElementById(groupId(plan[i].k)).scrollIntoView({ behavior: reduceMotion() || i > 3 ? 'auto' : 'smooth', block: 'start' });
  }

  // What came out last: only cars whose release is confirmed, by the day and time the first shop had them
  const RECENT = 8;
  function recent(all) {
    if (inList() || filtering() || st.group !== 'date' || st.sort !== 'desc') return '';
    const list = sorted(all.filter(r => r.s === 'released' && r.d.length === 10 && r.b === 'r')).slice(0, RECENT);
    return list.length < 4 ? '' : `<section class="group" id="recent"><h2>Recent releases <button type="button" class="more-link" data-act="stat" data-id="released">View all released</button></h2><div class="grid ${layout}">${list.map(card).join('')}</div></section>`;
  }

  /* ---------------- views ---------------- */
  const plural = (n, one) => `${n.toLocaleString('en')} ${one}${n === 1 ? '' : 's'}`;
  const filtering = () => !!(st.q || FACETS.some(k => st[k]));
  const NO_MATCH = () => `<div class="empty"><p>No releases match ${st.q ? `“${esc(st.q)}”` : 'these filters'}.</p><button type="button" class="btn" data-act="clear">Clear search and filters</button></div>`;
  const ICON_SHARE = '<svg width="17" height="17" viewBox="0 0 18 18" aria-hidden="true"><path d="M9 11.5V2.5M5.5 6 9 2.5 12.5 6M4 9.5v5.5h10V9.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';

  function progress() {
    const m = new Map();
    db.releases.forEach(r => {
      if (!r.m || r.s !== 'released' && ownOf(r) !== 'have') return;
      const key = `${BRANDS[r.brand].name} ${r.k} ${r.m}`, x = m.get(key) || { key, view: r.brand, make: r.k, model: r.m, have: 0, total: 0 };
      x.total++; if (ownOf(r) === 'have') x.have++;
      m.set(key, x);
    });
    return [...m.values()].filter(x => x.have).sort((a, b) => b.have / b.total - a.have / a.total || b.total - a.total || a.key.localeCompare(b.key)).slice(0, 40);
  }
  let bars = [];
  function collectionHead(have, want) {
    const head = `<section class="coll-head"><div><h2>My collection</h2><p>${have.length} owned · ${want.length} on wishlist. Your collection is stored in this browser only. Save a backup to keep a copy or move it to another device.</p></div>
      <div class="coll-acts"><button type="button" class="btn" data-act="shareList" data-id="all">${ICON_SHARE}Share collection</button>${have.length && want.length ? `<button type="button" class="btn" data-act="shareList" data-id="want">Share wishlist</button>` : ''}<button type="button" class="btn" data-act="exportColl">Save backup</button><button type="button" class="btn" data-act="importColl">Restore backup</button>${beforeAdd ? `<button type="button" class="btn" data-act="undoAdd">Undo</button>` : ''}<button type="button" class="btn danger" data-act="clearColl">Clear</button></div></section>`;
    bars = filtering() || !have.length ? [] : progress();
    return head + (!bars.length ? '' : `<section class="prog" aria-label="Progress by model"><h3>Progress by model</h3><ul>${bars.map((x, i) => {
      const done = x.have === x.total, inner = `<span class="prog-k">${esc(x.key)}</span><span class="prog-n">${x.have} of ${x.total}</span><span class="prog-bar" aria-hidden="true"><i style="width:${Math.round(x.have / x.total * 100)}%"></i></span><span class="prog-go">${done ? 'Complete' : `Show ${x.total - x.have} missing`}</span>`;
      return `<li>${done ? `<div class="prog-row done">${inner}</div>` : `<button type="button" class="prog-row" data-act="missing" data-id="${i}">${inner}</button>`}</li>`;
    }).join('')}</ul></section>`);
  }
  function sharedHead(have, want) {
    const news = have.some(r => ownOf(r) !== 'have') || want.some(r => !ownOf(r));
    const btn = beforeAdd ? `<button type="button" class="btn" data-act="undoAdd">Undo</button>` : news ? `<button type="button" class="btn" data-act="addList">Add to my collection</button>` : '';
    return `<section class="coll-head"><div><h2>Shared list</h2><p>${[have.length && `${have.length} owned`, want.length && `${want.length} on wishlist`].filter(Boolean).join(' · ')}. ${beforeAdd ? 'Added to your collection.' : news ? 'Labels on the photos show the status in your own collection.' : 'All of these releases are already in your collection.'}</p></div>
      <div class="coll-acts">${btn}<button type="button" class="btn" data-view="collection">My collection</button></div></section>`;
  }
  function renderView(all) {
    const view = $('#view'), list = all.filter(r => matches(r));
    const count = filtering() && list.length ? `<p class="status" role="status">Showing ${list.length.toLocaleString('en')} of ${plural(all.length, 'release')}${st.q && looking().fixed ? ` for “${esc(looking().fixed)}”` : ''}</p>` : '';
    near.disconnect();
    if (inList()) {
      const kind = r => st.view === 'shared' ? (shared.have.includes(r.id) ? 'have' : 'want') : ownOf(r);
      const have = all.filter(r => kind(r) === 'have'), want = all.filter(r => kind(r) === 'want');
      setPlan([['have', 'Owned', have], ['want', 'Wishlist', want]].map(([k, label, items]) => ({ k, label, items: sorted(items.filter(r => matches(r))) })).filter(g => g.items.length));
      view.innerHTML = !all.length ? `<div class="empty"><p><b>Your collection is empty.</b></p><p>Open a release and select “Add to collection” or “Add to wishlist”. This page then shows your progress by model, with options to share and back up your collection.</p><div class="coll-empty-acts"><button type="button" class="btn" data-view="all">Browse releases</button><button type="button" class="btn" data-act="importColl">Restore backup</button></div></div>`
        : count + (st.view === 'shared' ? sharedHead(have, want) : collectionHead(have, want)) + (plan.length ? LIST : NO_MATCH());
    } else {
      setPlan(grouped(sorted(list)));
      view.innerHTML = list.length ? count + recent(all) + LIST : NO_MATCH();
    }
    drawMore(); if ($('#more')) near.observe($('#more'));
    renderJump();
  }
  function renderStats(all) {
    const mine = inList() ? db.releases : all, models = new Set(mine.filter(r => r.m).map(r => r.k + r.m)).size, owned = mine.filter(r => ownOf(r) === 'have').length;
    const is = s => mine.filter(r => r.s === s).length, exclusives = mine.filter(r => LIMITS.includes(r.t)).length;
    const items = [
      { id: 'all', cls: 'all', n: mine.length, label: 'Total releases', sub: [`${models} models`, owned && `${owned} owned`].filter(Boolean).join(' · ') },
      { id: 'preorder', cls: 'po', n: is('preorder'), label: 'Pre-orders', on: st.status === 'preorder' },
      { id: 'released', cls: 'rel', n: is('released'), label: 'Released', on: st.status === 'released' },
      { id: EXCLUSIVE, cls: 'exc', n: exclusives, label: 'Exclusives', on: st.kind === EXCLUSIVE }
    ];
    $('#stats').innerHTML = items.map(c => `<button type="button" class="stat ${c.cls}${c.on ? ' on' : ''}" data-act="stat" data-id="${c.id}" aria-pressed="${!!c.on}">
      <span class="stat-n">${c.n.toLocaleString('en')}</span><span class="stat-row"><span class="stat-k">${c.label}</span>${c.sub ? `<span class="stat-sub">${c.sub}</span>` : ''}</span></button>`).join('');
  }
  function renderAll() {
    const all = scope();
    renderTabs(); renderStats(all); renderRanges(); renderControls(all); renderView(all); writeHash();
    $('#snap').textContent = db.updated ? 'Updated ' + fmtDate(db.updated.slice(0, 7)) + ' · ' : '';
  }

  /* ---------------- the collection ---------------- */
  function shareList(which) {
    const p = listParams(new URLSearchParams({ view: 'shared' }), { have: which === 'want' ? [] : collIds('have'), want: collIds('want') });
    share(which === 'want' ? 'My diecast wishlist' : 'My diecast collection', `${DW.BASE}#${p}`);
  }
  function addList() {
    beforeAdd = Object.assign({}, coll);
    shared.want.forEach(id => { if (!coll[id]) coll[id] = 'want'; });
    shared.have.forEach(id => { coll[id] = 'have'; });
    saveColl(); renderAll();
  }
  function undoAdd() { coll = beforeAdd; beforeAdd = null; saveColl(); renderAll(); }
  function showMissing(x) { Object.assign(st, NO_FILTERS, { view: x.view, make: x.make, model: x.model, own: 'missing', status: 'released' }); renderAll(); toResults(); }
  // iPhones and iPads can delete what a site has saved after about a week without a visit, and collections are kept only there.
  // So people with releases saved there are asked to back up: once a day at most, and not while their last backup is still up to date.
  const onApple = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  function offerBackup() {
    if (!onApple || navigator.standalone || !Object.keys(coll).length || document.querySelector('dialog[open]')) return;
    try {
      const today = new Date().toLocaleDateString('en-CA');
      if (localStorage.getItem('dw-backup-asked') === today || localStorage.getItem('dw-backup') === JSON.stringify(coll)) return;
      localStorage.setItem('dw-backup-asked', today);
    } catch (e) { return; }
    $('#tip').showModal();
  }
  function exportColl() {
    try { localStorage.setItem('dw-backup', JSON.stringify(coll)); } catch (e) {}
    const blob = new Blob([JSON.stringify({ have: collIds('have'), want: collIds('want') }, null, 2)], { type: 'application/json' });
    const a = Object.assign(document.createElement('a'), { href: URL.createObjectURL(blob), download: `diecast-collection-${new Date().toLocaleDateString('en-CA')}.json` });
    a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }
  function importColl() {
    const inp = Object.assign(document.createElement('input'), { type: 'file', accept: '.json,application/json' });
    inp.onchange = () => {
      const f = inp.files && inp.files[0]; if (!f) return;
      f.text().then(txt => {
        let parsed;
        try { parsed = JSON.parse(txt); } catch (e) { return toast('This file is not a valid backup'); }
        if (!parsed || typeof parsed !== 'object') return toast('This file is not a valid backup');
        const next = {};
        for (const k of ['want', 'have']) (Array.isArray(parsed[k]) ? parsed[k] : []).forEach(id => { if (byId.has(id)) next[id] = k; });
        if (!Object.keys(next).length) return toast('No releases found in this file');
        // Adds to what is here, never removes: a release you own stays owned even if the file says wishlist
        const added = Object.keys(next).filter(id => coll[id] !== next[id] && coll[id] !== 'have');
        if (!added.length) return toast('All releases in this file are already in your collection');
        const before = Object.assign({}, coll);
        added.forEach(id => { coll[id] = next[id]; });
        beforeAdd = before; saveColl(); renderAll();
        toast(`${plural(added.length, 'release')} restored`);
      }).catch(() => toast('The file could not be read'));
    };
    inp.click();
  }
  let clearArmed = 0;
  function clearColl(btn) {
    if (!btn.dataset.armed) {
      btn.dataset.armed = '1'; btn.textContent = 'Confirm clear';
      clearTimeout(clearArmed);
      clearArmed = setTimeout(() => { if (btn.isConnected) { delete btn.dataset.armed; btn.textContent = 'Clear'; } }, 3000);
      return;
    }
    clearTimeout(clearArmed);
    coll = {}; beforeAdd = null; saveColl(); renderAll();
    toast('Collection cleared');
  }

  /* ---------------- going to a release and back ---------------- */
  // Every release has its own page (r/<id>/). This remembers the list for it: the order for Previous and Next, and the spot to come back to.
  function keepPlace() { if (flat.length) note('dw-list', { at: location.hash, y: scrollY, drawn, ids: flat }); }
  let pin = () => {};
  addEventListener('pagehide', keepPlace);
  function backToPlace() {
    const nav = performance.getEntriesByType('navigation')[0], was = note('dw-list');
    if (!nav || nav.type !== 'back_forward' || !was || was.at !== location.hash) return;
    drawTo(was.drawn || 0);
    const go = () => scrollTo({ top: was.y, behavior: 'instant' });
    go(); pin(); go();                              // the search bar gets lower once it sticks to the top
    offerBackup();
  }
  // The photo grows into the release's page and shrinks back into its card
  function namePhoto(id) {
    document.querySelectorAll('.thumb[style]').forEach(t => t.removeAttribute('style'));
    const c = id && document.querySelector(`.card[data-id="${CSS.escape(id)}"] .thumb`); if (c) c.style.viewTransitionName = 'car-photo';
  }
  addEventListener('pagereveal', e => {
    const from = e.viewTransition && window.navigation && navigation.activation && navigation.activation.from, m = from && /\/r\/([^/]+)\/$/.exec(new URL(from.url).pathname);
    if (m) namePhoto(decodeURIComponent(m[1]));
  });
  // The browser may keep this page as it was. The collection can have changed on a release's page, or in another tab.
  function collChanged() {
    const now = DW.readColl(); if (JSON.stringify(now) === JSON.stringify(coll) || !db.releases.length) return;
    coll = now; beforeAdd = null;
    const y = scrollY, n = drawn; renderAll(); drawTo(n); scrollTo({ top: y, behavior: 'instant' });
  }
  addEventListener('pageshow', e => { note('dw-step', null); if (e.persisted) { collChanged(); offerBackup(); } });
  addEventListener('storage', e => { if (e.key === 'dw-collection' || e.key === null) collChanged(); });

  /* ---------------- clicks and keys ---------------- */
  const narrow = matchMedia('(max-width: 720px)');
  let filtersAnim = null;
  function setFilters(open) {
    const c = $('#controls'), panel = $('#filters');
    $('#filtersBtn').setAttribute('aria-expanded', open);
    if (filtersAnim) { filtersAnim.cancel(); filtersAnim = null; }
    if (open || reduceMotion() || !c.classList.contains('open')) { c.classList.toggle('open', open); return; }
    const a = filtersAnim = panel.animate([{ opacity: 1, transform: 'none' }, { opacity: 0, transform: 'translateY(-4px) scale(.97)' }], { duration: 160, easing: 'cubic-bezier(.4,0,1,1)' });
    Promise.race([a.finished.catch(() => {}), new Promise(r => setTimeout(r, 240))]).then(() => {
      if (filtersAnim !== a) return;
      c.classList.remove('open'); a.cancel(); filtersAnim = null;
    });
  }
  document.addEventListener('click', e => {
    if (!$('#controls').classList.contains('open') || narrow.matches || !e.target.isConnected || e.target.closest('#filters,#filtersBtn')) return;
    setFilters(false);
    if (!e.target.closest('#controls')) { e.stopPropagation(); e.preventDefault(); }
  }, true);
  function setView(v) {
    if (BRANDS[v] !== brand() || v !== st.view) Object.assign(st, { range: '', kind: '', at: '', version: '', scale: '', maker: '' });   // these mean something else at another maker
    st.view = v;
    if (inList()) Object.assign(st, NO_FILTERS);
  }
  document.addEventListener('click', e => {
    const t = e.target.closest('[data-act],[data-view],.card');
    if (!t) return;
    if (t.dataset.view) { e.preventDefault(); setView(t.dataset.view); if (t.classList.contains('brand')) Object.assign(st, DEFAULTS); renderAll(); scrollTo(0, 0); if (st.view === 'collection') offerBackup(); return; }
    if (t.classList.contains('card')) {
      if (e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;   // opens in a new tab or window
      keepPlace(); note('dw-step', 1); namePhoto(t.dataset.id); return;
    }
    const id = t.dataset.id;
    switch (t.dataset.act) {
      case 'filters': setFilters(!!filtersAnim || !$('#controls').classList.contains('open')); break;
      case 'clear': clearFilters(); break;
      case 'stat': pickStat(id); toResults(); break;
      case 'range': st.range = id; renderAll(); break;
      case 'unchip': st[id] = ''; if (id === 'make') st.model = ''; renderAll(); break;
      case 'layout': setLayout(id); break;
      case 'shareList': shareList(id); break;
      case 'exportColl': exportColl(); break;
      case 'tip': $('#tip').close(); if (id === 'save') exportColl(); break;
      case 'importColl': importColl(); break;
      case 'clearColl': clearColl(t); break;
      case 'missing': showMissing(bars[+id]); break;
      case 'addList': addList(); break;
      case 'undoAdd': undoAdd(); break;
      case 'top': scrollTo({ top: 0, behavior: reduceMotion() ? 'auto' : 'smooth' }); break;
    }
  });
  function toResults() {
    const c = $('#controls'), head = $('.top');
    const headH = getComputedStyle(head).position === 'sticky' ? head.offsetHeight : 0;
    const y = c.getBoundingClientRect().top + scrollY - headH - 8;
    if (scrollY > y || $('#view').getBoundingClientRect().top > innerHeight * 0.75) scrollTo({ top: y, behavior: reduceMotion() ? 'auto' : 'smooth' });
  }
  function setLayout(v) {
    layout = v === 'list' ? 'list' : 'grid';
    try { localStorage.setItem('dw-layout', layout); } catch (e) {}
    renderAll();
  }
  function clearFilters() { Object.assign(st, NO_FILTERS); renderAll(); }
  function pickStat(id) {
    if (inList()) st.view = 'all';
    if (id === 'all') return clearFilters();
    if (id === EXCLUSIVE) Object.assign(st, { kind: st.kind === EXCLUSIVE ? '' : EXCLUSIVE });
    else st.status = st.status === id ? '' : id;
    renderAll();
  }
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && $('#controls').classList.contains('open') && !document.querySelector('dialog[open]')) { setFilters(false); $('#filtersBtn').focus(); }
    if (e.key === '/' && !e.metaKey && !e.ctrlKey && !e.altKey && !document.querySelector('dialog[open]') && !e.target.closest('input,select,textarea,[contenteditable]')) { e.preventDefault(); $('#q').focus(); $('#q').select(); }
  });
  $('#q').addEventListener('keydown', e => { if (e.key === 'Escape' && e.target.value) { e.preventDefault(); e.target.value = ''; st.q = ''; renderAll(); } });
  let qWait = 0;
  $('#q').addEventListener('input', e => { clearTimeout(qWait); qWait = setTimeout(() => { st.q = e.target.value.trim() ? e.target.value : ''; renderAll(); }, 120); });
  $('#filters').addEventListener('change', e => {
    const k = e.target.id.slice(2); if (!(k in st)) return;
    st[k] = e.target.value;
    if (k === 'make') st.model = '';
    renderAll();
  });
  $('#jump').addEventListener('change', e => { const v = e.target.value; e.target.value = ''; if (v) jumpTo(v); });
  for (const e of ['popstate', 'hashchange']) addEventListener(e, () => {   // after Back, Forward or a new address: show what it says
    if (!db.releases.length || location.hash.slice(1) === listAt) return;
    Object.assign(st, DEFAULTS); readHash(); renderAll();
  });

  const toTop = $('#toTop');
  let topRaf = 0;
  addEventListener('scroll', () => {
    if (topRaf) return;
    topRaf = requestAnimationFrame(() => { topRaf = 0; const on = scrollY > 900; toTop.classList.toggle('on', on); toTop.tabIndex = on ? 0 : -1; });
  }, { passive: true });
  (() => {
    const c = $('#controls'), head = $('.top');
    const syncHead = () => document.documentElement.style.setProperty('--head-h', (getComputedStyle(head).position === 'sticky' ? head.offsetHeight : 0) + 'px');
    syncHead();
    if (window.ResizeObserver) new ResizeObserver(syncHead).observe(head);
    let raf = 0;
    const check = pin = () => { raf = 0; syncHead(); const pinTop = parseFloat(getComputedStyle(c).top); c.classList.toggle('stuck', scrollY > 0 && !isNaN(pinTop) && getComputedStyle(c).position === 'sticky' && c.getBoundingClientRect().top <= pinTop + 0.5); };
    addEventListener('scroll', () => { if (!raf) raf = requestAnimationFrame(check); }, { passive: true });
    addEventListener('resize', check);
  })();
  const setPlaceholder = () => { $('#q').placeholder = narrow.matches ? 'Search' : 'Search name, model or code'; };
  setPlaceholder(); narrow.addEventListener('change', setPlaceholder);

  // People who keep a collection can open the releases in it without internet (at a show, say)
  function saveForOffline() {
    const sw = navigator.serviceWorker, c = navigator.connection, ids = Object.keys(coll).filter(id => byId.has(id));
    if (!sw || c && c.saveData || !ids.length) return;
    sw.ready.then(reg => reg.active && reg.active.postMessage({ save: ids.slice(0, 800).map(id => DW.BASE + carUrl(id)), mark: db.updated + ids.length })).catch(() => {});
  }

  // Tried up to three times: a request can get lost on a weak signal
  const get = (url, left = 2) => fetch(url, { cache: 'no-cache' }).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
    .catch(err => { if (!left) throw err; return new Promise(r => setTimeout(r, 400)).then(() => get(url, left - 1)); });
  Promise.all(Object.keys(BRANDS).map(id => get(`data/${id}.json`).then(d => [id, d])))
    .then(all => {
      db.meta = Object.fromEntries(all);
      db.updated = all.map(([, d]) => d.updated).sort().at(-1);
      // Left out of the files when empty, to keep them small
      const EMPTY = { c: '', k: '', m: '', d: '', b: '', x: '', l: 0, w: [], v: [], p: 0, q: 2, e: '1:64', pb: '', nd: 0, df: 0, h: 0, a: '', t: 'Regular', s: 'released' };
      db.releases = all.flatMap(([id, d]) => d.releases.map(r => { const o = Object.assign({ brand: id }, EMPTY, r); o.sk = sortKey(o.d) + (o.i ? 'T' + o.i : '');   // the day and, where a shop's time stamp gives it, the minute
         byId.set(o.id, o); return o; }));
      readHash(); renderAll(); backToPlace(); saveForOffline();
    })
    .catch(err => {
      console.error(err);
      $('#view').innerHTML = `<div class="empty"><b>The releases could not be loaded.</b><br>Check your internet connection and refresh the page.${location.protocol === 'file:' ? '<br><br>Browsers block reading data files when a page is opened straight from disk. Double-click <b>test-local.bat</b> instead.' : ''}</div>`;
    });
})();
