---
name: defacto-check
description: Apple と Swift の公式ドキュメント、リリースノート、CI の runner の変更を調べ、前回からの差分のうち、このリポジトリに関係するものを GitHub Issue にする。
argument-hint: "[--dry-run] [--source=<id>]"
disable-model-invocation: true
---

# /defacto-check — 公式の変更を調べて Issue にする

調べる先は [sources.yaml](sources.yaml)、前回の結果は `state/state.json`（Git の管理外）にある。

| 引数 | 動作 |
|---|---|
| `--dry-run` | Issue を作らず、同じ内容を画面に出す。`state.json` には、まだ記録のない source だけを書く |
| `--source=<id>` | その 1 件だけを調べる |

## 1. 準備する

- `gh auth status` と `git remote get-url origin` を確かめる。どちらかが使えなければ `--dry-run` に切り替え、そのことを伝える。
- `state.json` がなければ初回とみなす。壊れていて読めなければ、`state.json.broken` に名前を変えて残し、初回とみなす。

## 2. 変更を見つける

| `type` | 調べ方 | 記録する `signature` |
|---|---|---|
| `web_doc` | WebFetch で、`noise_filter.keywords` に当てはまる項目（API 名、見出し、バージョンなど）を抜き出し、前回の `items` と比べる | なし（抜き出した項目を `items` に残す） |
| `github_releases` | `gh api "repos/<repo>/releases?per_page=100"` で、前回のタグより新しいリリースをすべて読む | `release:<最新の tag>` |
| `github_commits` | `gh api --paginate "repos/<repo>/compare/<前回の sha>...<branch>?per_page=100"` で、前回より後のコミットをすべて読む | `commit:<最新の sha>` |

- 報告するのは、`noise_filter.keywords` のどれかに当てはまる変更だけにする。空なら、すべて報告する。
- 前回の記録がない source と、記録に `items` がない `web_doc` は、今の状態を記録するだけで報告しない。比べる相手がなく、既存の内容がすべて変更に見えるため。
- 読めなかった source は記録を更新せず、最後にエラーとして報告する。

## 3. このリポジトリへの影響を確かめる

変更された API や設定の名前を `git grep` で探し、重要度を決める。

| 重要度 | 基準 |
|---|---|
| `breaking` | 使っているものが削除された、または動かなくなる |
| `migration` | 使っているものが非推奨になった、または置き換え先が示された |
| `info` | 使っていない、または対応が要らない |

## 4. Issue を作る

`breaking` と `migration` は、変更ごとに Issue を作る。`info` は最後の報告にだけ書く。同じ変更の Issue がすでにないかを、`gh issue list --state all --search` で先に確かめる。

- タイトル: `[defacto-watch] <source-id>: <変更の要約>`
- ラベル: `defacto-watch`。なければ `gh label create defacto-watch` で作る（ないラベルを指定すると、`gh issue create` が失敗するため）。
- 本文: 次の形にする。

```markdown
## 変更内容
<何がどう変わったか>

## このリポジトリへの影響
重要度: <breaking | migration>
- `path/to/file.swift:42` — <使っている箇所の説明>

## 対応案
<何をどう直すか>

## 出典
<URL>（<調べた日>）
```

## 5. 記録して報告する

調べ終えた source ごとに、`state.json` を次の形で更新する（`--dry-run` では、まだ記録のない source だけ）。Issue の作成に失敗した source は更新しない。次の実行でもう一度見つけるため。

```json
{ "<source-id>": { "last_checked": "<ISO 8601>", "signature": "<上の表の値>", "items": ["<web_doc で抜き出した項目>"] } }
```

最後に、調べた件数、作った Issue の URL、`info` の変更、エラーになった source を報告する。
