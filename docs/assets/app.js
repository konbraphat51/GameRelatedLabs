"use strict";
const REGION = document.body.dataset.region, PAGE = 60;
const T = {
  ja: {
    brand: "ゲーム研究 指導教員リスト", japan: "日本版", international: "国際版",
    h_japan: "日本の大学で指導を受けられそうな研究者", h_international: "海外の大学で指導を受けられそうな研究者",
    lead: (r, n) => `日本デジタルゲーム学会・CoG・FDG・DiGRAに、合わせて${r[0]}本以上、${r[1]}年以上にわたって登場した著者です。`,
    q: "名前・大学・学部・キーワード", country: "国・地域", theme: "研究分野", status: "指導の可能性", sort: "並び順", all: "すべて", allThemes: "すべての分野",
    venues: "登場した会議", recent: "直近3年に登場",
    st: { can: "大学院指導の見込みあり", yes: "大学院指導を確認", faculty: "教員すべて", junior: "助教・ポスドク・非常勤", other: "企業・在学・退職など", unknown: "現職を確認できず", any: "全員" },
    so: { total: "論文数", last: "最近の登場", org: "大学名", name: "名前" },
    count: n => `${n.toLocaleString()}人`, years: "登場年", V: { DiGRAJ: "日本", CoG: "CoG", FDG: "FDG", DiGRA: "DiGRA" },
    Vl: { DiGRAJ: "日本デジタルゲーム学会", CoG: "CoG（旧CIG）", FDG: "FDG", DiGRA: "DiGRA" },
    g: { yes: "大学院指導を確認", likely: "大学院指導の可能性が高い", unknown: "大学院は未確認", no: "大学院なし" },
    s: { junior: "主指導は要確認", student: "在学中", industry: "大学教員以外", left: "退職など", unknown: "現職を確認できず" },
    weak: "要再確認", orcidSrc: "本人登録（ORCID）", lastAff: "直近の論文での所属：", titleless: "職位未確認",
    lab: "研究室・個人ページ", ev: "所属の根拠", papers: "最近の論文", more: "さらに表示", none: "条件に合う人がいません。条件を減らしてみてください。", reset: "条件をリセット",
    foot: d => `最終更新 ${d}。分野は論文題目の語から自動で付けています。受け入れの可否や定員は調べていないので、出願前に本人か大学の最新情報を確認してください。`, how: "調べ方と読み方"
  },
  en: {
    brand: "Game Research Supervisors", japan: "Japan", international: "International",
    h_japan: "Possible supervisors at universities in Japan", h_international: "Possible supervisors outside Japan",
    lead: r => `Authors with at least ${r[0]} papers across at least ${r[1]} different years at DiGRA JAPAN, CoG, FDG and DiGRA combined.`,
    q: "Name, university, department or keyword", country: "Country or region", theme: "Research area", status: "Supervision", sort: "Sort by", all: "All", allThemes: "All areas",
    venues: "Published at", recent: "Active in the last 3 years",
    st: { can: "Likely to supervise graduates", yes: "Graduate supervision confirmed", faculty: "All faculty", junior: "Junior, postdoc or adjunct", other: "Industry, student or retired", unknown: "Current post not found", any: "Everyone" },
    so: { total: "Number of papers", last: "Most recent", org: "University", name: "Name" },
    count: n => `${n.toLocaleString()} ${n === 1 ? "person" : "people"}`, years: "Years", V: { DiGRAJ: "Japan", CoG: "CoG", FDG: "FDG", DiGRA: "DiGRA" },
    Vl: { DiGRAJ: "DiGRA JAPAN", CoG: "CoG (formerly CIG)", FDG: "FDG", DiGRA: "DiGRA" },
    g: { yes: "Graduate supervision confirmed", likely: "Likely to supervise", unknown: "Graduate programme not checked", no: "No graduate programme" },
    s: { junior: "May not be a main supervisor", student: "Student", industry: "Not university faculty", left: "Retired or similar", unknown: "Current post not found" },
    weak: "Check again", orcidSrc: "Self-reported (ORCID)", lastAff: "Affiliation on recent papers: ", titleless: "Title not confirmed",
    lab: "Lab or personal page", ev: "Source for the post", papers: "Recent papers", more: "Show more", none: "Nobody matches these filters. Try removing one.", reset: "Reset filters",
    foot: d => `Updated ${d}. Research areas are assigned automatically from paper titles. Openings and capacity were not checked: confirm with the person or university before applying.`, how: "Method and definitions"
  }
};
// English for the Japanese titles in the data. A title that is not listed is shown as it is.
const TITLES = {
  "教授": "Professor", "准教授": "Associate Professor", "講師": "Lecturer", "助教": "Assistant Professor", "助教（Assistant Professor）": "Assistant Professor",
  "特任教授": "Specially Appointed Professor", "特命助教": "Specially Appointed Assistant Professor", "非常勤講師": "Part-time Lecturer",
  "特任研究員": "Project Researcher", "専門研究員": "Research Specialist", "博士研究員": "Postdoctoral Researcher", "研究支援者": "Research Support Staff", "情報学研究所助手": "Research Associate",
  "学長・教授": "President, Professor", "副学長・教授": "Vice President, Professor", "理事・副学長": "Trustee, Vice President", "教授（特命副学長）": "Professor (Specially Appointed Vice President)"
};
const VENUES = ["DiGRAJ", "CoG", "FDG", "DiGRA"], YEAR = +META.updated.slice(0, 4);
const params = new URLSearchParams(location.search);
const DEFAULTS = { q: "", c: "", t: "", s: "can", o: "total", v: "", r: "" };
const state = {};
for (const k in DEFAULTS) state[k] = params.get(k) ?? DEFAULTS[k];
let lang = Lang.current, shown = PAGE;
for (const [k, o] of [["s", "st"], ["o", "so"]]) if (!(state[k] in T.ja[o])) state[k] = DEFAULTS[k];

const esc = s => String(s ?? "").replace(/[&<>"']/g, c => "&#" + c.charCodeAt(0) + ";");
const safe = u => /^https?:\/\//.test(u || "") ? esc(u) : "";
const link = (u, t) => safe(u) ? `<a href="${safe(u)}" target="_blank" rel="noopener">${esc(t)}</a>` : "";
const fold = s => s.normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const people = PEOPLE.filter(p => (p.country === "JP") === (REGION === "japan"));
for (const p of people) {
  const text = [p.name, p.name_ja, p.title, TITLES[p.title], p.org, p.org_en, p.dept, p.city, ...(p.topics || []), ...(p.topics_ja || []), ...p.papers.map(x => x[2])].filter(Boolean).join(" ");
  p.text = fold(text + " " + (p.name_ja || "").replace(/\s/g, ""));
}
const groups = {
  can: p => p.status === "faculty" && (p.grad === "yes" || p.grad === "likely"), yes: p => p.status === "faculty" && p.grad === "yes", faculty: p => p.status === "faculty",
  junior: p => p.status === "junior", other: p => ["student", "industry", "left"].includes(p.status), unknown: p => p.status === "unknown", any: () => true
};
const country = c => { try { return new Intl.DisplayNames([lang], { type: "region" }).of(c); } catch { return c; } };
const orgOf = p => lang === "en" ? p.org_en || p.org : p.org;
const titleOf = p => lang === "en" && TITLES[p.title] || p.title;
const nameOf = p => lang === "ja" && REGION === "japan" && p.name_ja || p.name;

function select() {
  const words = fold(state.q).split(/\s+/).filter(Boolean), vs = state.v.split(",").filter(Boolean);
  const list = people.filter(p => groups[state.s](p) && (!state.c || p.country === state.c) && (!state.t || (p.themes || []).includes(state.t)) &&
    (!vs.length || vs.some(v => p.counts[v])) && (!state.r || p.last >= YEAR - 3) && words.every(w => p.text.includes(w)));
  const str = f => (a, b) => (f(a) || "\uffff").localeCompare(f(b) || "\uffff", lang);
  const by = { total: (a, b) => b.total - a.total, last: (a, b) => b.last - a.last || b.total - a.total, org: (a, b) => str(orgOf)(a, b) || b.total - a.total, name: str(nameOf) };
  return list.sort(by[state.o]);
}

function card(p) {
  const t = T[lang], en = lang === "en", main = nameOf(p), sub = main === p.name ? p.name_ja : p.name, tags = [];
  if (p.status === "faculty") tags.push(`<span class="tag ${p.grad === "yes" ? "yes" : ""}">${t.g[p.grad]}</span>`);
  else tags.push(`<span class="tag plain2">${t.s[p.status]}</span>`);
  if (p.weak) tags.push(`<span class="tag weak">${t.weak}</span>`);
  if (p.source === "orcid") tags.push(`<span class="tag plain2">${t.orcidSrc}</span>`);
  for (const k of (p.themes || []).slice(0, 5)) tags.push(`<span class="tag">${esc(META.themes[k][lang])}</span>`);
  let post = "";
  if (p.status === "faculty" || p.status === "junior") {
    const where = [p.dept, REGION === "international" && [p.city, p.country && country(p.country)].filter(Boolean).join(", ")].filter(Boolean).map(esc).join(en ? ", " : "／");
    post = `<p class="post"><b>${esc(orgOf(p))}</b>${en ? ", " : "　"}${esc(titleOf(p) || t.titleless)}${where ? "<br>" + where : ""}</p>`;
  } else if (p.status === "unknown" && p.org) post = `<p class="post">${t.lastAff}${esc(p.org)}</p>`;
  const topics = (en ? p.topics : p.topics_ja || p.topics) || [];
  const ev = p.source === "orcid" ? "" : link(p.evidence, t.ev);
  return `<li class="row"><div class="who"><h2 class="name">${esc(main)}${sub && sub !== main ? `<small>${esc(sub)}</small>` : ""}</h2>${post}
<p class="tags">${tags.join("")}</p>${topics.length ? `<p class="topics">${topics.map(esc).join(en ? ", " : "、")}</p>` : ""}
<div class="links">${link(p.lab, t.lab)}${ev}${p.orcid ? link("https://orcid.org/" + p.orcid, "ORCID") : ""}${link(p.dblp, "DBLP")}</div>
<details><summary>${t.papers}</summary><ul>${p.papers.map(x => `<li>${x[0]} ${esc(t.V[x[1]])} ${link(x[3], x[2]) || esc(x[2])}</li>`).join("")}</ul></details></div>
${VENUES.map(v => `<span class="n ${p.counts[v] ? "" : "z"}" data-v="${t.V[v]}">${p.counts[v] || "–"}</span>`).join("")}<span class="n yr">${p.first}–${p.last}</span></li>`;
}

function draw() {
  const t = T[lang], list = select();
  document.getElementById("count").textContent = t.count(list.length);
  document.getElementById("list").innerHTML = list.slice(0, shown).map(card).join("") || `<li class="empty">${t.none}</li>`;
  document.getElementById("more").hidden = list.length <= shown;
  const q = new URLSearchParams();
  for (const k in state) if (state[k] !== DEFAULTS[k]) q.set(k, state[k]);
  if (Lang.param) q.set("lang", Lang.param);
  try { history.replaceState(null, "", q.size ? "?" + q : location.pathname); } catch { /* file:// */ }
}

function frame() {
  const t = T[lang], opt = (v, l, cur) => `<option value="${esc(v)}"${v === cur ? " selected" : ""}>${esc(l)}</option>`;
  document.documentElement.lang = lang;
  document.title = `${t[REGION]} | ${t.brand}`;
  const n = {};
  for (const p of people) if (p.status === "faculty" && p.country) n[p.country] = (n[p.country] || 0) + 1;
  const countries = Object.keys(n).sort((a, b) => n[b] - n[a]).map(c => opt(c, `${country(c)} (${n[c]})`, state.c)).join("");
  const carry = Lang.param && "?lang=" + Lang.param;
  const nav = r => `<a href="../${r}/${carry}"${r === REGION ? ' aria-current="page"' : ""}>${t[r]}</a>`;
  const vs = state.v.split(",");
  document.getElementById("app").innerHTML = `<header class="top"><div class="bar"><a class="brand" href="../${carry}">${t.brand}</a><nav>${nav("japan")}${nav("international")}</nav>${Lang.switcher()}</div></header>
<main><h1>${t["h_" + REGION]}</h1><p class="lead">${t.lead(META.rule)} <a href="../${carry}#method">${t.how}</a></p>
<form class="filters" onsubmit="return false"><label class="q">${t.q}<input type="search" data-k="q" value="${esc(state.q)}"></label>
${REGION === "international" ? `<label>${t.country}<select data-k="c">${opt("", t.all, state.c)}${countries}</select></label>` : ""}
<label>${t.theme}<select data-k="t">${opt("", t.allThemes, state.t)}${Object.entries(META.themes).map(([k, v]) => opt(k, v[lang], state.t)).join("")}</select></label>
<label>${t.status}<select data-k="s">${Object.entries(t.st).map(([k, v]) => opt(k, `${v} (${people.filter(groups[k]).length})`, state.s)).join("")}</select></label>
<label>${t.sort}<select data-k="o">${Object.entries(t.so).map(([k, v]) => opt(k, v, state.o)).join("")}</select></label></form>
<div class="checks"><span>${t.venues}</span>${VENUES.map(v => `<label><input type="checkbox" value="${v}"${vs.includes(v) ? " checked" : ""}>${t.Vl[v]}</label>`).join("")}<label><input type="checkbox" id="recent"${state.r ? " checked" : ""}>${t.recent}</label><button id="reset" type="button">${t.reset}</button></div>
<p class="count" id="count" aria-live="polite"></p>
<div class="head" aria-hidden="true"><span></span>${VENUES.map(v => `<span>${t.V[v]}</span>`).join("")}<span>${t.years}</span></div>
<ul class="list" id="list"></ul><button class="more" id="more">${t.more}</button><footer>${t.foot(META.updated)}</footer></main>`;
  const redraw = () => { shown = PAGE; draw(); };
  document.querySelectorAll("[data-k]").forEach(e => e.addEventListener("input", () => { state[e.dataset.k] = e.value; redraw(); }));
  document.querySelectorAll(".checks input[value]:not(#recent)").forEach(e => e.addEventListener("change", () => { state.v = [...document.querySelectorAll(".checks input[value]:not(#recent):checked")].map(x => x.value).join(","); redraw(); }));
  document.getElementById("recent").addEventListener("change", e => { state.r = e.target.checked ? "1" : ""; redraw(); });
  document.getElementById("reset").addEventListener("click", () => { Object.assign(state, DEFAULTS); shown = PAGE; frame(); });
  document.getElementById("more").addEventListener("click", () => { shown += PAGE; draw(); });
  Lang.bind(() => { lang = Lang.current; frame(); });
  draw();
}
frame();
