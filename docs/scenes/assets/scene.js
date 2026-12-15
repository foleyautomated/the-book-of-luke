/* Shared script for scene breakdowns (scenes 3+). See GUIDE.md in this folder.
   Load at the END of <body>, before the scene's own inline script. */
"use strict";
// Label stacked table cells with their column heading on narrow screens.
new MutationObserver(() => {
  for (const c of document.querySelectorAll(".stack td:not([data-l])")) {
    let i = 0, p = c;
    while ((p = p.previousElementSibling)) i += p.colSpan;
    c.dataset.l = c.closest("table").rows[0].cells[i]?.textContent || "";
  }
}).observe(document, { childList: true, subtree: true });

const Scene = (() => {
  // Every citable file in the archive. One per line: key:["path","Display name"],
  // tools/site/build.py and check_scene.py read this list, so keep the format.
  const SRC = {
    web:["archive/luke/text/web.md","World English Bible"],
    kjv:["archive/luke/text/kjv.md","King James Version"],
    grc:["archive/luke/text/greek-majority-text.md","Greek Majority Text"],
    rwp:["archive/luke/commentary/robertson-word-pictures-luke.txt","Robertson, Word Pictures (1930)"],
    plummer:["archive/luke/commentary/plummer-icc-luke.txt","Plummer, ICC"],
    godet1:["archive/luke/commentary/godet-luke-vol1.txt","Godet, Commentary on Luke, vol. 1"],
    godet2:["archive/luke/commentary/godet-luke-vol2.txt","Godet, Commentary on Luke, vol. 2"],
    farrar:["archive/luke/commentary/farrar-cambridge-luke.txt","Farrar, Cambridge Bible: Luke"],
    bruce:["archive/luke/commentary/bruce-expositors-greek-testament-luke.txt","Bruce, Expositor's Greek Testament"],
    calvin1:["archive/luke/commentary/calvin-harmony-vol1.txt","Calvin, Harmony of the Evangelists, vol. 1"],
    calvin2:["archive/luke/commentary/calvin-harmony-vol2.txt","Calvin, Harmony of the Evangelists, vol. 2"],
    calvin3:["archive/luke/commentary/calvin-harmony-vol3.txt","Calvin, Harmony of the Evangelists, vol. 3"],
    henry:["archive/luke/commentary/matthew-henry.md","Matthew Henry"],
    jfb:["archive/luke/commentary/jamieson-fausset-brown.md","Jamieson-Fausset-Brown"],
    clarke:["archive/luke/commentary/adam-clarke.md","Adam Clarke"],
    barnes:["archive/luke/commentary/albert-barnes.md","Albert Barnes"],
    catena:["archive/luke/commentary/catena-aurea-aquinas.md","Aquinas, Catena Aurea"],
    tsk:["archive/luke/commentary/treasury-of-scripture-knowledge.md","Treasury of Scripture Knowledge"],
    elt:["archive/context/edersheim-life-and-times.txt","Edersheim, Life and Times of Jesus the Messiah"],
    etemple:["archive/context/edersheim-the-temple.txt","Edersheim, The Temple"],
    esocial:["archive/context/edersheim-jewish-social-life.txt","Edersheim, Sketches of Jewish Social Life"],
    jos:["archive/context/josephus-antiquities-books-14-18-20.txt","Josephus, Antiquities (Books 14–18, 20)"],
    war:["archive/context/josephus-jewish-war-books-1-2-5-7.txt","Josephus, Jewish War (Books 1–2, 5–7)"],
    easton:["archive/context/eastons-bible-dictionary-luke.md","Easton's Bible Dictionary"],
    hobart:["archive/context/hobart-medical-language-of-luke.txt","Hobart, Medical Language of St. Luke"],
    ramsayb:["archive/context/ramsay-was-christ-born-at-bethlehem.txt","Ramsay, Was Christ Born at Bethlehem?"],
    ramsayl:["archive/context/ramsay-luke-the-physician.txt","Ramsay, Luke the Physician"],
    schaff:["archive/context/schaff-history-church-luke-sections.txt","Schaff, History of the Christian Church"],
    smith:["archive/context/smith-historical-geography-holy-land.txt","G. A. Smith, Historical Geography of the Holy Land"],
    gen:["archive/old-testament/01-genesis.md","Genesis"],
    exod:["archive/old-testament/02-exodus.md","Exodus"],
    lev:["archive/old-testament/03-leviticus.md","Leviticus"],
    num:["archive/old-testament/04-numbers.md","Numbers"],
    deut:["archive/old-testament/05-deuteronomy.md","Deuteronomy"],
    judg:["archive/old-testament/07-judges.md","Judges"],
    ruth:["archive/old-testament/08-ruth.md","Ruth"],
    sam1:["archive/old-testament/09-1-samuel.md","1 Samuel"],
    sam2:["archive/old-testament/10-2-samuel.md","2 Samuel"],
    kgs1:["archive/old-testament/11-1-kings.md","1 Kings"],
    kgs2:["archive/old-testament/12-2-kings.md","2 Kings"],
    chr1:["archive/old-testament/13-1-chronicles.md","1 Chronicles"],
    chr2:["archive/old-testament/14-2-chronicles.md","2 Chronicles"],
    neh:["archive/old-testament/16-nehemiah.md","Nehemiah"],
    job:["archive/old-testament/18-job.md","Job"],
    ps:["archive/old-testament/19-psalms.md","Psalms"],
    prov:["archive/old-testament/20-proverbs.md","Proverbs"],
    eccl:["archive/old-testament/21-ecclesiastes.md","Ecclesiastes"],
    isa:["archive/old-testament/23-isaiah.md","Isaiah"],
    jer:["archive/old-testament/24-jeremiah.md","Jeremiah"],
    ezek:["archive/old-testament/26-ezekiel.md","Ezekiel"],
    dan:["archive/old-testament/27-daniel.md","Daniel"],
    hos:["archive/old-testament/28-hosea.md","Hosea"],
    joel:["archive/old-testament/29-joel.md","Joel"],
    amos:["archive/old-testament/30-amos.md","Amos"],
    jonah:["archive/old-testament/32-jonah.md","Jonah"],
    mic:["archive/old-testament/33-micah.md","Micah"],
    hab:["archive/old-testament/35-habakkuk.md","Habakkuk"],
    hag:["archive/old-testament/37-haggai.md","Haggai"],
    zech:["archive/old-testament/38-zechariah.md","Zechariah"],
    mal:["archive/old-testament/39-malachi.md","Malachi"],
  };
  const $ = id => document.getElementById(id);
  // On the published site (which adds a .topbar) sources are line-numbered pages; from the repo, the raw files.
  const onSite = () => !!document.querySelector(".topbar");
  const fileHref = (path, line) => (onSite() ? `../source/${path}.html` : `../../${path}`) + (line ? `#L${line}` : "");

  /** HTML for a citation link. k = a word or phrase that appears at that line (checked by check_scene.py). */
  const cite = (name, key, line, k) =>
    `<a class="cite" data-src="${key}" data-line="${line}"${k ? ` data-k="${String(k).replace(/"/g, "&quot;")}"` : ""}>${name}</a>`;

  /** Turn every <a class="cite"> under root into a real link. */
  function linkCites(root = document) {
    for (const el of root.querySelectorAll("a.cite:not([href])")) {
      const s = SRC[el.dataset.src];
      if (!s) { el.style.outline = "2px solid red"; el.title = "Unknown source key: " + el.dataset.src; continue; }
      const line = el.dataset.line || "";
      // setAttribute works for HTML and SVG <a> alike (SVG's href property is read-only).
      el.setAttribute("href", fileHref(s[0], line));
      el.setAttribute("target", "_blank"); el.setAttribute("rel", "noopener");
      const tip = `${s[1]}: ${s[0]}${line ? ", line " + line.replace("-L", "–") : ""}`;
      if (el instanceof SVGElement) { const t = document.createElementNS("http://www.w3.org/2000/svg", "title"); t.textContent = tip; el.prepend(t); }
      else el.title = tip;
    }
  }

  /** Step-through panel. moments: [{t: kicker, h: heading, p: html, s: sources html}]. onShow(i, moment) updates your picture.
      Returns {show(i), custom(kicker, heading, html)}. Renders into #id: a .moment panel, Previous/Next buttons and dots. */
  function stepper(id, moments, onShow, labels = {}) {
    const root = $(id);
    root.innerHTML = `<div class="moment" aria-live="polite"></div><div class="gnav"><button class="nb" type="button">${labels.prev || "Previous"}</button><button class="nb" type="button">${labels.next || "Next"}</button><div class="dots">${moments.map((m, i) => `<button type="button" aria-label="${i + 1}: ${m.t}"></button>`).join("")}</div></div>`;
    const panel = root.querySelector(".moment"), [prev, next] = root.querySelectorAll(".nb"), dots = [...root.querySelectorAll(".dots button")];
    let cur = 0;
    function show(i) {
      cur = (i + moments.length) % moments.length;
      const m = moments[cur];
      panel.innerHTML = `<div class="mt">${labels.unit || "Step"} ${cur + 1} of ${moments.length} · ${m.t}</div><h3>${m.h}</h3><p>${m.p}</p>${m.s ? `<p class="src">${m.s}</p>` : ""}`;
      dots.forEach((b, j) => b.classList.toggle("on", j === cur));
      linkCites(panel);
      if (onShow) onShow(cur, m);
    }
    function custom(kicker, heading, body) {
      panel.innerHTML = `<div class="mt">${kicker}</div><h3>${heading}</h3><p>${body}</p>`;
      linkCites(panel);
    }
    prev.addEventListener("click", () => show(cur - 1));
    next.addEventListener("click", () => show(cur + 1));
    dots.forEach((b, j) => b.addEventListener("click", () => show(j)));
    show(0);
    return { show, custom, get index() { return cur; } };
  }

  /** Timeline bars. rows: [{l: label, a: start, b: end, k: ""|"key"|"after"}], years as numbers (BC negative).
      ticks: [year, ...]. Needs <div class="tl" id=ID></div><div class="axis"><span></span><div class="ticks" id=ID-ticks></div></div> */
  function timeline(id, rows, t0, t1, ticks, fmt) {
    const pct = y => ((y - t0) / (t1 - t0) * 100).toFixed(2);
    fmt = fmt || (y => (y < 0 ? -y + " BC" : "AD " + y));
    $(id).innerHTML = rows.map(r => `<div class="tlrow"><span>${r.l}</span><div class="track"><div class="bar ${r.k || ""}" style="left:${pct(r.a)}%;width:${Math.max(1, pct(r.b) - pct(r.a))}%"></div></div></div>`).join("");
    $(id + "-ticks").innerHTML = ticks.map(y => `<span style="left:${pct(y)}%">${fmt(y)}</span>`).join("");
  }

  /** Dot map by longitude/latitude (no coastlines). places: [{n, lon, lat, r: role html, o: [dx, dy, "start"|"end"]}].
      opts: {route: [name, name, ...], routes: [[...],[...]], pad}. Fills <svg class="map" id=ID> and, if given, table body #tableId. */
  function map(id, places, opts = {}, tableId) {
    const svg = $(id), pad = opts.pad ?? 0.12;
    const lons = places.map(p => p.lon), lats = places.map(p => p.lat);
    let x0 = Math.min(...lons), x1 = Math.max(...lons), y0 = Math.min(...lats), y1 = Math.max(...lats);
    const span = Math.max(x1 - x0, (y1 - y0), 0.2) * (1 + 2 * pad);
    const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
    x0 = cx - span / 2; y1 = cy + span / 2;
    const W = 420, H = 380, X = lon => 46 + (lon - x0) / span * (W - 66), Y = lat => 20 + (y1 - lat) / span * (H - 50);
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    const step = [0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10].find(s => span / s <= 6) || 10, dp = step < 1 ? (step < 0.1 ? 2 : 1) : 0;
    let h = "";
    for (let v = Math.ceil(x0 / step) * step; v <= x0 + span; v += step) h += `<line class="grid" x1="${X(v)}" y1="14" x2="${X(v)}" y2="${H - 24}"/><text class="sub" x="${X(v)}" y="${H - 8}" text-anchor="middle">${v.toFixed(dp)}°E</text>`;
    for (let v = Math.ceil((y1 - span) / step) * step; v <= y1; v += step) h += `<line class="grid" x1="40" y1="${Y(v)}" x2="${W - 14}" y2="${Y(v)}"/><text class="sub" x="2" y="${Y(v) + 4}">${v.toFixed(dp)}°N</text>`;
    for (const rt of (opts.routes || (opts.route ? [opts.route] : []))) {
      const pts = rt.map(n => places.find(p => p.n === n)).filter(Boolean);
      if (pts.length > 1) h += `<path class="route" d="M${pts.map(p => `${X(p.lon)},${Y(p.lat)}`).join(" L")}"/>`;
    }
    for (const p of places) {
      const o = p.o || [10, 4, "start"];
      h += `<circle cx="${X(p.lon)}" cy="${Y(p.lat)}" r="6" fill="var(--red)"/><text x="${X(p.lon) + o[0]}" y="${Y(p.lat) + o[1]}" text-anchor="${o[2] || "start"}" font-weight="600">${p.n}</text>`;
    }
    svg.innerHTML = h;
    if (tableId) $(tableId).innerHTML = places.filter(p => p.r).map(p => `<tr><td><b>${p.n}</b></td><td>${p.r}</td></tr>`).join("");
    linkCites(tableId ? $(tableId) : svg);
  }

  /** Questions: [[question, answer html, sources html], ...] into #id as <details>. */
  const qa = (id, items) => { $(id).innerHTML = items.map((q, i) => `<details${i === 0 ? " open" : ""}><summary>${q[0]}</summary><p>${q[1]}</p>${q[2] ? `<p class="who">Sources: ${q[2]}</p>` : ""}</details>`).join(""); };
  /** Numbered points: [[bold lead, html], ...] into <ol class="big" id>. */
  const points = (id, items) => { $(id).innerHTML = items.map(t => `<li><b>${t[0]}</b> ${t[1]}</li>`).join(""); };
  /** Cards: [[title, html], ...] into <div class="cards" id>. */
  const cards = (id, items) => { $(id).innerHTML = items.map(d => `<div class="card"><h3>${d[0]}</h3><p>${d[1]}</p></div>`).join(""); };
  /** Table rows: [[cell html, ...], ...] into <tbody id>. */
  const rows = (id, items) => { $(id).innerHTML = items.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join("")}</tr>`).join(""); };

  /** Sources table from every citation on the page. usedFor: {key: "what it was used for"}. Fills <tbody id>. Call last. */
  function sources(id, usedFor = {}) {
    const keys = [...new Set([...document.querySelectorAll("a.cite")].map(a => a.dataset.src))].filter(k => SRC[k]);
    for (const k of Object.keys(usedFor)) if (SRC[k] && !keys.includes(k)) keys.push(k);
    $(id).innerHTML = keys.map(k => `<tr><td>${SRC[k][1]}</td><td><a href="${fileHref(SRC[k][0])}" target="_blank" rel="noopener"><code>${SRC[k][0]}</code></a></td><td>${usedFor[k] || ""}</td></tr>`).join("");
  }

  /** Call once at the very end of the scene's script. */
  const done = () => linkCites(document);

  return { SRC, cite, linkCites, stepper, timeline, map, qa, points, cards, rows, sources, done, $ };
})();
