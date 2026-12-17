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

## 状況: 一部達成

[plan.md](plan.md) の段階6の完了条件のうち、次が未達です。

- **3段の出力一致**: nnako を3つ重ねた実行が、gonako の命令数の上限に達する

残作業（どちらかで上限内に収める）:

1. VM の命令あたりの処理を軽くする（どこが重いかを測ってから直す）
2. gonako に命令数の上限を指定する方法を足す（nadesiko3go 側の変更）

解消したら `tests/selfhost/run.sh` に3段の比較を足し、この節と README を更新します。

## できること

- 取り込みを含む処理系全体の自己解析（`ast`・`ir`）
- 2段での `tokens`・`ast`・`ir`・`run`。1段と2段がともに期待する終了コードになり、出力が一致することを `tests/selfhost/run.sh` で固定し、CIで回す

## 制限: gonako の命令数の上限

gonako は1回の実行で6億命令を超えると止まります（v3.8.13。`--longtime-error` を付けるとエラー、付けずに端末で実行すると継続するか尋ねる）。
コマンドラインから上限の値を変える方法はありません。このため、`bin/nnako` の2段では大きな入力を処理できません。

ただし `just build` で作る `dist/nnako` は、端末で実行すると上限に達したときに継続を尋ねます。`y` と答えると続行できます。
`dist/nnako run src/main.nako3 ast src/lexer/lexer.nako3` は2回 `y` と答えると完了し、1段と同じASTになることを手で確かめました（CIには含めていません）。
3段がこの方法で実行できるかは未確認です。

- できる: 取り込みのないファイルの `tokens`・`ast`・`ir`（処理系で最大の553行まで確認）
- できない: 取り込み先まで合わせて約1900行以上になる `ast`・`ir`（`src/lexer/lexer.nako3` など5ファイル）
- できない: nnako を3つ重ねた実行（`hello.nako3` でも上限に達する）

VM の命令あたりの処理を軽くするか、gonako に上限の指定が入れば広がります。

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
