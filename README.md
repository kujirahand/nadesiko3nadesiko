# nadesiko3nadesiko

日本語プログラミング言語「なでしこ3」のパーサーとVMを、**なでしこ自身で**実装するプロジェクトです。

- **発端**: [nadesiko3go#583「なでしこ自身でなでしこを記述する」](https://github.com/kujirahand/nadesiko3go/issues/583)（元は [nadesiko3#2717「なでしこでなでしこを実装し直す」](https://github.com/kujirahand/nadesiko3/issues/2717)）
- **親言語（ホスト）**: [gonako（nadesiko3go）](https://github.com/kujirahand/nadesiko3go)。本リポジトリの処理系はすべて `.nako3` で記述し、gonako 上で実行します
- **仕様の正**: 本家 TypeScript 版（`nadesiko3`）。実装の参考は gonako（`nadesiko3go`）
- **最終ゴール**: **セルフホスト**（本処理系で本処理系自身のソースを解析・実行できる状態）

## 目的

- 「なでしこでなでしこが書ける」ことを示し、教材として読める処理系にする
- 字句解析・構文解析・コンパイラ・VM の各層の出力をすべて JSON 直列化可能なデータにすることで、本家（TS版）や gonako と層単位で差し替えて比較できるようにする
- 組み込み命令の本体は親言語 gonako に委譲し、処理系本体の見通しとセルフホストの実現性を優先する

## 処理の流れ

```text
ソース文字列
  │ prepare（前処理: 全角→半角・改行の統一）
  ▼
文字配列（文字列分解した配列）
  │ lexer（字句解析）
  ▼
トークン配列  ── 事前走査で「関数表」（関数名→引数の助詞）を作る
  │ parser（構文解析）
  ▼
AST（辞書の木。JSONに直列化できる）
  │ compiler（スコープ解決・制御構文の展開）
  ▼
IR（命令配列 + 定数表 + 関数表）
  │ vm（値スタックで実行。組み込み命令はgonakoへ委譲）
  ▼
実行結果
```

## 使い方

実行には親言語として `gonako`（およびタスクランナーとして `just`）が必要です。

### `just` コマンド

```bash
just test                      # 全層のテストを実行
just test lexer                # 指定した層のみテスト
just run examples/hello.nako3  # プログラムを実行
just tokens FILE               # トークン列をJSONで表示
just ast FILE                  # ASTをJSONで表示
just ir FILE                   # IRを表示
just compat                    # 互換fixtureの通過率を計測
just build                     # 単一の実行ファイル dist/nnako を作る
just build-native              # Goに変換してビルド（go と ../nadesiko3go が必要）
just selfhost-native           # 1段・2段・3段の一致を確認
just selfhost                  # セルフホストのテストを実行（1段と2段の一致を確認）
```

### CLI（`bin/nnako`）

```bash
bin/nnako run FILE [引数...]   # 実行する
bin/nnako tokens FILE          # トークン列をJSONで出力
bin/nnako ast FILE             # ASTをJSONで出力
bin/nnako ir FILE              # IRを読みやすい形式で出力（--json でJSON）
bin/nnako version              # バージョンを表示
```

`FILE` に `-` を渡すと標準入力からソースコードを読み込みます。

> **注意**: `gonako` を直接呼び出す場合は、命令数上限による対話待ちを避けるため、必ず `gonako --longtime-error` を付けて実行してください。

## フォルダ構成

```text
nadesiko3nadesiko/
├── AGENTS.md       AIエージェント向け作業規約
├── README.md       本ファイル
├── LICENSE         MIT License
├── justfile        開発・テスト用タスク定義
├── bin/nnako       起動スクリプト
├── src/            処理系本体（common / lexer / parser / compiler / vm / builtins、入口は main.nako3）
├── tests/          層ごとのテストケース（JSON）とテストランナー（run.nako3）
├── compat/         gonako から同期した互換 fixture
├── examples/       サンプルプログラム
├── scripts/        互換 fixture 同期・期待値生成などの補助スクリプト
└── docs/           設計ドキュメント
```

## 実装計画（マイルストーン）

1. **段階0: 土台づくり** — フォルダ構成、`justfile`、最小テストランナー、共通部品、CI
2. **段階1: 字句解析（lexer）**（実装済み） — 前処理、トークン化、助詞の切り出し、文字列展開、関数定義の事前走査
3. **段階2: 構文解析（parser）**（実装済み） — 再帰下降パーサー、助詞による引数解決、JSON 直列化可能な AST
4. **段階3: コンパイラ（AST → IR）**（実装済み） — スコープ解決、制御構文のジャンプ展開、スタックマシン向け IR
5. **段階4: VM と組み込み命令**（実装済み） — 値スタック・呼び出しフレーム、gonako への組み込み命令委譲
6. **段階5: 互換 fixture で測る**（実装済み。[通過状況](docs/compat-status.md)） — gonako の互換 fixture 同期、通過率の計測と改善、L5 機能の追加
7. **段階6: セルフホスト**（実装済み。[状況と制限](docs/selfhost.md)） — 自己解析 → 2段実行 → 完全な自己実行と出力一致の検証
8. **段階7（任意）: 交換形式と応用** — AST JSON 仕様の固定、IR 直列化、教材向けデバッグ表示

詳細は [docs/plan.md](docs/plan.md) を参照してください。

## 設計ドキュメント

| ドキュメント | 内容 |
| --- | --- |
| [docs/plan.md](docs/plan.md) | 実装計画・マイルストーン・完了条件・リスク |
| [docs/architecture.md](docs/architecture.md) | 全体構成・フォルダ構成・処理の流れ・各層の境界・CLI |
| [docs/lexer.md](docs/lexer.md) | 字句解析の設計（前処理・トークン・助詞・文字列展開） |
| [docs/parser.md](docs/parser.md) | 構文解析と AST の設計（演算子優先順位・助詞による引数解決） |
| [docs/ir-vm.md](docs/ir-vm.md) | IR（命令列）と VM の設計、組み込み命令の委譲 |
| [docs/selfhost.md](docs/selfhost.md) | セルフホストでできること・制限・実測 |
| [docs/testing.md](docs/testing.md) | テストの方針・テストランナー・互換 fixture の使い方 |
| [docs/gonako-notes.md](docs/gonako-notes.md) | 親言語 gonako で書くときの注意点（速度・文法の落とし穴） |
| [docs/shizuka.md](docs/shizuka.md) | なでしこ静（型ヒント付きなでしこ）の仕様 |
| [docs/rustgen.md](docs/rustgen.md) | なでしこ静の Rust生成（試作）の使い方とベンチマーク |

## ライセンス

[MIT License](LICENSE)
