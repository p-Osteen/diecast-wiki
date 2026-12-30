// Makes everything the website needs from the merged catalogue:
//   data/<brand>.json  what the list loads · r/<id>/  one page per release · models/<model>/  one per model · r/  all releases by model
//   js/counts.js and data/order.json  the numbers on those pages · tools/SOURCES.md  the sources per brand · 404.html · sitemap.xml · robots.txt
// Run after tools/catalogue/merge.py and photos.py, or use tools/update.py, which runs all of them.
import { readFileSync, writeFileSync, mkdirSync, rmSync, existsSync, readdirSync } from 'node:fs';
import { dirname } from 'node:path';

const SITE = (process.env.SITE_URL || 'https://p-osteen.github.io/diecast-wiki/').replace(/\/?$/, '/');
const catalogue = JSON.parse(readFileSync('cache/catalogue.json', 'utf8')), info = JSON.parse(readFileSync('cache/sources.json', 'utf8'));
const photos = existsSync('data/photos.json') ? JSON.parse(readFileSync('data/photos.json', 'utf8')) : {};
const BRANDS = Object.values(info.brands), idOf = Object.fromEntries(BRANDS.map(b => [b.name, b.id])), SOURCES = info.sources;
const NAMES = BRANDS.map(b => b.name), updated = info.read;

const MONTHS = ['January','February','March','April','May','June','July','August','September','October','November','December'];
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const slug = s => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
const num = n => Number(n).toLocaleString('en'), many = (n, one) => `${num(n)} ${one}${n === 1 ? '' : 's'}`;
function when(d) {
  let m;
  if ((m = /^(\d{4})-(\d{2})(?:-(\d{2}))?$/.exec(d || ''))) return `${m[3] ? +m[3] + ' ' : ''}${MONTHS[+m[2] - 1]} ${m[1]}`;
  if ((m = /^(\d{4})-(Q[1-4])$/.exec(d || ''))) return `${m[2]} ${m[1]}`;
  return d || '';
}
const cut = (s, n) => s.length <= n ? s : s.slice(0, n - 1).replace(/\s+\S*$/, '').replace(/[\s,.:;–-]+$/, '') + '…';

/* ---------------- photos ---------------- */
// All photos are WebP copies in img/releases/<id>/, made and checked by tools/catalogue/photos.py
const fileOf = (r, name) => `img/releases/${encodeURIComponent(r.id)}/${name}.webp`;
const onDisk = (r, name) => existsSync(`img/releases/${r.id}/${name}.webp`);
const shotsOf = new Map(), chaseOf = new Map();
for (const r of catalogue) {
  const p = photos[r.id] || {};
  const shots = (p.photos || []).map((x, i) => ({ file: fileOf(r, i + 1), source: x.source, ok: onDisk(r, i + 1) })).filter(x => x.ok);
  const chase = (p.chase || []).map(x => ({ file: fileOf(r, 'c1'), source: x.source })).filter(() => onDisk(r, 'c1'));
  shotsOf.set(r, shots.length ? shots : chase); chaseOf.set(r, shots.length ? chase : []);
}
const gallery = r => shotsOf.get(r), isLeadChase = r => gallery(r).length && gallery(r)[0].file.endsWith('/c1.webp');
const hasThumb = r => gallery(r).length > 0 && existsSync(`img/thumbs/${r.id}.webp`);

/* ---------------- what the list loads ---------------- */
const BASIS = { release: 'r', planned: 'p', 'first seen in shops': 's', "maker's shop": 'm', announced: 'a', '': '' };
const VERSIONS = ['LHD', 'RHD', 'Blister', 'Box', 'Mijo Exclusives packaging', 'Chase'];
const versionsOf = r => { const k = Object.keys(r.versions); return [...VERSIONS.filter(v => k.includes(v)), ...k.filter(v => !VERSIONS.includes(v)).sort()]; };
for (const b of BRANDS) {
  const releases = catalogue.filter(r => r.brand === b.name).map(r => {
    const o = { id: r.id, c: r.code, n: r.name, k: r.make, m: r.model, g: r.range, t: r.type, s: r.status, d: r.date || '', i: r.at ? r.at.slice(11) : '', b: BASIS[r.basis], x: r.exclusive, l: r.limited || 0, w: r.with, v: versionsOf(r).map(v => / packaging$/.test(v) && !/^Mijo/.test(v) ? 'James Bond language pack' : v).filter((v, i, a) => a.indexOf(v) === i),
      p: gallery(r).length + chaseOf.get(r).length, e: r.scale, pb: r.maker || '', h: hasThumb(r) ? 1 : 0, a: (r.also || []).join(' ') };
    const EMPTY = { e: '1:64', t: 'Regular', s: 'released' };
    for (const k in o) if (k !== 'id' && (o[k] === EMPTY[k] || !(k in EMPTY) && (!o[k] || Array.isArray(o[k]) && !o[k].length))) delete o[k];
    return o;
  });
  writeFileSync(`data/${b.id}.json`, `{"updated":${JSON.stringify(updated)},"ranges":${JSON.stringify(b.ranges)},"types":${JSON.stringify(b.types)},"releases":[\n${releases.map(r => JSON.stringify(r)).join(',\n')}\n]}\n`);
}

/* ---------------- pages ---------------- */
const icon = (d, w = 1.8, n = 17) => `<svg width="${n}" height="${n}" viewBox="0 0 18 18" aria-hidden="true"><path d="${d}" fill="none" stroke="currentColor" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
const PREV = icon('M11 4L6 9l5 5', 2), NEXT = icon('M7 4l5 5-5 5', 2), SHARE = icon('M9 11.5V2.5M5.5 6 9 2.5 12.5 6M4 9.5v5.5h10V9.5');
const HAVE = '<svg width="13" height="13" viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8.5l3.2 3.2L13 4.8" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const WANT = '<svg width="13" height="13" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 14s-5.5-3.3-5.5-7.2A3 3 0 0 1 8 4.6a3 3 0 0 1 5.5 2.2C13.5 10.7 8 14 8 14Z" fill="currentColor"/></svg>';
const LENS = '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M6.5 1.5a5 5 0 1 0 3.1 8.9l3.5 3.5 1.1-1.1-3.5-3.5A5 5 0 0 0 6.5 1.5Zm0 1.5a3.5 3.5 0 1 1 0 7 3.5 3.5 0 0 1 0-7ZM5.75 4.5v1.25H4.5v1.5h1.25V8.5h1.5V7.25H8.5v-1.5H7.25V4.5Z" fill="currentColor"/></svg>';
const THEME = '<svg class="i-moon" width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M13.5 9.6A5.8 5.8 0 0 1 6.4 2.5a5.8 5.8 0 1 0 7.1 7.1Z" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/></svg><svg class="i-sun" width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="3" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M8 1.5v1.6M8 12.9v1.6M1.5 8h1.6M12.9 8h1.6M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M3.4 12.6l1.1-1.1M11.5 4.5l1.1-1.1" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>';
const CSP = "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; manifest-src 'self'; worker-src 'self'; base-uri 'self'; form-action 'none'";

const files = new Map(), save = (path, text) => files.set(path, text);
const ld = o => `<script type="application/ld+json">${JSON.stringify({ '@context': 'https://schema.org', ...o }).replace(/</g, '\\u003c')}</script>`;
const relUrl = r => `r/${encodeURIComponent(r.id)}/`;
const hash = o => `#${new URLSearchParams(o)}`;

// `up` leads from the page to the wiki's front page: '../../' for r/<id>/
function shell({ title, desc, path, up, img = `${SITE}img/icons/icon-512.png`, type = 'website', head = '', body, car = '', back = 'All releases', backTo = '' }) {
  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta http-equiv="Content-Security-Policy" content="${CSP}">
<title>${esc(title)}</title>
<meta name="description" content="${esc(desc)}">
<meta name="robots" content="${path === '404.html' ? 'noindex' : 'max-image-preview:large'}">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#ffffff">
<link rel="canonical" href="${esc(SITE + path)}">
<link rel="icon" href="${up}img/icons/icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="${up}img/icons/apple-touch-icon.png">
<meta property="og:type" content="${type}">
<meta property="og:site_name" content="Diecast Wiki">
<meta property="og:title" content="${esc(title.replace(/ \| Diecast Wiki$/, ''))}">
<meta property="og:description" content="${esc(desc)}">
<meta property="og:url" content="${esc(SITE + path)}">
<meta property="og:image" content="${esc(img)}">
<meta name="twitter:card" content="${img.includes('/icons/') ? 'summary' : 'summary_large_image'}">
<link rel="manifest" href="${up}manifest.webmanifest">
<script src="${up}js/site.js"></script>
<link rel="stylesheet" href="${up}css/style.css">
<link rel="stylesheet" href="${up}css/page.css">
${head}
</head>
<body${car && ' class="is-car"'}>
<header class="top"><div class="wrap top-inner">
  ${car && `<a class="tback" href="${up}${esc(backTo)}" data-act="back">${PREV}<span>${esc(back)}</span></a>`}<a class="brand" href="${up}"><img class="logo" src="${up}img/icons/icon.svg" alt="" width="32" height="32"><strong>Diecast Wiki</strong></a>
  <nav class="tabs" aria-label="Brands"><a href="${up}">All<span class="wide">releases</span> <span class="tcount" data-n="all"></span></a>${BRANDS.map(b => `<a href="${up}#view=${b.id}">${esc(b.name)} <span class="tcount" data-n="${b.id}"></span></a>`).join('')}<a href="${up}#view=collection"><span class="wide">My </span><span class="cap">collection</span> <span class="tcount" id="myCount"></span></a></nav><script src="${up}js/counts.js"></script>
  <button type="button" class="theme-btn" id="themeBtn" data-act="theme" aria-label="Switch theme" title="Switch theme">${THEME}</button>
</div></header>
<main class="wrap page${car && ' car'}"${car && ` data-id="${esc(car)}"`}>
${body}
</main>
<footer class="wrap foot"><a href="${up}">Search and filter</a> · <a href="${up}r/">All releases by model</a> · Unofficial fan site. Images belong to their owners.</footer>${car && `\n<dialog id="zoom" class="zoom" aria-label="Photo zoom"></dialog>\n<script src="${up}js/car.js"></script>`}
</body>
</html>
`;
}
const crumbs = (up, list) => ({
  html: `<nav class="pcrumb" aria-label="You are here">${list.map(([n, u], i) => i < list.length - 1 ? `<a href="${esc(up + u)}">${esc(n)}</a><span aria-hidden="true">›</span>` : `<span aria-current="page">${esc(n)}</span>`).join('')}</nav>`,
  ld: ld({ '@type': 'BreadcrumbList', itemListElement: list.filter(([, u]) => !u.includes('#')).map(([n, u], i) => ({ '@type': 'ListItem', position: i + 1, name: n, item: SITE + u })) })
});

// One group per make and model, over all brands
const models = new Map();
for (const r of catalogue) {
  if (!r.model) continue;
  const name = r.model.startsWith(r.make) ? r.model : `${r.make} ${r.model}`, key = slug(name);
  if (!models.has(key)) models.set(key, { key, name, make: r.make, list: [] });
  models.get(key).list.push(r); r.group = models.get(key);
}
const groups = [...models.values()].sort((a, b) => a.name.localeCompare(b.name, 'en', { numeric: true }));
const byBrand = Object.fromEntries(NAMES.map(b => [b, catalogue.filter(r => r.brand === b)]));   // newest first already
const cardsOf = (list, up) => `<ul class="pgrid">${list.map(r => `<li><a href="${esc(up + relUrl(r))}"><span class="pimg">${hasThumb(r) ? `<img src="${up}img/thumbs/${esc(encodeURIComponent(r.id))}.webp" alt="" loading="lazy" decoding="async">` : ''}</span><b>${esc(r.name)}</b><small>${esc([r.code, r.type].filter(Boolean).join(' · '))}</small></a></li>`).join('')}</ul>`;
const tidy = s => esc(s).replace(/ – /g, '\u00a0– ');
const STATUS = { announced: 'Announced', preorder: 'Pre-order', released: 'Released', cancelled: 'Cancelled' };
const KIND = { official: 'Maker', catalogue: 'Catalogue', wiki: 'Fan wiki', distributor: 'Distributor', news: 'News', shop: 'Shop' };
const RANK = ['official', 'catalogue', 'wiki', 'distributor', 'news', 'shop'];
const owners = r => [...new Set(Object.keys(r.evidence).map(s => SOURCES[s].owner || s))];

const WHEN = { planned: 'Expected', 'first seen in shops': 'In shops by' };
// What is not certain about a release, as one short row among its details
function noteOf(r) {
  const n = [];
  if (r.status === 'cancelled') n.push(r.why ? `Cancelled: ${r.why.replace(/^cancell?ed[\s:,-]*/i, '').replace(/[.\s]+$/, '') || 'before it was released'}` : 'Announced, but cancelled before it was released');
  else if (r.level === 1) n.push('Not confirmed yet, listed in one place only');
  const other = [...new Set(Object.values(r.dates).map(d => when(d.slice(0, 7))))].filter(d => d !== when((r.date || '').slice(0, 7)));
  if (other.length) n.push(`The release date is also given as ${other.join(' and ')}`);
  return n.join('. ');
}

for (const brand of NAMES) byBrand[brand].forEach((r, at) => {
  const up = '../../', id = idOf[brand], group = r.group, shots = gallery(r), lead = shots[0], more = shots.length > 1;
  const url = relUrl(r), scale = r.scale && r.scale !== '?' ? r.scale : '';
  const link = (o, text) => `<a class="kvlink" href="${up}${esc(hash({ view: id, ...o }))}">${esc(text)}</a>`;
  const row = (k, v) => v ? `<dt>${k}</dt><dd>${v}</dd>` : '';
  const what = r.type === 'Regular' ? 'regular release' : r.type.toLowerCase();
  const desc = cut([`${r.name}: ${brand} ${scale} diecast model, ${what}.`, r.code && `Product code ${r.code}.`, r.date && r.status === 'cancelled' ? 'Cancelled.' : `${r.basis === 'announced' ? 'Announced' : r.status === 'preorder' || r.status === 'announced' ? 'Expected' : 'Released'} ${when(r.date)}.`, r.limited && `Limited to ${num(r.limited)} pieces.`].filter(Boolean).join(' ').replace(/ {2,}/g, ' '), 160);
  const c = crumbs(up, [['Home', ''], group ? [group.name, `models/${group.key}/`] : ['All releases', 'r/'], [r.name, url]]);
  const others = group ? group.list.filter(x => x !== r).sort((a, b) => (b.brand === brand) - (a.brand === brand) || String(b.date || '').localeCompare(String(a.date || ''))) : [];
  const near = [byBrand[brand][at - 1], byBrand[brand][at + 1]], thumb = `${up}img/thumbs/${esc(encodeURIComponent(r.id))}.webp`, alt = `${r.name}, ${brand} diecast`;
  const chase = chaseOf.get(r);
  save(`${url}index.html`, shell({
    car: r.id, title: `${cut(r.name, 70)}${r.code ? ` (${r.code})` : ''} | Diecast Wiki`, desc, path: url, up, type: 'article', img: hasThumb(r) ? SITE + lead.file : undefined, head: c.ld, back: brand, backTo: hash({ view: id }),
    body: `<div class="cbar"><a class="cback" href="${up}${esc(hash({ view: id }))}" data-act="back">${PREV}<span>${esc(brand)}</span></a>${c.html}</div>
<div class="cmain">
  <div>${shots.length ? `<div class="gallery">
    <div class="gmain" id="gMain" role="group" aria-roledescription="carousel" aria-label="Photos">
      <div class="gtrack" id="gTrack">${shots.map((p, i) => `<div class="gslide"${i ? '' : ` style="--ph:url('${thumb}');--th:url('${thumb}')"`}><img src="${up}${esc(p.file)}" alt="${esc(i ? `${alt}, photo ${i + 1}` : alt)}" draggable="false" ${i ? 'decoding="async" loading="lazy"' : 'fetchpriority="high"'}></div>`).join('')}</div>${more ? `
      <button type="button" class="gnav prev off" data-act="gStep" data-id="-1" aria-label="Previous photo" aria-hidden="true" tabindex="-1">${PREV}</button><button type="button" class="gnav next" data-act="gStep" data-id="1" aria-label="Next photo">${NEXT}</button><span class="gpos" id="gPos" aria-live="polite">1 / ${shots.length}</span>` : ''}
      <button type="button" class="gzoom" data-act="zoom" aria-label="Zoom photo">${LENS}</button>
    </div>${more ? `
    <div class="gthumbs">${shots.map((p, i) => `<button type="button" class="gthumb${i ? '' : ' on'}" data-act="gPick" data-id="${i}" aria-label="Show photo ${i + 1}"><img src="${i ? up + esc(p.file) : thumb}" alt="" loading="lazy" decoding="async"></button>`).join('')}</div>` : ''}</div>` : '<div class="gallery"><div class="gmain"><div class="noimg">Image not available</div></div></div>'}
  </div>
  <div class="cinfo">
    <p class="cpills"><span class="pill type ${r.type === 'Regular' ? 'Regular' : 'Special'}">${esc(r.type)}</span><span class="pill st ${r.status}"><i></i>${STATUS[r.status]}</span></p>
    <h1>${tidy(r.name)}</h1>
    <div class="own-row" role="group" aria-label="My collection">
      <button type="button" class="ownbtn have" data-act="own" data-id="have" aria-pressed="false">${HAVE}<span><span class="verb">Add to </span>collection</span></button>
      <button type="button" class="ownbtn want" data-act="own" data-id="want" aria-pressed="false">${WANT}<span><span class="verb">Add to </span>wishlist</span></button>
      <button type="button" class="ownbtn sharebtn" data-act="share" aria-label="Share this release" title="Share">${SHARE}</button>
    </div>
    <dl class="kv">${[
      r.code ? `<dt>Product code</dt><dd class="sku">${esc(r.code)}</dd>` : row('Product code', '<span class="approx">Not known</span>'),
      row('Brand', `${link({}, brand)} · ${link({ range: r.range }, r.range)}`),
      row('Model', [r.make && link({ make: r.make }, r.make), r.model && link({ make: r.make, model: r.model }, r.model)].filter(Boolean).join(' · ')),
      row('Announced', r.basis === 'announced' ? esc(when(r.date)) : r.announced && !(r.date || '').startsWith(r.announced) ? esc(when(r.announced)) : ''),
      row(r.basis === 'planned' && r.status !== 'cancelled' ? 'Expected' : r.status === 'cancelled' && r.date ? 'Was planned for' : WHEN[r.basis] || 'Release date', r.date && r.basis !== 'announced' ? `${esc(when(r.date))}${r.at ? `, ${r.at.slice(11)} IST` : ''}${r.basis === 'first seen in shops' ? ' <span class="approx">(not confirmed)</span>' : ''}` : r.status === 'cancelled' ? '' : r.status === 'released' ? '<span class="approx">Not known</span>' : 'TBA'),
      row(r.type === 'Event exclusive' ? 'Event' : 'Exclusive to', r.exclusive && link({ at: r.exclusive.replace(/ 20\d\d$/, '') }, r.exclusive.replace(/ exclusive(?= \(|$)/, ''))),
      row('Together with', r.with.map(w => link({ with: w }, w)).join(', ')),
      row('Limited to', r.limited && `${num(r.limited)} pcs`),
      row('Versions', esc(versionsOf(r).map(v => ({ LHD: 'left-hand drive', RHD: 'right-hand drive', Blister: 'blister pack', Box: 'box', Chase: 'chase car' }[v] || v)).join(', '))),
      row('Scale', scale !== '1:64' && esc(scale)), row('Produced by', r.maker && esc({ xcartoys: 'XCarToys' }[r.maker.toLowerCase()] || r.maker)),
      row('Note', esc([isLeadChase(r) && 'The photo shows the chase car', noteOf(r)].filter(Boolean).join('. ')))].join('')}</dl>
  </div>
</div>
${chase.length ? `<section class="notes-sec"><h2>Chase car</h2><p class="notes-lead">A rarer version packed in place of some of the regular cars.</p><div class="nvars"><div class="nimgs wide" style="--n:3">${chase.map((p, i) => `<button type="button" class="nimg" data-act="chaseZoom" data-id="${i}" aria-label="Zoom chase car photo ${i + 1}"><img src="${up}${esc(p.file)}" alt="${esc(`${r.name}, chase car`)}" loading="lazy" decoding="async"></button>`).join('')}</div></div></section>\n` : ''}
${others.length ? `<section class="versions"><div class="vhead"><h2>More ${esc(group.name)} releases</h2>${others.length > 4 ? `<a class="kvlink${others.length > 6 ? '' : ' tab-only'}" href="${up}models/${group.key}/">View all ${group.list.length}</a>` : ''}</div>
<div class="vrow">${others.slice(0, 12).map(x => `<a class="vcard" href="${esc(up + relUrl(x))}" data-id="${esc(x.id)}"><span class="vimg">${hasThumb(x) ? `<img src="${up}img/thumbs/${esc(encodeURIComponent(x.id))}.webp" alt="" loading="lazy" decoding="async">` : ''}</span><span class="vname">${tidy(x.name)}</span><span class="vmeta">${esc([x.brand !== brand && x.brand, x.code, x.type].filter(Boolean).join(' · '))}</span></a>`).join('')}</div></section>` : ''}
<nav class="cstep" aria-label="Browse releases">${[['prev', near[0], `${PREV}<span>Previous</span>`, 'Previous release'], ['next', near[1], `<span>Next</span>${NEXT}`, 'Next release']].map(([k, x, text, label]) => `<a class="btn"${x ? ` href="${esc(up + relUrl(x))}"` : ''} data-go="${k}" aria-label="${label}">${text}</a>`).join('<span class="cstep-n"></span>')}</nav>`
  }));
});

for (const g of groups) {
  const path = `models/${g.key}/`, up = '../../', c = crumbs(up, [['Home', ''], ['All releases', 'r/'], [g.name, path]]);
  const per = NAMES.map(b => [b, g.list.filter(r => r.brand === b).length]).filter(([, n]) => n), counts = per.map(([b, n]) => `${num(n)} by ${b}`).join(', ');
  const desc = cut(`Diecast ${g.name}: ${many(g.list.length, 'release')} (${counts}) with photos, product codes and release dates.`, 160), first = g.list.find(hasThumb);
  save(`${path}index.html`, shell({ title: `${g.name} diecast models, all releases | Diecast Wiki`, path, up, desc, img: first && SITE + gallery(first)[0].file,
    head: c.ld + ld({ '@type': 'CollectionPage', name: `${g.name} diecast models`, description: desc, url: SITE + path }),
    body: `${c.html}\n<h1>${esc(g.name)}</h1>\n<p class="plead">${many(g.list.length, 'release')}${per.length > 1 ? `: ${esc(counts)}` : ` by ${esc(per[0][0])}`}.</p>\n${per.length > 1 ? per.map(([b]) => `<section><h2>${esc(b)}</h2>${cardsOf(g.list.filter(r => r.brand === b), up)}</section>`).join('\n') : cardsOf(g.list, up)}` }));
}

const makes = [...new Set(groups.map(g => g.make))].sort((a, b) => a.localeCompare(b));
{
  const c = crumbs('../', [['Home', ''], ['All releases', 'r/']]), desc = `${num(catalogue.length)} diecast releases of ${num(groups.length)} car models by ${NAMES.join(', ')}.`;
  const tile = g => { const r = g.list.find(hasThumb); return `<li><a href="../models/${g.key}/"><span class="pimg">${r ? `<img src="../img/thumbs/${esc(encodeURIComponent(r.id))}.webp" alt="" loading="lazy" decoding="async">` : ''}</span><b>${esc(g.name)}</b><small>${many(g.list.length, 'release')}</small></a></li>`; };
  save('r/index.html', shell({ title: 'All releases by model | Diecast Wiki', path: 'r/', up: '../', desc, head: c.ld, body: `${c.html}\n<h1>All releases by model</h1>\n<p class="plead">${many(catalogue.length, 'release')} across ${many(groups.length, 'model')}. Updated ${esc(when(updated.slice(0, 7)))}.</p>\n${makes.map(m => `<section><h2>${esc(m)}</h2><ul class="pgrid">${groups.filter(g => g.make === m).map(tile).join('')}</ul></section>`).join('\n')}` }));
}

/* Which independent sources stand behind each brand: for whoever looks after the wiki, not a page of the site */
const used = {};                                     // brand → owner → { ids of its sites, releases it confirms }
for (const r of catalogue) for (const s of Object.keys(r.evidence)) {
  const o = SOURCES[s].owner || s, b = used[r.brand] ||= {}, x = b[o] ||= { sites: new Set(), n: new Set() };
  x.sites.add(s); x.n.add(r.id);
}
const all = new Set(Object.values(used).flatMap(b => Object.keys(b)));
{
  const count = (b, f) => num(byBrand[b].filter(f).length), first = x => SOURCES[[...x.sites][0]];
  save('tools/SOURCES.md', `# Sources

Made by \`tools/build.mjs\`. ${all.size} independent sources in all. Two websites of one company count as one. Last read on ${updated}.

| Brand | Independent sources | Releases | 3 or more sources | 2 sources | 1 source | Date not confirmed | Dates differ | No code | No photo |
|---|---|---|---|---|---|---|---|---|---|
${NAMES.map(b => `| ${[b, Object.keys(used[b]).length, count(b, () => true), count(b, r => r.confirmed >= 3), count(b, r => r.confirmed === 2), count(b, r => r.confirmed < 2), ...['date', 'dates differ', 'code'].map(g => count(b, r => r.gaps.includes(g))), count(b, r => !hasThumb(r))].join(' | ')} |`).join('\n')}
${NAMES.map(b => `
## ${b}: ${Object.keys(used[b]).length} independent sources

| Source | Kind | Country | Releases it confirms |
|---|---|---|---|
${Object.values(used[b]).sort((x, y) => RANK.indexOf(first(x).kind) - RANK.indexOf(first(y).kind) || y.n.size - x.n.size).map(x => `| ${[...x.sites].map(i => `[${SOURCES[i].name.replace(/\|/g, '/')}](${SOURCES[i].home})`).join(', ')} | ${KIND[first(x).kind]} | ${first(x).country} | ${num(x.n.size)} |`).join('\n')}
`).join('')}`);
}

// The numbers in the menu and "63 / 2,073" on a release come from these two files, so one new release doesn't change every page
const under = b => catalogue.filter(r => r.brand === b.name || r.with.includes(b.name)).length;
save('js/counts.js', `// Made by tools/build.mjs: the numbers in the menu of the release and model pages\nfor (const [k, n] of Object.entries(${JSON.stringify({ all: catalogue.length, ...Object.fromEntries(BRANDS.map(b => [b.id, under(b)])) })})) { const el = document.querySelector('[data-n="' + k + '"]'); if (el) el.textContent = n.toLocaleString('en'); }\n`);
save('data/order.json', JSON.stringify(Object.fromEntries(BRANDS.map(b => [b.id, byBrand[b.name].map(r => r.id)]))) + '\n');

const root = new URL(SITE).pathname;
save('404.html', shell({ title: 'Page not found | Diecast Wiki', path: '404.html', up: root, desc: 'This page does not exist.', body: `<h1>Page not found</h1>\n<p>This page does not exist, or the release now has another address.</p>\n<p><a class="btn" style="text-decoration:none" href="${root}">Search all releases</a></p>` }));
const urls = ['', 'r/', ...groups.map(g => `models/${g.key}/`), ...catalogue.map(relUrl)];
save('sitemap.xml', `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls.map(u => `<url><loc>${esc(SITE + u)}</loc></url>`).join('\n')}\n</urlset>\n`);
save('robots.txt', `User-agent: *\nAllow: /\n\nSitemap: ${SITE}sitemap.xml\n`);

for (const dir of ['r', 'models', 'sources']) {      // pages of releases that are gone go too; unchanged files are left alone
  if (existsSync(dir)) for (const d of readdirSync(dir, { withFileTypes: true })) if (d.isDirectory() && !files.has(`${dir}/${d.name}/index.html`) && !files.has(`${dir}/${encodeURIComponent(d.name)}/index.html`)) rmSync(`${dir}/${d.name}`, { recursive: true, force: true });
}
let written = 0;
for (const [path, text] of files) { const file = decodeURIComponent(path); if (existsSync(file) && readFileSync(file, 'utf8') === text) continue; mkdirSync(dirname(file), { recursive: true }); writeFileSync(file, text); written++; }
console.log(`${num(catalogue.length)} releases, ${num(groups.length)} models, ${all.size} sources in all; ${num(written)} of ${num(files.size)} files changed`);
for (const b of NAMES) console.log(`  ${b}: ${Object.keys(used[b]).length} independent sources`);
