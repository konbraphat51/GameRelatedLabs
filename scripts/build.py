"""Step 3: combine bibliography, reviews and ORCID posts -> docs/data/*, data/review_queue.jsonl, data/summary.json"""
import csv, datetime, re
from common import *
from people import load_people

# ORCID role titles that stand for a regular teaching post, and those that only look like one.
FACULTY = re.compile(r"prof|lectur|reader|docent|dozent|chair|faculty|ma[iî]tre|adiunkt|habil|教授|講師", re.I)
NOT_FACULTY = re.compile(r"student|candidate|assistant$|phd|doctoral|post-?doc|emerit|adjunct|honorary|visiting|guest|sessional|part.time|retired|名誉|非常勤|客員", re.I)
JUNIOR = re.compile(r"student|candidate|phd|doctoral|post-?doc|research assistant|engineer", re.I)
THEMES = read_json(ROOT / "scripts" / "themes.json")
PATTERNS = {k: re.compile(v["re"], re.I) for k, v in THEMES.items()}


def themes_of(titles):
    hits = {k: sum(bool(p.search(t)) for t in titles) for k, p in PATTERNS.items()}
    floor = max(1 if len(titles) < 6 else 2, len(titles) * 0.1)
    return [k for k, n in sorted(hits.items(), key=lambda x: -x[1]) if n >= floor]


def orcid_faculty(e):
    posts = [p for p in e.get("posts", []) if FACULTY.search(p["title"]) and not NOT_FACULTY.search(p["title"])]
    recent = {a["country"] for a in e.get("affil", [])[:1]}
    return next((p for p in posts if p["country"] in recent), posts[0] if posts else None)


def age(text, today):
    years = re.findall(r"(?:19|20)\d\d", str(text or ""))
    return today.year - int(years[-1]) if years else 0


def needs_review(p, e, v, today):
    """Return the reason why somebody has to look at this person, or ''."""
    if v:
        return "recheck" if age(v["checked"], today) >= CONFIG["recheck_after_years"] and v["status"] != "left" else ""
    if orcid_faculty(e):
        return ""
    if e.get("posts") and all(JUNIOR.search(x["title"]) for x in e["posts"]):
        return ""
    last = (e.get("affil") or [{"last": 0, "type": ""}])[0]
    if last["type"] == "company" and not e.get("posts"):
        return ""
    senior = e.get("works", 0) >= 20 and last["last"] >= today.year - 4
    unmatched = e.get("works", 0) < 5 and (p["last"] or p["years"][-1] >= today.year - 10)
    return "new" if senior or unmatched or p["last"] >= 2 or e.get("posts") else ""


def main():
    today = datetime.date.today()
    papers, people = load_people()
    enrich = read_json(DATA / "enrichment.json", {})
    verified = {r["id"]: r for r in read_jsonl(DATA / "verified.jsonl")}
    rows, queue = [], []
    for key, p in people.items():
        e, v = enrich.get(key, {}), verified.get(key)
        recent = sorted((papers[i] for i in p["papers"]), key=lambda x: -x["year"])
        row = dict(id=key, name=p["name"], counts=p["counts"], total=len(p["papers"]), first=p["years"][0], last=p["years"][-1],
                   themes=themes_of([x["title"] for x in recent]), papers=[[x["year"], x["venue"], x["title"], x["url"]] for x in recent[:3]],
                   orcid=e.get("orcid", ""), dblp=next((k for k in [key, *read_json(DATA / "aliases.json", {}).get(key, [])] if k.startswith("http")), ""))
        ja = p["name"] if JAPANESE.search(p["name"]) else next((n for n in p["names"] if JAPANESE.search(n)), "")
        ja = " ".join(ja.split())
        latin = next((n for n in p["names"] if not JAPANESE.search(n)), "")
        post = orcid_faculty(e)
        last = (e.get("affil") or [dict(org="", country="")])[0]
        if v:
            # Without a source, "student"/"industry"/"left" is only a guess: publish it as unknown.
            if v["status"] in ("student", "industry", "left") and not v.get("evidence"):
                v = {**v, "status": "unknown", "grad": "unknown"}
            ja, latin = ja or v.get("name_ja", ""), latin or v.get("name_en", "")
            if v["status"] == "faculty" and re.match(r"(特任|特命)?助教", v.get("title", "")):
                v = {**v, "status": "junior"}
            row.update(status=v["status"], grad=v["grad"], country=v.get("country", ""), source="web", checked=v["checked"])
            if v["status"] in ("faculty", "junior"):
                row.update({k: v.get(k, "") for k in ("title", "org", "org_en", "dept", "city", "lab", "evidence")})
                row.update(topics=v.get("topics", []), topics_ja=v.get("topics_ja", []))
                row["weak"] = not v.get("evidence") or not v.get("title") or v.get("dead") or age(v.get("asof"), today) >= 4
        elif post:
            row.update(status="faculty", grad="likely", title=post["title"], org=post["org"], org_en=post["org"], dept=post["dept"], city=post["city"],
                       country=post["country"], lab=e.get("home", ""), evidence="https://orcid.org/" + e["orcid"], source="orcid")
            # ORCID is self-maintained: distrust it when recent papers come from another country.
            row["weak"] = last.get("last", 0) >= today.year - 3 and all(a["country"] != post["country"] for a in e["affil"])
        else:
            row.update(status="unknown", grad="unknown", source="")
        row["country"] = row.get("country") or last["country"] or ("JP" if key.startswith("j:") else "")
        row["name_ja"], row["name"] = ja, latin or row["name"]
        if row["status"] == "unknown" and last["org"]:
            row["org"] = row["org_en"] = last["org"]
        rows.append({k: x for k, x in row.items() if x not in ("", [], None, False)})
        why = needs_review(p, e, v, today)
        if why:
            queue.append(dict(id=key, why=why, name=p["name"], venues=p["counts"], years=f"{p['years'][0]}-{p['years'][-1]}", last_author_count=p["last"],
                              papers=[f"{x['year']} {x['title'][:90]}" for x in recent[:2]], coauthors=[n for x in recent[:2] for k, n in x["au"] if k != key][:5],
                              openalex_recent_affil=[f"{a['org']} ({a['country']}, last {a['last']})" for a in e.get("affil", [])],
                              orcid_current=[f"{x['title'] or '?'} / {x['dept']} / {x['org']} since {x['start'] or '?'}" for x in e.get("posts", [])[:3]], homepage=e.get("home", "")))
    rows.sort(key=lambda r: (-r["total"], r["name"]))
    venues = {}
    for x in papers.values():
        for name in {x["venue"], x.get("also", x["venue"])}:
            venues.setdefault(name, {}).setdefault(str(x["year"]), 0)
            venues[name][str(x["year"])] += 1
    meta = dict(updated=today.isoformat(), rule=[CONFIG["min_papers"], CONFIG["min_distinct_years"]], papers=len(papers),
                venues={k: dict(papers=sum(y.values()), first=min(y), last=max(y)) for k, y in sorted(venues.items())},
                themes={k: dict(ja=t["ja"], en=t["en"]) for k, t in THEMES.items()})
    (SITE / "data").mkdir(parents=True, exist_ok=True)
    # A script file instead of JSON, so that the pages also open straight from disk.
    body = ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in rows)
    (SITE / "data" / "people.js").write_text(f"window.META={json.dumps(meta, ensure_ascii=False)};\nwindow.PEOPLE=[\n{body}\n];\n", encoding="utf-8", newline="\n")
    with open(SITE / "data" / "supervisors.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow("name name_ja title university university_en department city country graduate_supervision source evidence needs_recheck DiGRA_JAPAN CoG FDG DiGRA total first_year last_year themes".split())
        for r in rows:
            if r["status"] == "faculty":
                g = lambda k: r.get(k, "")
                w.writerow([g("name"), g("name_ja"), g("title"), g("org"), g("org_en"), g("dept"), g("city"), g("country"), g("grad"), g("source"), g("evidence"), "yes" if g("weak") else "",
                            *[r["counts"].get(x, 0) for x in ("DiGRAJ", "CoG", "FDG", "DiGRA")], r["total"], r["first"], r["last"], "; ".join(THEMES[t]["en"] for t in r.get("themes", []))])
    queue.sort(key=lambda q: (q["why"] != "new", -q["last_author_count"]))
    write_lines(DATA / "review_queue.jsonl", queue)
    status = {}
    for r in rows:
        status[r["status"]] = status.get(r["status"], 0) + 1
    summary = dict(updated=today.isoformat(), papers=len(papers), people=len(rows), status=dict(sorted(status.items())),
                   japan=sum(r["status"] == "faculty" and r.get("country") == "JP" for r in rows), international=sum(r["status"] == "faculty" and r.get("country") != "JP" for r in rows),
                   review_new=sum(q["why"] == "new" for q in queue), review_recheck=sum(q["why"] == "recheck" for q in queue), venues={k: dict(sorted(y.items())) for k, y in sorted(venues.items())})
    write_json(DATA / "summary.json", summary, indent=1)
    print({k: x for k, x in summary.items() if k != "venues"})


if __name__ == "__main__":
    main()
