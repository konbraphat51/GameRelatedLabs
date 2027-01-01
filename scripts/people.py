"""Group papers by author and apply the inclusion rule of config.json."""
from common import *


def load_people():
    """Return (papers by id, people who meet the rule). Distinct papers are pooled over all venues."""
    papers = {p["id"]: p for p in read_jsonl(DATA / "papers.jsonl")}
    alias = {a: k for k, others in read_json(DATA / "aliases.json", {}).items() for a in others}
    people = {}
    for p in papers.values():
        for pos, (key, name) in enumerate(p["au"]):
            a = people.setdefault(alias.get(key, key), dict(names={}, papers={}, last=0, latest=(0, "")))
            a["names"][name] = a["names"].get(name, 0) + 1
            a["papers"][p["id"]] = pos
            a["latest"] = max(a["latest"], (p["year"], name))
            a["last"] += pos > 0 and pos == len(p["au"]) - 1
    out = {}
    for key, a in people.items():
        years = sorted({papers[i]["year"] for i in a["papers"]})
        if len(a["papers"]) >= CONFIG["min_papers"] and len(years) >= CONFIG["min_distinct_years"]:
            counts = {}
            for i in a["papers"]:
                for venue in {papers[i]["venue"], papers[i].get("also", papers[i]["venue"])}:
                    counts[venue] = counts.get(venue, 0) + 1
            out[key] = dict(name=a["latest"][1], names=sorted(a["names"]), counts=counts, years=years, last=a["last"], papers=a["papers"])
    return papers, out
