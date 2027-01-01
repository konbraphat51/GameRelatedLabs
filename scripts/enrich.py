"""Step 2: look up affiliation (OpenAlex) and current posts (ORCID) -> data/enrichment.json"""
import collections, json, re, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from common import *
from people import load_people


def openalex_works(dois):
    chunks = [dois[i:i + 50] for i in range(0, len(dois), 50)]
    url = "https://api.openalex.org/works?per-page=100&select=doi,authorships&filter=doi:"
    with ThreadPoolExecutor(4) as ex:
        pages = ex.map(lambda c: json.loads(http(url + urllib.parse.quote("|".join(c), safe="|/:.()")))["results"], chunks)
        return {w["doi"].replace("https://doi.org/", "").lower(): w["authorships"] for page in pages for w in page if w["doi"]}


def match_author(key, person, papers, works):
    """Find the OpenAlex id and ORCID most often attached to this person's papers."""
    ids, orcids = collections.Counter(), collections.Counter()
    names = {short_key(n) for n in person["names"]} - {""}
    last = {n.split()[-1] for n in names}
    for pid, pos in person["papers"].items():
        authorships = works.get(papers[pid]["doi"], [])
        same_length = len(authorships) == len(papers[pid]["au"])
        for i, a in enumerate(authorships):
            shown, raw = short_key(a["author"]["display_name"] or ""), short_key(a.get("raw_author_name") or "")
            at_position = same_length and i == pos and (key.startswith("j:") or last & set(shown.split() + raw.split()))
            if shown in names or raw in names or at_position:
                if a["author"].get("id"):
                    ids[a["author"]["id"].split("/")[-1]] += 1
                if a["author"].get("orcid"):
                    orcids[a["author"]["orcid"].split("/")[-1]] += 1
                break
    top = lambda c: c.most_common(1)[0][0] if c else ""
    return top(ids), top(orcids)


def openalex_authors(ids):
    chunks = [ids[i:i + 50] for i in range(0, len(ids), 50)]
    url = "https://api.openalex.org/authors?per-page=100&filter=id:"
    with ThreadPoolExecutor(4) as ex:
        return {a["id"].split("/")[-1]: a for page in ex.map(lambda c: json.loads(http(url + "|".join(c)))["results"], chunks) for a in page}


def orcid_posts(orcid):
    """Posts without an end date, newest first."""
    d = json.loads(http(f"https://pub.orcid.org/v3.0/{orcid}/employments", "application/json") or "{}")
    posts = []
    for g in d.get("affiliation-group", []):
        for s in g["summaries"]:
            s = s["employment-summary"]
            if not s["end-date"]:
                start = (s["start-date"] or {}).get("year")
                posts.append(dict(title=(s["role-title"] or "").strip(), dept=(s["department-name"] or "").strip(), org=s["organization"]["name"].strip(),
                                  country=s["organization"]["address"]["country"], city=s["organization"]["address"]["city"] or "", start=int(start["value"]) if start else 0))
    return sorted(posts, key=lambda p: -p["start"])


def main():
    papers, people = load_people()
    dblp = read_json(DATA / "dblp_people.json", {})
    for key, others in read_json(DATA / "aliases.json", {}).items():
        for other in others:
            dblp[key] = {**dblp.get(other, {}), **dblp.get(key, {})}
    dois = sorted({papers[i]["doi"] for p in people.values() for i in p["papers"] if papers[i]["doi"] and not re.search(r"[,|]", papers[i]["doi"])})
    works = openalex_works(dois)
    match = {k: match_author(k, p, papers, works) for k, p in people.items()}
    authors = openalex_authors(sorted({m[0] for m in match.values() if m[0]}))
    orcid = {k: dblp.get(k, {}).get("orcid", "").split("/")[-1] or match[k][1] for k in people}
    todo = sorted(set(orcid.values()) - {""})
    with ThreadPoolExecutor(12) as ex:
        posts = dict(zip(todo, ex.map(orcid_posts, todo)))
    out = {}
    for k in sorted(people):
        a = authors.get(match[k][0], {})
        aff = sorted(((max(x["years"]), len(x["years"]), x["institution"]) for x in a.get("affiliations", []) if x["years"]), key=lambda t: (-t[0], -t[1]))
        out[k] = dict(openalex=match[k][0], orcid=orcid[k], home=dblp.get(k, {}).get("home", ""), works=a.get("works_count", 0),
                      posts=posts.get(orcid[k], []), affil=[dict(org=i["display_name"], country=i["country_code"] or "", type=i["type"], last=y) for y, _, i in aff[:2]])
    write_json(DATA / "enrichment.json", out, indent=0)
    print(f"{len(people)} people, {sum(bool(m[0]) for m in match.values())} in OpenAlex, {len(todo)} with ORCID, {sum(bool(v['posts']) for v in out.values())} with a current ORCID post")


if __name__ == "__main__":
    main()
