"""Step 1: download the bibliography of every venue -> data/papers.jsonl, data/dblp_people.json"""
import html, json, re, urllib.parse
from common import *

DBLP = "https://sparql.dblp.org/sparql"
PREFIX = "PREFIX dblp: <https://dblp.org/rdf/schema#> "


def sparql(query):
    body = urllib.parse.urlencode({"query": PREFIX + query}).encode()
    return json.loads(http(DBLP, "application/sparql-results+json", body))["results"]["bindings"]


def fetch_dblp(papers, people):
    for stream, venue in CONFIG["dblp_streams"].items():
        where = f"?p dblp:publishedInStream <https://dblp.org/streams/conf/{stream}> "
        rows = sparql("SELECT ?p ?y ?t ?a ?n ?o ?doi WHERE { " + where + """; dblp:yearOfPublication ?y ; dblp:title ?t ; dblp:hasSignature ?s .
            OPTIONAL { ?p dblp:doi ?doi } ?s a dblp:AuthorSignature ; dblp:signatureCreator ?a ; dblp:signatureDblpName ?n ; dblp:signatureOrdinal ?o }""")
        got = {}
        for x in rows:
            v = {k: y["value"] for k, y in x.items()}
            p = got.setdefault(v["p"], dict(id=v["p"], venue=venue, year=int(v["y"]), title=html.unescape(v["t"]).rstrip("."), doi="", url=v["p"], au={}))
            p["doi"] = v.get("doi", "").replace("https://doi.org/", "").lower()
            p["au"][int(v["o"])] = [v["a"], re.sub(r"\s\d{4}$", "", html.unescape(v["n"]))]
        known = {p["id"]: p for p in papers}
        for p in got.values():
            p["au"] = [p["au"][i] for i in sorted(p["au"])]
            if p["id"] in known:  # joint conference (DiGRA/FDG 2016): one paper, credited to both venues
                known[p["id"]]["also"] = venue
            else:
                papers.append(p)
        for x in sparql("SELECT DISTINCT ?a ?k ?v WHERE { " + where + "; dblp:authoredBy ?a . VALUES ?k { dblp:orcid dblp:primaryHomepage dblp:homepage } ?a ?k ?v }"):
            d = people.setdefault(x["a"]["value"], {})
            k = "orcid" if x["k"]["value"].endswith("orcid") else "home"
            if k not in d or x["k"]["value"].endswith("primaryHomepage"):
                d[k] = x["v"]["value"]
        print(f"DBLP {venue}: {len(got)} papers")


def resolver(papers):
    """Map a Latin-script name to its DBLP person when exactly one person has that name."""
    idx = {}
    for p in papers:
        for k, n in p["au"]:
            idx.setdefault(name_key(n), set()).add(k)
            idx.setdefault(short_key(n), set()).add(k)

    def resolve(name):
        c = idx.get(name_key(name)) or idx.get(short_key(name)) or ()
        return next(iter(c)) if len(c) == 1 else "n:" + short_key(name)
    return resolve


def fetch_digra(papers, resolve):
    """The DiGRA Digital Library also holds abstracts and papers that DBLP does not index."""
    known = {title_key(p["title"]): p for p in papers if "DiGRA" in (p["venue"], p.get("also"))}
    url, n = CONFIG["digra_oai"] + "?verb=ListRecords&metadataPrefix=oai_dc", 0
    while url:
        xml = http(url)
        for r in re.findall(r"<record>(.*?)</record>", xml, re.S):
            get = lambda t: [html.unescape(x).strip() for x in re.findall(rf"<dc:{t}\b[^>]*>(.*?)</dc:{t}>", r, re.S)]
            title, authors, ids, src = get("title"), [flip(a) for a in get("creator")], get("identifier"), get("source")
            authors = [a for a in authors if a.strip(" .-")]
            if 'status="deleted"' in r or not authors or not title:
                continue
            doi = next((i.lower() for i in ids if i.startswith("10.")), "")
            link = next((i for i in ids if i.startswith("http")), "")
            old = known.get(title_key(title[0]))
            if old:
                old["doi"] = old["doi"] or doi
                old["url"] = link or old["url"]
                continue
            year = re.search(r"; (\d{4})", src[0] if src else "") or re.match(r"(\d{4})", get("date")[0])
            p = dict(id=link or doi, venue="DiGRA", year=int(year.group(1)), title=title[0], doi=doi, url=link, au=[[resolve(a), a] for a in authors])
            known[title_key(title[0])] = p
            papers.append(p)
            n += 1
        token = re.search(r"<resumptionToken[^>]*>([^<]+)</resumptionToken>", xml)
        url = token and CONFIG["digra_oai"] + "?verb=ListRecords&resumptionToken=" + urllib.parse.quote(token.group(1))
    print(f"DiGRA Digital Library: {n} papers added to DBLP's")


def fetch_digra_japan(papers, resolve):
    """J-STAGE titles of DiGRA JAPAN, through CiNii Research."""
    n = 0
    for kind, issns in CONFIG["cinii_issn"].items():
        seen = set()
        for issn in issns:
            start = 1
            while True:
                d = json.loads(http(f"https://cir.nii.ac.jp/opensearch/all?issn={issn}&format=json&count=200&start={start}"))
                for i in d.get("items", []):
                    names = [re.sub(r"[*＊]", "", a).strip() for a in i.get("dc:creator") or []]
                    ja = [a for a in names if JAPANESE.search(a)]
                    # Some records list every author twice: in Japanese and romanized.
                    use = ja if ja and len(names) - len(ja) <= len(ja) else names
                    key = title_key(i["title"])
                    if not use or key in seen:
                        continue
                    seen.add(key)
                    au = [[ja_key(a), re.sub(r"[,，]\s*", " ", a)] if JAPANESE.search(a) else [resolve(flip(a)), flip(a)] for a in use]
                    doi = next((x["@value"] for x in i.get("dc:identifier", []) if x["@type"] == "cir:DOI"), "")
                    papers.append(dict(id=i["@id"], venue="DiGRAJ", kind=kind, year=int(i["prism:publicationDate"][:4]), title=i["title"], doi=doi, url=i["@id"], au=au))
                    n += 1
                start += 200
                if start > int(d["opensearch:totalResults"]):
                    break
    print(f"DiGRA JAPAN: {n} papers")


def main():
    papers, people = [], {}
    fetch_dblp(papers, people)
    resolve = resolver(papers)
    fetch_digra(papers, resolve)
    fetch_digra_japan(papers, resolve)
    old = len(read_jsonl(DATA / "papers.jsonl"))
    if len(papers) < old * 0.97:
        raise SystemExit(f"only {len(papers)} papers, but {old} before: a source is probably broken. Nothing was written.")
    papers.sort(key=lambda p: (p["venue"], p["year"], p["id"]))
    write_lines(DATA / "papers.jsonl", papers)
    write_json(DATA / "dblp_people.json", dict(sorted(people.items())), indent=0)
    print("total", len(papers))


if __name__ == "__main__":
    main()
