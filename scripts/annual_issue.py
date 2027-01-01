"""Print the body of the yearly reminder issue: what changed since the committed data, and what to do."""
import json, subprocess, sys
from common import *

STEPS = """## 手順

1. データを更新する: `python scripts/update.py`(数分。追加パッケージは不要)
2. `data/review_queue.jsonl` の人を調べる。方法と出力形式は [docs-review/REVIEW_GUIDE.md](https://github.com/konbraphat51/GameRelatedLabs/blob/main/docs-review/REVIEW_GUIDE.md)
3. 結果を取り込む: `python scripts/import_reviews.py 結果ファイル.jsonl`
4. サイトを作り直す: `python scripts/build.py`
5. `docs/index.html` を開いて確認し、コミットして `main` に入れる

Claude Codeに任せる場合の依頼文の例:

> このIssueの手順1〜4を実行してください。手順2はREVIEW_GUIDE.mdに従って調べてください。

## 確認すること

- [ ] 各会議の最新年の論文が入っている
- [ ] 同姓同名の混同や、同一人物の重複がない(重複は `data/aliases.json` に追記)
- [ ] 新しく対象に入った人の現職を調べた
- [ ] 前回の確認から時間がたった人を調べ直した
- [ ] 年1回のIssueを作るワークフローが、Actionsタブで無効になっていない
"""


def main():
    new = read_json(DATA / "summary.json")
    if "--failed" in sys.argv:
        print("自動の事前集計は失敗しました。データ元の仕様が変わった可能性があります。Actionsのログを確認してください。\n\n" + STEPS)
        return
    old = json.loads(subprocess.run(["git", "show", "HEAD:data/summary.json"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True).stdout)
    print(f"前回の更新は{old['updated']}です。今日データを取り直すと、次のように変わります(まだ反映していません)。\n")
    print("| | 前回 | 今回 |\n|---|---:|---:|")
    for label, get in (("論文数", lambda s: s["papers"]), ("対象の著者", lambda s: s["people"]), ("教員(日本)", lambda s: s["japan"]), ("教員(海外)", lambda s: s["international"])):
        print(f"| {label} | {get(old):,} | {get(new):,} |")
    print(f"\n- 新しく調べる人: {new['review_new']}人\n- 調べ直す人: {new['review_recheck']}人\n\n### 増えた論文\n")
    rows = [(v, y, n - old["venues"].get(v, {}).get(y, 0)) for v, ys in new["venues"].items() for y, n in ys.items()]
    rows = [r for r in rows if r[2] > 0]
    print("\n".join(f"- {v} {y}年: {n}本" for v, y, n in rows) or "なし。新しい年の論文がまだDBLPなどに登録されていない可能性があります。")
    print("\n" + STEPS)


if __name__ == "__main__":
    main()
