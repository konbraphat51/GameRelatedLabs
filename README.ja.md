# ゲーム研究 指導教員リスト

[English](README.md) | 日本語

日本デジタルゲーム学会、IEEE CoG(旧CIG)、FDG、DiGRAに継続して登場する著者を抽出し、現在どこで指導を受けられそうかをまとめた静的サイトです。

- `docs/` : GitHub Pagesで公開するサイト(トップ、日本版、国際版。すべて日英切り替え可)
- `data/` : 書誌、所属、確認結果
- `scripts/` : 更新用スクリプト(Python 3.9以上。追加パッケージは不要)

## 公開の設定(最初の1回)

リポジトリの Settings → Pages で、Source を「Deploy from a branch」、Branch を `main`、フォルダを `/docs` にします。

## 表示言語

各ページ右上の「日本語 / English」で切り替えます。選んだ言語はブラウザに保存され、全ページで使われます。保存がなければ、ブラウザの言語が日本語なら日本語、それ以外は英語です。URLに `?lang=ja` か `?lang=en` を付けると、その言語で開きます。

文言は、トップページは `docs/index.html`、一覧は `docs/assets/app.js` の `T` にあります。日本語の職位の英訳は同じファイルの `TITLES` にあり、ない職位は原文のまま表示されます。日本の学部・研究科名は英語表示でも日本語のままです。

## 対象者の条件

4つの会議・学会の合計で、**3本以上**、かつ**異なる2年以上**に登場した人です。`config.json` の `min_papers` と `min_distinct_years` で変えられます。合同開催だったDiGRA/FDG 2016の論文は1本と数えます。

## 毎年の更新

毎年11月10日に、GitHub Actionsが更新用のIssueを作ります。Issueには、その時点で増えた論文と、調べる人の数が入ります。手順は次のとおりです。

```
python scripts/update.py                        # 書誌と所属を取り直して、サイトを作る
# data/review_queue.jsonl の人を調べ、結果を reviews.jsonl に書く
python scripts/import_reviews.py reviews.jsonl  # 調べた結果を取り込む
python scripts/build.py                         # サイトを作り直す
```

`review_queue.jsonl` に出るのは、新しく条件を満たした人と、確認から2年(`recheck_after_years`)たった人だけです。調べ方は [docs-review/REVIEW_GUIDE.md](docs-review/REVIEW_GUIDE.md) にあります。

Issueを今すぐ作るには、Actionsタブの「Annual update issue」で「Run workflow」を押します。

> **注意:** 公開リポジトリでは、60日間動きがないと定期実行が自動で無効になります。無効になったときは、Actionsタブでこのワークフローを開き、「Enable workflow」を押してください。

### 手で直すファイル

| ファイル | 用途 |
|---|---|
| `data/verified.jsonl` | 個人ごとの確認結果。ORCIDの情報より優先されます。1行を直して `build.py` を実行すると反映されます |
| `data/aliases.json` | 同一人物の別表記(改姓、漢字とローマ字など)をまとめる対応表 |
| `scripts/themes.json` | 研究分野の名前と、論文題目から判定するための語 |
| `config.json` | 対象者の条件と、集計する会議 |

DBLPにある会議を足すには、`config.json` の `dblp_streams` に追加し、`docs/assets/app.js` の `VENUES`、`V`、`Vl` と、`docs/index.html` の `TEXT` の `V`(日英とも)にも表示名を加えます。

## 出典と限界

- 書誌: [DBLP](https://dblp.org/)、[DiGRA Digital Library](https://dl.digra.org/)、[CiNii Research](https://cir.nii.ac.jp/)
- 所属と職位: [OpenAlex](https://openalex.org/)、[ORCID](https://orcid.org/)、各人の根拠ページ
- 日本デジタルゲーム学会の大会予稿は、年次大会が2019年以降、夏季大会が2021年以降だけです。それより前の発表は数えていません。
- 日本語名とローマ字名は、確認できた人だけを結び付けています。結び付いていない人は、論文数が少なく数えられたり、条件から漏れたりします。
- 受け入れの可否、定員、退職予定は調べていません。
