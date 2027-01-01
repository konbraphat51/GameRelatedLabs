# Game Research Supervisors

English | [日本語](README.ja.md)

A static site that picks out authors who appear repeatedly at DiGRA JAPAN, IEEE CoG (formerly CIG), FDG and DiGRA, and shows where you may be able to study under them now.

- `docs/`: the site published with GitHub Pages (home, Japan and International pages, all in Japanese and English)
- `data/`: bibliography, affiliations and review results
- `scripts/`: update scripts (Python 3.9 or later, no extra packages)

## Publishing (first time only)

In the repository, open Settings → Pages, set Source to "Deploy from a branch", Branch to `main` and the folder to `/docs`.

## Display language

Switch with "日本語 / English" at the top right of each page. The choice is saved in the browser and used on every page. Without a saved choice, the site is in Japanese if the browser language is Japanese, and in English otherwise. Add `?lang=ja` or `?lang=en` to a URL to open it in that language.

The text of the home page is in `docs/index.html`, and that of the lists is in `T` in `docs/assets/app.js`. English versions of Japanese job titles are in `TITLES` in the same file; a title that is not listed there is shown in the original. Names of departments and graduate schools in Japan stay in Japanese in the English display.

## Who is listed

People with **at least 3 papers** in **at least 2 different years**, counted across the four venues. Change this with `min_papers` and `min_distinct_years` in `config.json`. A paper from DiGRA/FDG 2016, which was a joint conference, counts once.

## Yearly update

Every year on 10 November, GitHub Actions opens an issue for the update. It reports how many papers were added and how many people need to be reviewed. The steps are:

```
python scripts/update.py                        # fetch bibliography and affiliations again, and build the site
# review the people in data/review_queue.jsonl and write the results to reviews.jsonl
python scripts/import_reviews.py reviews.jsonl  # import the results
python scripts/build.py                         # build the site again
```

`review_queue.jsonl` lists only people who newly meet the criteria and people last checked two years ago or more (`recheck_after_years`). See [docs-review/REVIEW_GUIDE.md](docs-review/REVIEW_GUIDE.md) for how to review them.

To create the issue right away, open "Annual update issue" in the Actions tab and press "Run workflow".

> **Note:** In a public repository, GitHub disables scheduled workflows after 60 days without activity. If that happens, open this workflow in the Actions tab and press "Enable workflow".

### Files to edit by hand

| File | Purpose |
|---|---|
| `data/verified.jsonl` | Review result for each person. It takes priority over ORCID. Edit a line and run `build.py` to apply it |
| `data/aliases.json` | Maps different spellings of the same person (name changes, Japanese and romanized names, and so on) |
| `scripts/themes.json` | Names of the research areas and the words used to detect them in paper titles |
| `config.json` | Criteria for the list and the venues to count |

To add a venue that is in DBLP, add it to `dblp_streams` in `config.json`, then add its display name to `VENUES`, `V` and `Vl` in `docs/assets/app.js` and to `V` in `TEXT` (both languages) in `docs/index.html`.

## Sources and limitations

- Bibliography: [DBLP](https://dblp.org/), [DiGRA Digital Library](https://dl.digra.org/), [CiNii Research](https://cir.nii.ac.jp/)
- Affiliations and titles: [OpenAlex](https://openalex.org/), [ORCID](https://orcid.org/) and the source page given for each person
- DiGRA JAPAN proceedings are covered only from 2019 for the annual conference and from 2021 for the summer conference. Earlier presentations are not counted.
- Japanese and romanized names are linked only where the match was confirmed. People who are not linked may have too few papers counted, or may be missing from the list.
- Openings, capacity and planned retirements were not checked.
