# セルフホスト

本処理系（nnako）で、本処理系自身のソースを解析・実行します。

```bash
bin/nnako ast src/main.nako3                                   # 自己解析
bin/nnako run src/main.nako3 tokens examples/hello.nako3       # 2段: nnako の上の nnako で字句解析
bin/nnako run src/main.nako3 run examples/hello.nako3          # 2段: nnako の上の nnako で実行
just selfhost                                                  # 1段と2段の一致を確かめる
just selfhost all                                              # 全ソースで確かめる（数分かかる）
```

「1段」は gonako → nnako → 対象、「2段」は gonako → nnako → nnako → 対象です。

## 状況: 達成

[plan.md](plan.md) の段階6の完了条件を満たしています。3段の確認は、gonako の命令数の上限を避けるため、
Go に変換してビルドした実行ファイル（`just build-native`）で行います。

```bash
just build-native      # dist/nnako-native を作る
just selfhost-native   # ビルドして、1段・2段・3段の一致を確かめる
```

`just build-native` は `gonako gengo` で処理系を Go のソースに変換し、`go build` します。
Go と、`.gonako-version` のタグを持つ `nadesiko3go` のリポジトリ（既定は `../nadesiko3go`、環境変数 `NADESIKO3GO` で変更）が必要です。
できた実行ファイルには nadesiko3go のランタイムが入ります。

## できること

- 取り込みを含む処理系全体の自己解析（`ast`・`ir`）
- 2段での `tokens`・`ast`・`ir`・`run`。1段と2段がともに期待する終了コードになり、出力が一致することを `tests/selfhost/run.sh` で固定する（手元で実行する）

## 制限: gonako の命令数の上限

gonako のインタプリタは1回の実行で6億命令を超えると止まります（v3.8.13）。コマンドラインから上限の値を変える方法はありません。
`bin/nnako` では次が実行できません。

- 取り込み先まで合わせて約1900行以上になるファイルの、2段の `ast`・`ir`（`src/lexer/lexer.nako3` など5ファイル）
- nnako を3つ重ねた実行（`hello.nako3` でも上限に達する）

`just build` の `dist/nnako` は、端末で実行すると上限で継続を尋ね、`y` と答えると続行できます。

`dist/nnako-native`（Go に変換してビルド）では上限に当たりません。上の5ファイルの2段の `ast`・`ir` が1段と一致することと、
`hello.nako3` の3段の一致を確かめています（5ファイルは手で確認。CIで確かめるのは3段の `hello.nako3`）。

## 実測

2026-12-17、gonako v3.8.13、darwin/arm64。

| コマンド | 時間 |
| --- | ---: |
| `nnako run examples/hello.nako3` | 0.27秒 |
| 2段の `run examples/hello.nako3` | 1.19秒 |
| 2段の `tokens examples/hello.nako3` | 1.20秒 |
| `nnako ast src/main.nako3`（自己解析） | 1.15秒 |
| 2段の `ast src/lexer/scan.nako3`（504行） | 4.44秒 |
| `just selfhost`（58件） | 101秒 |
| `just selfhost all`（157件） | 352秒 |

2026-12-18、`dist/nnako-native`、同じ環境。

| コマンド | 時間 |
| --- | ---: |
| 自己解析 `ast src/main.nako3` | 0.56秒 |
| 2段の `run examples/hello.nako3` | 0.56秒 |
| 2段の `ast src/lexer/scan.nako3` | 2.50秒 |
| 2段の `ast src/lexer/lexer.nako3` | 8.00秒 |
| 3段の `run examples/hello.nako3` | 31.6秒 |
| `tests/selfhost/stage3.sh`（4件） | 129秒 |
