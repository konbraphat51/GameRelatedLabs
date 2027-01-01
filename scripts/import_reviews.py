"""Merge finished review files into data/verified.jsonl.  Usage: python scripts/import_reviews.py FILE [FILE ...]"""
import datetime, pathlib, sys
from common import *

STATUS = {"faculty", "junior", "student", "industry", "left", "unknown"}
GRAD = {"yes", "likely", "no", "unknown"}
FIELDS = ["id", "name", "status", "grad", "title", "org", "org_en", "dept", "country", "city", "lab", "evidence", "asof",
          "topics", "topics_ja", "name_en", "name_ja", "note", "dead", "checked"]


def main(files):
    alias = {a: k for k, others in read_json(DATA / "aliases.json", {}).items() for a in others}
    known = {r["id"]: r for r in read_jsonl(DATA / "verified.jsonl")}
    today = datetime.date.today().isoformat()
    fresh, errors = {}, []
    for f in files:
        for r in read_jsonl(pathlib.Path(f)):
            if r.get("status") not in STATUS or r.get("grad") not in GRAD:
                errors.append(f"{f}: bad status/grad for {r.get('id')}")
                continue
            if any(r.get(u) and not re.match(r"https?://", r[u]) for u in ("lab", "evidence")):
                errors.append(f"{f}: bad URL for {r['id']}")
                continue
            r["id"] = ja_key(r["id"][2:]) if r["id"].startswith("j:") else r["id"]
            r["id"] = alias.get(r["id"], r["id"])
            r.setdefault("checked", today)
            old = fresh.get(r["id"])
            if old:  # two records of one person (aliases): keep the one that found a post, fill its blanks
                best, other = (old, r) if old["status"] == "faculty" or r["status"] != "faculty" else (r, old)
                r = {**best, **{k: v for k, v in other.items() if v and not best.get(k)}}
            fresh[r["id"]] = r
    if errors:
        raise SystemExit("\n".join(errors) + "\nNothing was written.")
    known.update(fresh)
    write_lines(DATA / "verified.jsonl", [{k: known[i].get(k, "") for k in FIELDS if known[i].get(k)} for i in sorted(known)])
    print(f"{len(fresh)} reviews merged, {len(known)} in total")


if __name__ == "__main__":
    main(sys.argv[1:])
