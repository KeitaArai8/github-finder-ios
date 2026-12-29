---
name: defacto-check
description: Xcode と iOS のリリースノート、Swift の公式情報、CI の runner の変更を調べ、前回からの差分のうち、このリポジトリに関係するものを GitHub Issue にする。
argument-hint: "[--dry-run] [--source=<id>]"
disable-model-invocation: true
---

# /defacto-check — 公式の変更を調べて Issue にする

調べる先は [sources.yaml](sources.yaml)、前回の結果は `state/<source-id>.txt`（Git の管理外）にある。

| 引数 | 動作 |
|---|---|
| `--dry-run` | Issue を作らず、同じ内容を画面に出す。記録は、まだ記録のない source だけに書く |
| `--source=<id>` | その 1 件だけを調べる |

## 1. 準備する

- `gh auth status` と `git remote get-url origin` を確かめる。どちらかが使えなければ `--dry-run` に切り替え、そのことを伝える。

## 2. 変更を見つける

| `type` | 調べ方 | 記録する内容 |
|---|---|---|
| `web_doc` | 下のコマンドで項目を抜き出し、前回の記録と `diff` で比べる | 抜き出した項目 |
| `github_releases` | `gh api "repos/<repo>/releases?per_page=100"` で、前回のタグより新しいリリースをすべて読む | 最新の tag |
| `github_commits` | `gh api --paginate "repos/<repo>/compare/<前回の sha>...<branch>?per_page=100"` で、前回より後のコミットをすべて読む | 最新の sha |

`web_doc` は、リポジトリ直下で次のように調べる。`<一時フォルダ>` はリポジトリの外に置く。WebFetch は、長いページの後半を読めず、抜き出し方も毎回変わるため使わない。

```bash
set -o pipefail
curl -fsSL --compressed "<url>" \
  | python3 .claude/skills/defacto-check/extract.py "<キーワード 1>" "<キーワード 2>" \
  > "<一時フォルダ>/<source-id>.txt" \
  && diff .claude/skills/defacto-check/state/<source-id>.txt "<一時フォルダ>/<source-id>.txt"
```

- キーワードには、その source の `noise_filter.keywords` をすべて渡す。
- 影響を確かめるのは、キーワードのどれかを含む変更だけにする（大文字と小文字は区別しない）。`github_releases` ではリリースの本文に、`github_commits` ではコミットメッセージと、差分で追加された `Status:` の行（行頭は `*` か `-`）に照らし合わせる。提案の承認がメッセージに書かれないことがあり、差分のほかの行では `accept` などが普通の英単語としても使われるため。
- 前回の記録がない source は、今の状態を記録するだけで報告しない。比べる相手がなく、既存の内容がすべて変更に見えるため。
- `xcode-release-notes-index` と `ios-release-notes-index` は、前回の記録の有無にかかわらず、`sources.yaml` に登録済みの同じ種類の source より新しいバージョン（Beta も含む）がないかを見る。あれば次のようにする。
  1. `https://developer.apple.com/tutorials/data<パス>.json` を、登録済みの最も新しい source のキーワードで調べ、当てはまる項目をすべて変更として扱う。記録がないからと報告を省くと、そのバージョンで初めて示された非推奨や削除を見落とすため。
  2. `sources.yaml` に source を追加する。`--dry-run` のときと、当てはまる項目が 1 件もないときは追加せず、報告にだけ書く。
- コマンドが失敗した source は記録を更新せず、最後にエラーとして報告する。`diff` が差分を表示して終了コード 1 になるのは、変更があったという意味で、失敗ではない。

## 3. このリポジトリへの影響を確かめる

変更された API や設定の名前を `git grep` で探し、重要度を決める。

| 重要度 | 基準 |
|---|---|
| `breaking` | 使っているものが削除された、または動かなくなる |
| `migration` | 使っているものが非推奨になった、または置き換え先が示された |
| `info` | 使っていない、または対応が要らない |

## 4. Issue を作る

`breaking` と `migration` は、変更ごとに Issue を作る。`info` は最後の報告にだけ書く。同じ変更の Issue がすでにないかを、`gh issue list --state all --search` で先に確かめる。あれば、閉じていても新しく作らない。閉じた Issue は、対応済みか、対応しないと決めたものだから。ただし、非推奨だったものが削除されたときは、別の変更として新しく作る。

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

調べ終えた source ごとに、`state/<source-id>.txt` を今回の内容に置き換える（`--dry-run` では、まだ記録のない source だけ）。Issue の作成に失敗した source は置き換えない。次の実行でもう一度見つけるため。

最後に、調べた件数、`sources.yaml` に追加した source（コミットが必要なことも伝える）、作った Issue とすでにあった Issue の URL、`info` の変更、エラーになった source を報告する。キーワードに当てはまらなかった新しいリリースやコミットは、source ごとに件数だけを書く。
